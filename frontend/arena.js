function Arena() {
  const [report, set] = useState(null)
  useEffect(() => {
    fetch('/static/evaluation.json')
      .then((r) => r.json())
      .then(set)
      .catch(() => set(false))
  }, [])
  if (!report)
    return h(
      'p',
      { role: 'status' },
      report === false ? 'Evaluation unavailable. Run backend/evaluate.py.' : 'Loading evaluation…',
    )
  const { results, summary, counts: c } = report
  const modes = Object.keys(summary)
  const categories = Array.from(new Set(results.map((r) => r.category)))
  return h(
    'div',
    { className: 'overview arena' },
    h(
      'section',
      { className: 'box hero' },
      h(
        'div',
        { className: 'kicker' },
        glyph('chart-no-axes-combined'),
        'Evaluation Arena / Independent offline benchmark · v' + report.version,
      ),
      h(
        'h1',
        null,
        c.cases +
          ' fixed candidates · ' +
          c.wrong +
          ' errors · ' +
          results.filter((r) => r.error === null).length +
          ' ambiguous',
      ),
      h(
        'p',
        null,
        'Same SQL across pipelines. Original candidates scored before repair. Synthetic testing contributed ' +
          c.additional_flags +
          ' additional detection.',
      ),
      h(
        'p',
        null,
        c.repaired_errors +
          '/' +
          c.wrong +
          ' errors repaired to sample match · ' +
          c.incorrect_accepted +
          '/' +
          c.accepted_repairs +
          ' accepted repairs disagreed with sample output.',
      ),
      h(
        'div',
        { className: 'actions' },
        h('a', { download: true, href: '/static/evaluation.json' }, 'Download JSON ↓'),
        h('a', { href: '/static/benchmark.html' }, 'Custom claim lab →'),
      ),
    ),
    h(
      'div',
      { className: 'comparisons' },
      modes.map((k) => {
        const m = summary[k]
        return h(
          'section',
          { className: 'box', key: k },
          h('h3', null, k === 'Full' ? 'NEURA-X Full' : k),
          h('strong', null, m.TP + ' / ' + c.wrong + ' errors flagged'),
          h('progress', { max: c.wrong, value: m.TP, 'aria-label': k + ' detection' }),
          h(
            'div',
            { className: 'matrix' },
            ['TP', 'FP', 'TN', 'FN'].map((key) => h('span', { key }, key, h('strong', null, m[key]))),
          ),
          h('p', null, 'Abstained ' + m.abstained + ' (' + (100 * m.abstention).toFixed(1) + '%)'),
          h(
            'p',
            null,
            'FP rate ' + (m.FPR * 100).toFixed(1) + '% · FN rate ' + (m.FNR * 100).toFixed(1) + '%',
          ),
          h('p', null, 'Median / p95 / max (ms)'),
          h('b', null, [m.median, m.p95, m.maximum].join(' / ')),
        )
      }),
    ),
    h(
      'section',
      { className: 'box' },
      h('h3', null, 'Interpretation'),
      h(
        'p',
        null,
        'FP and FN rates use decisive labeled cases only. Abstention uses all binary labels. Small paired templates, finite synthetic data and sample matches cannot establish general accuracy.',
      ),
      h(
        'p',
        null,
        'Separate probes · Offline generation ' +
          report.generation.filter((g) => g.match).length +
          '/5 exact sample matches · Explicit contradictions ' +
          c.contradictions +
          '/5 wrong scalar claims. Review flags include ' +
          report.claims.confusion_matrix.false_positive +
          '/5 supported claims.',
      ),
      diagnostic('Host and outcomes', 'Details', { host: report.host, counts: c, summary }),
    ),
    h(
      'section',
      { className: 'box' },
      h('h3', null, 'Full pipeline by category'),
      categories.map((category) => {
        const rows = results.filter((r) => r.category === category)
        return h(
          'details',
          { key: category, className: 'step' },
          h(
            'summary',
            null,
            category +
              ' · ' +
              rows.length +
              ' cases · ' +
              (rows.some((r) => r.error)
                ? rows.filter((r) => r.error && r.decisions.Full === 'FLAG').length +
                  '/' +
                  rows.filter((r) => r.error).length +
                  ' errors flagged'
                : 'No error label') +
              ' · ' +
              rows.filter((r) => r.error === false && r.decisions.Full === 'FLAG').length +
              ' false alarms · ' +
              rows.filter((r) => r.decisions.Full === 'ABSTAIN').length +
              ' abstained',
          ),
          rows.map((r) => diagnostic('#' + r.id + ' ' + r.question, r.decisions.Full, r)),
        )
      }),
    ),
  )
}
