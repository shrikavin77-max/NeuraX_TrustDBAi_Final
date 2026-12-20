function Chat({
  db,
  dbName,
  schema,
  archive,
  send,
  loading,
  pending,
  stop,
  text,
  edit,
  sqlMode,
  mode,
  upload,
  theme,
  toast,
  library,
}) {
  const [voice, listen] = useState(false),
    [examples, show] = useState(false)
  const field = useRef(null),
    feed = useRef(null),
    speaker = useSpeaker()
  const t = archive.thread
  const first = !t && !loading
  const tables = schema?.database_id === db ? schema.tables : []
  const available = new Set(tables.filter(t=>t.row_count>0).map(t=>t.name))
  const sources = {
    college_records: ['sections','students departments','students attendance','faculty'],
    ecommerce_store: ['customers','products','orders','customers'],
    healthcare: ['doctors','doctors','doctors','patients','billings'],
    hospital_records: ['patients','doctors','patients','billing','treatments'],
    banking_finance: ['branches','accounts','transactions','loans','loans'],
  }
  const prompts = CURATED_PROMPTS[db]?.filter((_,i)=>
    sources[db]?.[i]?.split(' ').every(name=>available.has(name))
  ) || tables.filter(t=>available.has(t.name)).map(t=>'Show all '+t.name)
  const demos = DEMO_SCENARIOS_BY_DB[db] || []
  const expanded = !sqlMode && expandFollowup(text, t, db, schema)
  const run = () => send(text, { expanded: expanded || null, sqlMode })
  useEffect(() => {
    const node = feed.current
    if (!node) return
    const latest = node.querySelector('.turn:last-child')
    if (latest) node.scrollTop += latest.getBoundingClientRect().top - node.getBoundingClientRect().top - 14
  }, [t?.id, t?.messages.length, loading])
  useEffect(() => {
    speaker.stop()
    listen(false)
    show(false)
  }, [db, t?.id])
  function draft(value) {
    edit(value)
    field.current?.focus()
  }
  function exportRows(r, csv) {
    if (!confirm('Save readable result data to this device?')) return
    if (!csv) {
      saveEvidenceFile(r.rows, 'result.json')
      return
    }
    const cell = (value) => {
      let v = String(value ?? '')
      if (typeof value === 'string' && /^\s*[=+@-]/.test(v)) v = "'" + v
      return '"' + v.replaceAll('"', '""') + '"'
    }
    const content = [r.columns, ...r.rows.map((row) => r.columns.map((k) => row[k]))]
      .map((row) => row.map(cell).join(','))
      .join('\r\n')
    const a = document.createElement('a')
    a.href = URL.createObjectURL(new Blob([content], { type: 'text/csv' }))
    a.download = 'result.csv'
    a.click()
    setTimeout(() => URL.revokeObjectURL(a.href), 1500)
  }
  const copy = async (s) => {
    try {
      await navigator.clipboard.writeText(s)
      toast('Copied')
    } catch {
      toast('Clipboard access unavailable.')
    }
  }
  return h(
    'div',
    { className: 'chat ' + (first ? 'welcome' : 'ongoing') },
    !first &&
      h(
        'div',
        { className: 'thread-header between' },
        h('span', null, t?.title || 'New conversation'),
        t &&
          h(
            'div',
            { className: 'row' },
            tool(
              t.pinned ? 'pin-off' : 'pin',
              t.pinned ? 'Unpin this conversation' : 'Pin this conversation',
              () => archive.save({ ...t, pinned: !t.pinned }),
            ),
            tool('ellipsis', 'Manage conversations', () => library('all')),
          ),
      ),
    !first &&
      h(
        'div',
        { ref: feed, className: 'feed' },
        h(
          'div',
          { className: 'reading' },
          t?.messages.map((m) =>
            h(
              'article',
              { className: 'turn', key: m.at },
              h(
                'div',
                { className: 'bubble' },
                m.question,
                m.expanded && h('small', null, 'Sent as “' + m.expanded + '”'),
              ),
              h(
                'div',
                { className: 'author' },
                mark(25),
                'NEURA-X',
                h('small', null, new Date(m.at).toLocaleString()),
              ),
              m.error
                ? h(ErrorPanel, {
                    message: m.error,
                    onRetry: () => send(m.question, { sqlMode: m.sqlMode, expanded: m.expanded }),
                  })
                : h(
                    ResultPanel,
                    {
                      result: m.result,
                      activeQuery: m.question,
                      theme,
                      showToast: toast,
                      exportCSV: () => exportRows(m.result, true),
                      exportJSON: () => exportRows(m.result, false),
                    },
                    h(
                      'div',
                      { className: 'answer-tools' },
                      tool('copy', 'Copy answer', () => copy(m.result.natural_answer)),
                      m.result.sanitized_sql &&
                        tool('code-xml', 'Copy SQL', () => copy(m.result.sanitized_sql)),
                      tool('pencil', 'Refine question', () => {
                        mode(m.sqlMode)
                        draft(m.expanded || m.question)
                      }),
                      speaker.controls(m.result),
                    ),
                  ),
            ),
          ),
          loading &&
            h(
              'div',
              { className: 'turn' },
              h('div', { className: 'bubble' }, pending),
              h('p', { role: 'status', className: 'author' }, mark(26), 'Processing query…'),
            ),
        ),
      ),
    h(
      'div',
      { className: 'compose-wrap' },
      first &&
        h(
          'div',
          { className: 'salute' },
          mark(58),
          h('strong', null, 'NEURA-X'),
          h('h1', null, 'What would you like to ', h('em', null, 'discover?')),
          h('p', null, 'Ask your database anything. Inspect the checks behind each answer.'),
        ),
      expanded && h('p', { className: 'expansion' }, 'Follow-up will send “' + expanded + '”'),
      h(
        'div',
        { className: 'composer' },
        h('textarea', {
          id: 'query-input',
          ref: field,
          'aria-label': 'Question or SQL',
          rows: first ? 2 : 1,
          disabled: loading,
          value: text,
          onChange: (e) => edit(e.target.value),
          onKeyDown: (e) => {
            if (e.key === 'Enter' && !e.shiftKey && !e.nativeEvent.isComposing) {
              e.preventDefault()
              if (text.trim() && !loading) run()
            }
          },
          placeholder: sqlMode
            ? 'Enter a read-only SELECT…'
            : first
              ? 'Ask a question about your data…'
              : 'Ask another question or refine an earlier one…',
        }),
        h(
          'div',
          { className: 'bar' },
          upload && h(
            'label',
            { className: 'tool', title: 'Upload CSV' },
            glyph('paperclip'),
            h('input', {
              className: 'sr-only',
              type: 'file',
              accept: '.csv',
              'aria-label': 'Upload CSV',
              onChange: upload,
              disabled: loading,
            }),
          ),
          h(
            'button',
            { className: 'mode', onClick: () => mode(!sqlMode), disabled: loading },
            glyph('code-xml', 15),
            sqlMode ? 'SQL MODE' : 'NL → SQL',
          ),
          demos.length > 0 &&
            h(
              'button',
              { className: 'demo-button', onClick: () => show(true), disabled: loading },
              glyph('flask-conical', 15),
              'Demo Lab',
            ),
          h('span', { className: 'grow' }),
          text && tool('x', 'Clear input', () => draft('')),
          tool(
            'mic',
            'NEURA-X Voice',
            () => {
              speaker.stop()
              listen(true)
            },
            { id: 'voice-input-btn', disabled: loading || sqlMode },
          ),
          loading
            ? tool('square', 'Stop waiting', stop, { className: 'tool stop' })
            : tool('arrow-up', 'Submit query', run, { id: 'submit-query', disabled: !text.trim() }),
        ),
      ),
      first &&
        !sqlMode &&
        h(
          'div',
          { className: 'prompts' },
          h(
            'div',
            { className: 'source' },
            glyph('database', 15),
            'Recommended Questions · '+dbName,
            schema && ' · ' + schema.tables.length + ' tables',
          ),
          h(
            'div',
            { className: 'choices' },
            prompts
              .slice(0, 4)
              .map((q) => h('button', { key: q, onClick: () => send(q) }, q, glyph('arrow-up-right', 15))),
          ),
        ),
      h(
        'div',
        { className: 'privacy' },
        glyph('lock-keyhole', 13),
        t
          ? (t.private
              ? 'Temporary chat'
              : archive.problem
                ? 'Storage unavailable'
                : archive.writes
                  ? 'Saving on this device…'
                  : 'Results saved in this browser') + ' · Refine a question to reuse its wording.'
          : h(
              'label',
              null,
              h('input', {
                type: 'checkbox',
                checked: !archive.ephemeral,
                onChange: (e) => archive.setEphemeral(!e.target.checked),
              }),
              ' Save chat and results in this browser · Server audit remains separate',
            ),
      ),
    ),
    examples &&
      h(
        Modal,
        { title: 'Demo Lab', close: () => show(false) },
        demos.map((d) =>
          h(
            'button',
            {
              className: 'example',
              key: d.label,
              onClick: () => {
                show(false)
                mode(false)
                send(d.query)
              },
            },
            h('strong', null, d.label),
            d.query,
          ),
        ),
      ),
    voice &&
      h(VoicePanel, {
        initial: text,
        close: () => listen(false),
        edit: (value) => {
          listen(false)
          draft(value)
        },
        submit: (value) => {
          listen(false)
          send(value)
        },
      }),
  )
}
