function glyph(name, size = 18) {
  return h(
    'svg',
    {
      'aria-hidden': true,
      width: size,
      height: size,
      viewBox: '0 0 24 24',
      className: 'glyph',
      fill: 'none',
      stroke: 'currentColor',
      strokeWidth: 1.7,
      strokeLinecap: 'round',
      strokeLinejoin: 'round',
    },
    h('use', { href: '/static/vendor/icons.svg#' + name }),
  )
}
function tool(icon, label, onClick, props = {}) {
  return h(
    'button',
    { type: 'button', className: 'tool', title: label, 'aria-label': label, onClick, ...props },
    glyph(icon),
  )
}
function mark(size = 36) {
  return h('img', { src: '/static/mark.svg', width: size, height: size, alt: '', className: 'seal' })
}
function Modal({ title, close, children, styleName = '' }) {
  const ref = useRef()
  useEffect(() => {
    const d = ref.current
    d.showModal()
    return () => d.close()
  }, [])
  return h(
    'dialog',
    {
      ref,
      'aria-label': title,
      onCancel: close,
      className: styleName,
      onClick: (e) => {
        if (e.target === ref.current) close()
      },
    },
    h(
      'div',
      { className: 'modal-content' },
      h('div', { className: 'between' }, h('h2', null, title), tool('x', 'Close', close)),
      children,
    ),
  )
}
const destinations = {
  overview: ['Overview', 'layout-dashboard'],
  ask: ['AI Query Workspace', 'messages-square'],
  trust: ['Trust Intelligence', 'shield-check'],
  lab: ['Counterfactual Lab', 'flask-conical'],
  repair: ['AutoHeal Studio', 'wand-sparkles'],
  dna: ['Evidence DNA', 'dna'],
  arena: ['Evaluation Arena', 'chart-no-axes-combined'],
  explore: ['Database Manager', 'database'],
  history: ['Audit History', 'history'],
  settings: ['Settings', 'settings'],
  audit: ['Audit an answer', 'scan-search'],
  hallucination: ['Hallucination Lab', 'shield-alert'],
}
function Sidebar({filter,legacy,restorePrompt,forgetPrompt,
  tab,
  go,
  archive,
  newChat,
  open,
  library,
  theme,
  toggle,
  compact,
  collapse,
  mobile,
  close,
}) {
  const [hidden, hide] = useState({})
  const [connection, set] = useState('Checking API')
  useEffect(() => {
    const ctrl = new AbortController()
    async function ping() {
      try {
        const r = await fetch('/health', { signal: ctrl.signal, cache: 'no-store' })
        set((await r.json()).status === 'healthy' ? 'API connected' : 'API unavailable')
      } catch {
        if (!ctrl.signal.aborted) set('API unavailable')
      }
    }
    ping()
    const timer = setInterval(ping, 30000)
    return () => {
      clearInterval(timer)
      ctrl.abort()
    }
  }, [])
  function button(id, name, icon, action, active = false) {
    return h(
      'button',
      {
        className: 'nav-link',
        key: id,
        id: 'nav-' + id,
        onClick: action,
        'aria-label': name,
        title: name,
        'aria-current': active ? 'page' : undefined,
      },
      glyph(icon, 18),
      h('span', null, name),
    )
  }
  const link = (id) => button(id, ...destinations[id], () => go(id), id === tab)
  function group(title, content) {
    return h(
      'section',
      null,
      h(
        'button',
        {
          className: 'nav-group',
          'aria-expanded': !hidden[title],
          onClick: () => hide({ ...hidden, [title]: !hidden[title] }),
        },
        title,
        glyph('chevron-down', 13),
      ),
      (!hidden[title] || compact) && content,
    )
  }
  return h(
    'aside',
    { className: 'side' },
    h(
      'div',
      { className: 'brand' },
      h(
        'button',
        { onClick: () => go('overview'), 'aria-label': 'NEURA-X home' },
        mark(35),
        h('span', null, 'NEURA-X'),
      ),
      mobile
        ? tool('x', 'Close menu', close)
        : tool(
            compact ? 'panel-left-open' : 'panel-left-close',
            compact ? 'Expand sidebar' : 'Collapse sidebar',
            collapse,
            { 'aria-expanded': !compact },
          ),
    ),
    h(
      'nav',
      { 'aria-label': 'Workspaces' },
      group('Workspace', [link('overview'), link('ask')]),
      group(
        'Conversations',
        h(
          React.Fragment,
          null,
          button('new', 'New conversation', 'message-square-plus', newChat),
          button('search','Search conversations','search',()=>{hide({...hidden,Conversations:false});library(filter?'':'all')}),
          !compact && h(ConversationLibrary,{archive,open,initial:filter,close:()=>library(''),legacy,restorePrompt,forgetPrompt}),
        ),
      ),
      group('Trust and intelligence', ['trust', 'hallucination', 'lab', 'repair', 'dna'].map(link)),
      group('Management', ['arena', 'explore', 'history'].map(link)),
    ),
    h(
      'footer',
      null,
      link('settings'),
      compact
        ? tool(theme === 'dark' ? 'sun' : 'moon', 'Switch theme', toggle, { id: 'theme-toggle' })
        : h(
            'div',
            { className: 'switch', id: 'theme-toggle' },
            ['light', 'dark'].map((mode) =>
              h(
                'button',
                {
                  key: mode,
                  'aria-label': mode === 'light' ? 'Light' : 'Dark',
                  'aria-pressed': theme === mode,
                  onClick: () => {
                    if (theme !== mode) toggle()
                  },
                },
                glyph(mode === 'light' ? 'sun' : 'moon', 16),
                mode,
              ),
            ),
          ),
      h(
        'small',
        { className: 'connection', title: connection },
        h('i', { 'data-live': connection === 'API connected' }),
        h('span', null, connection),
      ),
    ),
  )
}
function RoyalHeader({ tab, db, choose, databases, provider, menu, library, help, busy }) {
  const [label, icon] = destinations[tab]
  return h(
    'header',
    { className: 'mast' },
    tool('menu', 'Open menu', menu, { className: 'only-mobile tool' }),
    h('div', { className: 'breadcrumb' }, glyph(icon, 19), label),
    h('div', { className: 'grow' }),
    h(
      'label',
      { className: 'catalog-select' },
      glyph('database', 16),
      h(
        'select',
        {
          id: 'db-selector',
          'aria-label': 'Database',
          value: db,
          disabled: busy,
          onChange: (e) => choose(e.target.value),
        },
        !databases.some((d) => d.id === db) &&
          h('option', { value: db, disabled: true }, 'Database unavailable'),
        databases.map((d) => h('option', { key: d.id, value: d.id }, d.name)),
      ),
      glyph('chevron-down', 14),
    ),
    h(
      'span',
      { className: 'provider' },
      glyph(provider === 'offline' ? 'cpu' : 'workflow', 16),
      provider === 'offline' ? 'Offline engine' : provider,
    ),
    tool('circle-help', 'Help', help),
  )
}
function Overview({ logs, dbs, go, startDemo, open, archive }) {
  const [report, set] = useState(null)
  useEffect(() => {
    fetch('/static/evaluation.json')
      .then((r) => r.json())
      .then(set)
      .catch(() => set(false))
  }, [])
  const metrics = [
    ['Databases', dbs.length || '—', 'database', 'explore'],
    [
      'Verified answers',
      logs?.filter((l) => l.verification_status === 'VERIFIED').length,
      'shield-check',
      'history',
    ],
    ['SQL repairs', logs?.filter((l) => l.repair_status === 'REPAIRED').length, 'wand-sparkles', 'history'],
    ['Signed receipts', logs?.filter((l) => l.receipt_id).length, 'file-check-2', 'history'],
  ]
  return h(
    'div',
    { className: 'stack home' },
    h(
      'section',
      { className: 'hero' },
      h('div', { className: 'art', 'aria-hidden': true }),
      h('div', { className: 'kicker' }, glyph('crown', 17), 'TrustDB AI', h('i'), 'Royal Edition'),
      h('h1', null, "Don't just get answers.", h('br'), h('em', null, 'Get proof.')),
      h(
        'div',
        { className: 'actions' },
        h(
          'button',
          { className: 'gold-btn', onClick: () => go('ask') },
          glyph('sparkles', 17),
          'Ask a question',
          glyph('arrow-right', 16),
        ),
        h('button', { onClick: startDemo }, glyph('play', 15), 'Grand Finale demo'),
      ),
    ),
    h(
      'div',
      { className: 'metrics' },
      metrics.map(([label, n, icon, id]) =>
        h(
          'button',
          {
            key: label,
            className: 'metric',
            onClick: () => go(id),
            title: id === 'history' ? 'From the last 100 server records' : 'Registered databases',
          },
          h('i', null, glyph(icon, 22)),
          h('span', null, label, h('strong', null, n ?? '—')),
          glyph('arrow-up-right', 15),
        ),
      ),
    ),
    h(
      'div',
      { className: 'home-grid' },
      h(
        'section',
        { className: 'box' },
        h(
          'div',
          { className: 'between' },
          h('h2', null, 'Evaluation snapshot'),
          h(
            'button',
            { className: 'jump', onClick: () => go('arena') },
            'Open arena',
            glyph('arrow-up-right', 15),
          ),
        ),
        report
          ? h(
              React.Fragment,
              null,
              h('p', null, 'SQL errors detected · ' + report.counts.cases + ' controlled cases'),
              h(
                'div',
                { className: 'bars' },
                Object.entries(report.summary).map(([name, m], i) =>
                  h(
                    'div',
                    { key: name },
                    h('span', null, ['Conventional SQL', 'Static audit', 'NEURA-X'][i]),
                    h('progress', { max: report.counts.wrong, value: m.TP, 'aria-label': name + ' flags' }),
                    h('b', null, m.TP + ' / ' + report.counts.wrong),
                  ),
                ),
              ),
              h(
                'small',
                { className: 'footnote' },
                glyph('wand-sparkles', 15),
                report.counts.repaired_errors + ' repairs matched reference results.',
              ),
            )
          : h('p', null, report === false ? 'Evaluation unavailable.' : 'Loading benchmark…'),
      ),
      h(
        'section',
        { className: 'box' },
        h(
          'div',
          { className: 'between' },
          h('h2', null, 'Recent activity'),
          h(
            'button',
            { className: 'jump', onClick: () => go('history') },
            'Audit history',
            glyph('arrow-up-right', 15),
          ),
        ),
        !logs?.length
          ? h(
              'div',
              { className: 'blank' },
              glyph('history', 29),
              h('strong', null, logs ? 'No queries yet' : 'Activity unavailable'),
              h('p', null, 'Your latest server checks will appear here.'),
              h(
                'button',
                { onClick: () => go('ask'), className: 'jump' },
                'Start a query',
                glyph('arrow-right', 14),
              ),
            )
          : logs.slice(0, 3).map((l, i) =>
              h(
                'button',
                {
                  key: i,
                  className: 'activity-line',
                  onClick: () => {
                    const chat = archive.items.find((t) =>
                      t.messages.some((m) => m.receiptId && m.receiptId === l.receipt_id),
                    )
                    chat ? open(chat) : go('history')
                  },
                },
                h('span', null, l.question, h('small', null, l.timestamp)),
                badge(l.verification_status),
              ),
            ),
      ),
    ),
    h(
      'section',
      { className: 'suite' },
      h('h2', null, 'Verification suite'),
      h(
        'div',
        { className: 'metrics' },
        ['trust', 'hallucination', 'lab', 'repair', 'dna'].map((id, i) =>
          h(
            'button',
            { key: id, onClick: () => go(id) },
            glyph(destinations[id][1], 24),
            glyph('arrow-up-right', 15),
            h('strong', null, destinations[id][0]),
            h(
              'small',
              null,
              ['Trace a decision', 'Check a claim', 'Test synthetic inputs', 'Compare SQL changes', 'Inspect signed records'][
                i
              ],
            ),
          ),
        ),
      ),
    ),
  )
}
function tone(status) {
  const name = String(status || '').toUpperCase()
  if (
    [
      'SAFE',
      'ALIGNED',
      'VERIFIED',
      'SUCCESS',
      'PASS',
      'PASSED',
      'REPAIRED',
      'SUPPORTED',
      'COMPLETE',
      'EXECUTED',
    ].includes(name)
  )
    return 'pass'
  if (
    [
      'ERROR',
      'FAIL',
      'FAILED',
      'MISMATCH',
      'COUNTEREXAMPLE',
      'UNVERIFIED',
      'CONTRADICTED',
      'TIMEOUT',
      'BLOCKED',
      'REPAIR_FAILED',
    ].includes(name)
  )
    return 'fail'
  if (
    [
      'WARNING',
      'INCONCLUSIVE',
      'NEEDS REVIEW',
      'CLARIFICATION_REQUIRED',
      'MOSTLY VERIFIED',
      'INCOMPLETE',
    ].includes(name)
  )
    return 'warn'
  return 'neutral'
}
function badge(status) {
  return h('span', { className: 'status ' + tone(status) }, status?.replaceAll('_', ' ') || 'Unavailable')
}
