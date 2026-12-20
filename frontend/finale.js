// Shared views consume completed query data only.
function diagnostic(label, value, data) {
  return h(
    'details',
    { key: label, className: 'step' },
    h('summary', null, label, h('b', null, value ?? 'Unavailable')),
    h('pre', null, JSON.stringify(data ?? null, null, 2)),
  )
}
function Activity({ logs, receipts }) {
  const [q, search] = useState(''),
    [filter, select] = useState('')
  const fields = [
    'database_id',
    'verification_status',
    'semantic_verdict',
    'counterfactual_status',
    'repair_status',
  ]
  const tags = (l) => fields.filter((k) => l[k]).map((k) => k + ' · ' + l[k])
  const rows = logs.filter(
    (l) =>
      JSON.stringify([l.question, l.receipt_id, l.database_id, l.sql])
        .toLowerCase()
        .includes(q.toLowerCase()) &&
      (!filter || tags(l).includes(filter)),
  )
  return h(
    'div',
    { className: 'box log' },
    h(
      'div',
      { className: 'actions' },
      h('input', {
        'aria-label': 'Search history',
        placeholder: 'Find question, database, SQL or receipt',
        value: q,
        onChange: (e) => search(e.target.value),
      }),
      h(
        'select',
        { 'aria-label': 'Record filter', value: filter, onChange: (e) => select(e.target.value) },
        h('option', { value: '' }, 'All records'),
        Array.from(new Set(logs.flatMap(tags))).map((t) => h('option', { key: t }, t.replaceAll('_', ' '))),
      ),
      h('small', null, rows.length + ' of ' + logs.length + ' server records'),
    ),
    !rows.length &&
      h(
        'p',
        null,
        logs.length ? 'No matching records.' : 'No queries in server memory. Run one to see its audit trail.',
      ),
    rows.map((l, i) =>
      h(
        'div',
        { className: 'record', key: l.receipt_id || l.timestamp + i },
        h('div', { className: 'between' }, h('strong', null, l.question), badge(l.verification_status)),
        h('small', null, [l.timestamp, l.database_id, l.execution_time_ms + ' ms'].join(' · ')),
        h(
          'div',
          { className: 'outcomes' },
          [
            ['Semantic', l.semantic_verdict],
            ['Synthetic', l.counterfactual_status],
            ['Repair', l.repair_status],
          ].map(([label, value]) => h('span', { key: label }, label, badge(value))),
        ),
        l.receipt_id && h('small', null, 'Receipt · ' + l.receipt_id),
        diagnostic('Query details', l.status, { sql: l.sql, score: l.reliability_score, rows: l.row_count }),
        receipts.has(l.receipt_id) && h(EvidenceDNA, { receipt: receipts.get(l.receipt_id) }),
      ),
    ),
  )
}
function ConfigDialog({ close, children }) {
  const ref = useRef()
  useEffect(() => {
    const d = ref.current
    d.showModal()
    return () => d.close()
  }, [])
  return h('dialog', { ref, onCancel: close, 'aria-label': 'Settings' }, children)
}

function PinnedCheck() {
  const [key, pin] = useState(null),
    [file, load] = useState(null),
    [message, report] = useState('')
  const [busy, working] = useState(false)
  function field(name, change) {
    return h(
      'label',
      null,
      name,
      h('input', {
        type: 'file',
        accept: '.json',
        disabled: busy,
        onChange: (e) => {
          report('')
          change(e.target.files[0])
        },
      }),
    )
  }
  async function check() {
    working(true)
    try {
      if (file.size > 8388608 || key.size > 16384)
        return report('File too large. Use the CLI for receipts over 8 MiB.')
      const trusted = JSON.parse(await key.text())
      const receipt = JSON.parse(await file.text())
      const raw = (s) => Uint8Array.from(atob(s), (c) => c.charCodeAt(0))
      const bytes = raw(trusted.public_key)
      const fingerprint = Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', bytes)), (b) =>
        b.toString(16).padStart(2, '0'),
      ).join('')
      if (
        typeof receipt.payload !== 'string' ||
        Object.keys(receipt).sort().join(',') !== 'payload,signature'
      )
        throw Error()
      const body = JSON.parse(receipt.payload)
      if (body.header.key_id !== fingerprint) return report('Untrusted signing key for this receipt.')
      const verifier = await crypto.subtle.importKey('raw', bytes, 'Ed25519', false, ['verify'])
      const ok = await crypto.subtle.verify(
        'Ed25519',
        verifier,
        raw(receipt.signature),
        new TextEncoder().encode(receipt.payload),
      )
      report(
        ok
          ? 'Signature valid for pinned key · ' +
              fingerprint +
              ' · Recorded decision ' +
              body.chain.at(-1).data.verification.status
          : 'Invalid signature',
      )
    } catch {
      report('Verification unavailable. Check files and Ed25519 support.')
    } finally {
      working(false)
    }
  }
  return h(
    'details',
    { className: 'step' },
    h('summary', null, 'Independent offline signature check'),
    h(
      'p',
      null,
      'Use a public key you authenticated separately. Files stay in this browser. Use the CLI to recompute the evidence chain. Authenticity does not establish accuracy.',
    ),
    h(
      'div',
      { className: 'actions' },
      field('Trusted public key', pin),
      field('Signed receipt', load),
      h('button', { disabled: !key || !file || busy, onClick: check }, 'Check pinned key'),
    ),
    h('p', { role: 'status' }, message),
  )
}
