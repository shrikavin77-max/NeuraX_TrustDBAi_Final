// Device-local conversations. Only response objects and questions cross this boundary.
// Never store request headers, provider settings, audio, or query credentials.
function preference(key, fallback = '') {
  try {
    return localStorage.getItem(key) ?? fallback
  } catch {
    return fallback
  }
}
function remember(key, value) {
  try {
    localStorage.setItem(key, value)
    return true
  } catch {
    return false
  }
}
function openArchive() {
  return new Promise((resolve, reject) => {
    const req = indexedDB.open('neurax.royal', 1)
    req.onupgradeneeded = () => req.result.createObjectStore('conversations', { keyPath: 'id' })
    req.onsuccess = () => resolve(req.result)
    req.onblocked = req.onerror = () => reject(new Error('Local storage unavailable'))
  })
}
function accessArchive(db, mode, action) {
  return new Promise((resolve, reject) => {
    const tx = db.transaction('conversations', mode)
    const request = action(tx.objectStore('conversations'))
    tx.oncomplete = () => resolve(request.result)
    tx.onabort = tx.onerror = () => reject(tx.error)
  })
}
// A broken local record should not prevent the rest of the workspace loading.
function validRecord(t) {
  if (!t?.id || !t.db || typeof t.title !== 'string' || !Array.isArray(t.messages)) return false
  return t.messages.every((m) => {
    if (typeof m?.question !== 'string' || !Number.isFinite(m.at)) return false
    if (m.error) return typeof m.error === 'string'
    const r = m.result
    if (
      !r ||
      r.database_id !== t.db ||
      !Array.isArray(r.rows) ||
      !Array.isArray(r.columns) ||
      typeof r.natural_answer !== 'string'
    )
      return false
    if (!r.evidence_dna) return true
    try {
      const body = JSON.parse(r.evidence_dna.payload)
      return (
        body.header.receipt_id === m.receiptId &&
        Array.isArray(body.chain) &&
        body.chain.length === 12 &&
        body.chain[0]?.data?.database_id === t.db &&
        Array.isArray(body.chain[10]?.data) &&
        !!body.chain[11]?.data?.verification
      )
    } catch {
      return false
    }
  })
}

function useConversations() {
  const [items, update] = useState([])
  const [selected, select] = useState('')
  const [ready, setReady] = useState(false)
  const [problem, warn] = useState('')
  const [ephemeral, setEphemeral] = useState(false)
  const archive = useRef(null)
  const [writes, count] = useState(0)
  const thread = items.find((t) => t.id === selected)
  useEffect(() => {
    let live = true
    openArchive()
      .then(async (db) => {
        if (!live) {
          db.close()
          return
        }
        archive.current = db
        const saved = await accessArchive(db, 'readonly', (s) => s.getAll())
        if (!live) return
        const valid = saved.filter(validRecord)
        if (valid.length !== saved.length)
          warn(
            'Some conversation records could not be read. Clear all conversations to remove damaged entries.',
          )
        update(valid.sort((a, b) => b.at - a.at))
        const last = valid.find((t) => t.id === preference('nx.active'))
        if (last) select(last.id)
      })
      .catch(() => warn('Browser storage unavailable. Changes are temporary in this tab.'))
      .finally(() => {
        if (live) setReady(true)
      })
    return () => {
      live = false
      archive.current?.close()
    }
  }, [])
  function persist(action) {
    if (!archive.current) return
    count((n) => n + 1)
    accessArchive(archive.current, 'readwrite', action)
      .finally(() => count((n) => n - 1))
      .catch(() =>
        warn(
          'Device storage failed. Some changes may not survive reload. Check browser storage before leaving.',
        ),
      )
  }
  function focus(id) {
    select(id)
    if (!remember('nx.active', id)) warn('This browser cannot remember the last open conversation.')
  }
  function save(t) {
    update((list) => [t, ...list.filter((a) => a.id !== t.id)].sort((a, b) => b.at - a.at))
    if (!t.private) persist((store) => store.put(t))
  }
  function append(db, message, fresh = false) {
    const existing = !fresh && thread?.db === db ? thread : null
    const next = existing ?? {
      id: crypto.randomUUID(),
      title: message.question.replace(/\s+/g, ' ').slice(0, 72),
      db,
      private: ephemeral,
      messages: [],
    }
    save({ ...next, at: message.at, messages: [...next.messages, message] })
    focus(next.id)
  }
  function remove(id) {
    if (!id) persist((s) => s.clear())
    else persist((s) => s.delete(id))
    update((list) => list.filter((t) => id && t.id !== id))
    if (!id || id === selected) focus('')
  }
  return { items, thread, writes, save, focus, remove, append, ready, problem, ephemeral, setEphemeral }
}

// Expand only unambiguous changes to a previous top-N request. The user sees
// the exact expanded text before sending. No past records are sent for context.
function expandFollowup(input, thread, db, schema) {
  const m = thread?.messages.at(-1)
  if (!m || thread.db !== db || m.sqlMode || m.error || m.result?.database_id !== db) return null
  const change = input
    .trim()
    .match(/^(?:show (?:me )?(?:the )?|what about (?:the )?)?top ([1-9]\d?)(?: instead)?[?.]?$/i)
  const contract = m.result.intent_contract
  const follow = input.trim().match(/^(?:among|of|within)\s+(?:them|those|these)[,\s]+(.+)/i)
  if (follow && db.startsWith('csv_') && contract?.complete && contract.filters?.length &&
      m.result.semantic_verdict === 'ALIGNED' && schema?.database_id === db &&
      contract.tables.every(t => schema.tables.some(a => a.name.toLowerCase() === t))) {
    const previous = contract.filters.map(f => contract.evidence[f.column] || f.fragment)
    const next = follow[1].replace(/[?.]+$/, '').trim()
    const count = /^(?:how many|count)\b/i.test(next)
    const extra = next.replace(/^(?:show|list|find|display|how many|count)\s+(?:the\s+)?(?:students|records|rows|people|employees|customers|products)\b\s*/i, '')
      .replace(/^(?:who have|where|with|having|from|in)\s+/i, '')
    const suffix = /^(?:sort|order|group|by)\b/i.test(extra) ? ' ' + extra : extra ? ' and ' + extra : ''
    return (count ? 'Count' : 'Show') + ' rows where ' + previous.join(' and ') + suffix
  }
  if (
    !change ||
    !contract?.complete ||
    !contract.tables?.length ||
    !contract.tables.every((t) => schema?.tables.some((a) => a.name === t))
  )
    return null
  const q = m.expanded || m.question
  if ((q.match(/\btop \d+\b/gi) || []).length !== 1) return null
  return q.replace(/\btop \d+\b/i, 'top ' + change[1])
}
function ConversationLibrary({ archive, open, close, initial, legacy, restorePrompt, forgetPrompt }) {
  const [search,setSearch]=useState('')
  const [menu,more]=useState('')
  const [edit, rename] = useState(null)
  const [deleting, confirmDelete] = useState(null)
  useEffect(()=>{setSearch('');more('')},[initial])
  const match = (str) => str?.toLowerCase().includes(search.toLowerCase().trim())
  const rows = archive.items.filter(
    (t) =>
      
      (match(t.title) ||
        match(t.db) ||
        t.messages.some(
          (m) => match(m.question) || match(m.result?.natural_answer) || match(m.result?.final_sql),
        )),
  )
  return h(
    'div',{className:'threads'},
    initial && h('input',{type:'search',autoFocus:true,placeholder:'Find a conversation',value:search,onChange:e=>setSearch(e.target.value),onKeyDown:e=>{if(e.key==='Escape')close()},'aria-label':'Search conversations'}),
    [true,false].map(pin=>h('div',{key:String(pin)},
      h('small',null,pin?'Pinned conversations':'Recent conversations'),
      h('div',{className:'thread-scroll'},rows.filter(t=>!!t.pinned===pin).map(t=>
        h('div',{key:t.id,className:'thread-row'},
          edit === t.id
            ? h(
                'form',
                {
                  onSubmit: (e) => {
                    e.preventDefault()
                    const title = e.target.elements.title.value.trim()
                    if (title) {
                      archive.save({ ...t, title })
                      rename(null)
                    }
                  },
                },
                h('input', {
                  name: 'title',
                  'aria-label': 'Conversation title',
                  defaultValue: t.title,
                  maxLength: 100,
                  autoFocus: true,
                  required: true,
                }),
                h('button', { className: 'gold-btn' }, 'Save'),
                h('button', { type: 'button', onClick: () => rename(null) }, 'Cancel'),
              )
            : h(
                React.Fragment,
                null,
                h(
                  'button',
                  { className: 'name', onClick: () => open(t) },
                  t.title),
                tool('ellipsis','Manage '+t.title,()=>more(menu===t.id?'':t.id),{'aria-expanded':menu===t.id}),
                menu===t.id && h('div',{className:'actions'},
                tool(t.pinned ? 'pin-off' : 'pin', t.pinned ? 'Unpin conversation' : 'Pin conversation', () =>
                  archive.save({ ...t, pinned: !t.pinned }),
                ),
                tool('pencil', 'Rename conversation', () => rename(t.id)),
                tool('trash-2','Delete conversation',()=>confirmDelete(t))),
              ),
        ))))),
    !rows.length && initial && h('p',null,'No matching conversations.'),
    initial && h('div',null,
      legacy
        .filter((p) => match(p.question))
        .map((p, i) =>
          h(
            'div',
            { className: 'saved', key: i },
            h(
              'button',
              { className: 'name', onClick: () => restorePrompt(p) },
              p.question,
              h('small', null, 'Previously pinned prompt · ' + p.database_id),
            ),
            tool('pin-off', 'Unpin saved prompt', () => forgetPrompt(p)),
          ),
        ),
    ),
    initial && (archive.items.length > 0 || archive.problem) &&
      h(
        'button',
        { className: 'danger-text', onClick: () => confirmDelete({ title: 'all local conversations' }) },
        'Delete all conversations',
      ),
    deleting &&
      h(
        Modal,
        { title: 'Confirm deletion', close: () => confirmDelete(null) },
        h('p', null, 'Delete ' + deleting.title + '? Server audit history stays intact.'),
        h(
          'div',
          { className: 'actions' },
          h('button', { onClick: () => confirmDelete(null) }, 'Cancel'),
          h(
            'button',
            {
              className: 'danger-text',
              onClick: () => {
                archive.remove(deleting.id)
                confirmDelete(null)
              },
            },
            'Delete permanently',
          ),
        ),
      ),
  )
}
