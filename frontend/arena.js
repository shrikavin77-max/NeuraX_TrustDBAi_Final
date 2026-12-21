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
  const labels = {
    Conventional: 'Execution-Only Baseline',
    Static: 'Semantic SQL Verification',
    Full: 'Full Verification + Counterfactual',
  }
  const descriptions = {
    Conventional: 'Accepts SQL that runs successfully. All ' + c.wrong +
      ' faulty queries ran, so it flagged none. It never checks whether the SQL answers the question.',
    Static: 'Compares the SQL with the question and database schema to spot errors such as a missing filter or a wrong calculation.',
    Full: 'Adds tests on synthetic data to expose errors that semantic checks can miss. It can abstain when the tests are inconclusive.',
  }
  const definitions = {
    TP: 'True positive · Faulty SQL correctly flagged.',
    FP: 'False positive · Correct SQL mistakenly flagged.',
    TN: 'True negative · Correct SQL correctly accepted.',
    FN: 'False negative · Faulty SQL mistakenly accepted.',
    Abstention: 'The verifier neither accepted nor flagged the SQL. The percentage uses all labeled candidates.',
    Latency: 'Processing time per candidate in milliseconds on the benchmark host. Median is the middle time, p95 covers 95% of runs, and max is the slowest.',
  }
  function term(mode, key) {
    const id = 'arena-' + mode + '-' + key
    return h('bdi', { className: 'arena-term' },
      h('button', { type: 'button', 'aria-describedby': id,
        onMouseEnter: e => e.currentTarget.removeAttribute('data-dismissed'),
        onFocus: e => e.currentTarget.removeAttribute('data-dismissed'),
        onClick: e => { e.currentTarget.removeAttribute('data-dismissed'); e.currentTarget.focus() },
        onKeyDown: e => { if (e.key === 'Escape') e.currentTarget.setAttribute('data-dismissed', '') },
      }, key),
      h('small', { id, role: 'tooltip' }, definitions[key]))
  }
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
        'These fixed benchmark results describe this controlled test only. They do not measure your conversations or universal AI accuracy.',
      ),
      h(
        'p',
        null,
        'Error detection rate is the share of faulty queries flagged. An abstention on a faulty query counts as undetected. Overall accuracy would also count correct queries accepted. The bars show detection only.',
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
          h('h3', null, labels[k]),
          h('p', null, descriptions[k]),
          h('strong', null, m.TP + ' / ' + c.wrong + ' errors flagged · ' + (100 * m.detection).toFixed(1) + '%'),
          h('progress', { max: c.wrong, value: m.TP, 'aria-label': labels[k] + ' error detection' }),
          h(
            'div',
            { className: 'matrix' },
            ['TP', 'FP', 'TN', 'FN'].map((key) => h('span', { key }, term(k, key), h('strong', null, m[key]))),
          ),
          h('p', { className: 'arena-help' }, term(k, 'Abstention'), ' · ' + m.abstained + ' (' + (100 * m.abstention).toFixed(1) + '%)'),
          h(
            'p',
            null,
            'FP rate ' + (m.FPR * 100).toFixed(1) + '% · FN rate ' + (m.FNR * 100).toFixed(1) + '%',
          ),
          h('p', { className: 'arena-help' }, term(k, 'Latency'), ' · Median / p95 / max (ms)'),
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
