function Trace({ r }) {
  if (!r)
    return h(
      'section',
      { className: 'box blank' },
      glyph('shield-check', 30),
      h('h2', null, 'Verification trace'),
      h('p', null, 'Run a query or open a saved conversation to see its completed checks.'),
    )
  const a = r.original_semantic_audit || r.semantic_audit
  const cf = r.original_counterfactual || r.counterfactual
  const intent = r.intent_contract
  const step = (name) => r.trust_pipeline?.find((t) => t.name === name)
  const execution = step('Database Executed')
  const generation = step('SQL Query Generated')
  const attempt = r.repair_trace?.at(-1)
  const header = r.evidence_dna && JSON.parse(r.evidence_dna.payload).header
  const stages = [
    [
      'scan-search',
      'Understand intent',
      intent ? (intent.complete ? 'COMPLETE' : 'INCOMPLETE') : null,
      intent?.question,
      intent,
    ],
    [
      'code-xml',
      'SQL candidate',
      generation?.status ?? (r.original_sql ? 'Recorded' : null),
      generation?.description || r.provider_used,
      r.original_sql || r.generated_sql,
    ],
    ['shield-check', 'Security validation', r.security?.status, r.security?.mode, r.security],
    [
      'split',
      'Semantic audit',
      a?.verdict,
      a?.reason || 'Compare the candidate structure with the intent contract.',
      a,
      a?.latency_ms,
    ],
    ['flask-conical', 'Synthetic challenge', cf?.status, cf?.reason, cf, cf?.latency_ms],
    ['wand-sparkles', 'AutoHeal', r.repair_status, r.repair_reason, r.repair_trace, r.total_repair_latency],
    [
      'refresh-cw',
      'Reverification',
      attempt
        ? attempt.counterfactual?.status || 'SKIPPED'
        : r.repair_status === 'NOT_REQUIRED'
          ? 'NOT_REQUIRED'
          : 'SKIPPED',
      attempt?.reason || 'No repair trial recorded.',
      attempt,
      attempt?.counterfactual?.latency_ms,
    ],
    [
      'database',
      'Database execution',
      execution?.status,
      execution?.description,
      { execution, sql: r.final_sql, rows: r.row_count },
      execution?.status === 'SUCCESS' ? r.execution_time_ms : null,
    ],
    [
      'file-check-2',
      'Claim verification',
      execution?.status === 'SKIPPED' ? 'SKIPPED' : r.verification?.status,
      r.verification?.reason,
      { verification: r.verification, claims: r.claims },
      r.verification_latency_ms,
    ],
    [
      'fingerprint',
      'Evidence signing',
      header ? 'Signed' : null,
      header ? 'Verify the signature in Evidence DNA.' : 'No signed receipt recorded.',
      header,
    ],
  ]
  return h(
    'section',
    { className: 'box trace' },
    h('div', { className: 'between' }, h('h2', null, 'Verification trace'), badge(r.verification?.status)),
    h('p', null, 'Completed checks · Rule scores are heuristic. Expand a stage to inspect the record.'),
    h(
      'div',
      { className: 'spine' },
      stages.map(([icon, title, state, detail, data, time]) =>
        h(
          'details',
          { key: title },
          h(
            'summary',
            null,
            h('i', null, glyph(icon, 17)),
            h('span', null, h('strong', null, title), h('small', null, detail)),
            time != null && h('small', null, time + ' ms'),
            badge(state),
            glyph('chevron-down', 15),
          ),
          h('pre', null, JSON.stringify(data ?? null, null, 2)),
        ),
      ),
    ),
  )
}
function Worlds({ result }) {
  const [chosen, select] = useState(null)
  const test =
    result.tests.find((t) => t.world === chosen) || result.tests.find((t) => t.witness) || result.tests[0]
  const w = test?.witness
  return h(
    'section',
    { className: 'worlds' },
    h(
      'div',
      { className: 'between' },
      h('h3', null, 'Synthetic environments'),
      h(
        'small',
        null,
        result.executed + (result.executed === 1 ? ' run · ' : ' runs · ') + result.latency_ms + ' ms',
      ),
    ),
    h(
      'div',
      { className: 'world-grid' },
      result.tests.map((t) =>
        h(
          'button',
          { key: t.world, 'aria-pressed': t === test, onClick: () => select(t.world) },
          glyph('layers-3'),
          h('strong', null, t.world),
          badge(t.status),
        ),
      ),
    ),
    test &&
      h(
        'div',
        { className: 'duel' },
        ['expected', 'observed'].map((key, i) =>
          h(
            'div',
            { key, className: w ? (i ? 'fail' : 'pass') : 'neutral' },
            h(
              'div',
              { className: 'kicker' },
              glyph(i ? 'database' : 'workflow', 16),
              i ? 'Observed · SQL' : 'Expected · Python',
            ),
            h(
              'strong',
              null,
              w
                ? w[key] === null
                  ? 'Missing row'
                  : w[key].length === 1
                    ? JSON.stringify(w[key][0])
                    : JSON.stringify(w[key])
                : test[key + '_count'] + ' rows',
            ),
            w && h('small', null, 'Differing row ' + (w.index + 1) + ' · ' + test[key + '_count'] + ' total'),
          ),
        ),
      ),
    w &&
      h(
        'details',
        { className: 'fixtures' },
        h('summary', null, 'Synthetic inputs · inspect fixture rows'),
        Object.entries(w.synthetic_inputs).map(([table, rows]) =>
          h(
            'div',
            { key: table },
            h('h3', null, table),
            h('small', null, 'Synthetic only · up to 12 records'),
            rows.length
              ? h(DataTable, { columns: Object.keys(rows[0]), rows })
              : h('p', null, 'Empty fixture'),
          ),
        ),
      ),
    h('p', null, result.reason),
  )
}
function SemanticLab({ onRepair, repair }) {
  const initial = semanticCases.findIndex((a) => a[0].startsWith('Precision'))
  const [index, pick] = useState(initial),
    [sql, edit] = useState(semanticCases[initial][3])
  const [result, set] = useState(null),
    [busy, wait] = useState(false)
  const [, database_id, question] = semanticCases[index]
  const audit = result?.original_semantic_audit || result?.semantic_audit
  const before = result?.original_counterfactual || result?.counterfactual
  async function run(autoheal) {
    if (autoheal) onRepair()
    wait(true)
    set(null)
    try {
      const res = await fetch('/api/query/semantic-audit', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ database_id, question, custom_sql: sql, autoheal }),
      })
      const data = await res.json()
      set(res.ok ? data : { error: typeof data.detail === 'string' ? data.detail : 'Validation failed.' })
    } catch {
      set({ error: 'Audit service unavailable.' })
    } finally {
      wait(false)
    }
  }
  return h(
    'div',
    { className: 'stack studio' },
    h(
      'div',
      { className: 'between' },
      h(
        'div',
        null,
        h(
          'div',
          { className: 'kicker' },
          glyph(repair ? 'wand-sparkles' : 'flask-conical'),
          'Isolated SQLite',
        ),
        h('h1', null, repair ? 'AutoHeal Studio' : 'Counterfactual Lab'),
      ),
      h(
        'select',
        {
          'aria-label': 'Scenario',
          value: index,
          disabled: busy,
          onChange: (e) => {
            const i = +e.target.value
            pick(i)
            edit(semanticCases[i][3])
            set(null)
          },
        },
        semanticCases.map(([name], i) => h('option', { key: i, value: i }, name)),
      ),
    ),
    h(
      'section',
      { className: 'box trial' },
      h(
        'div',
        { className: 'split' },
        h(
          'div',
          null,
          h('div', { className: 'kicker' }, 'Question · ' + database_id),
          h('h2', null, question),
          h(
            'p',
            null,
            index === initial
              ? 'Rounding can change an average even when the function and column match.'
              : 'Compare query behavior with the independently extracted contract.',
          ),
        ),
        h(
          'label',
          null,
          h('div', { className: 'kicker' }, 'Candidate SQL'),
          h('textarea', {
            'aria-label': 'Candidate SQL',
            value: sql,
            disabled: busy,
            onChange: (e) => {
              edit(e.target.value)
              set(null)
            },
          }),
        ),
      ),
      h(
        'div',
        { className: 'between' },
        h('small', null, 'Controlled inputs include intentionally faulty SQL. Synthetic data only.'),
        h(
          'div',
          { className: 'actions' },
          h(
            'button',
            {
              className: repair || before ? '' : 'gold-btn',
              disabled: busy || !sql.trim(),
              onClick: () => run(false),
            },
            glyph('flask-conical', 16),
            'Audit candidate',
          ),
          h(
            'button',
            {
              className: repair || before?.status === 'COUNTEREXAMPLE' ? 'gold-btn' : '',
              disabled: busy || !sql.trim(),
              onClick: () => run(true),
            },
            glyph('wand-sparkles', 16),
            'Audit and Repair',
          ),
        ),
      ),
    ),
    busy && h('p', { role: 'status' }, 'Running controlled checks…'),
    result &&
      (result.error
        ? h('p', { role: 'alert' }, result.error)
        : h(
            'section',
            { className: 'box outcome' },
            h(
              'div',
              { className: 'outcomes' },
              h('span', null, 'Static audit ', badge(audit?.verdict)),
              h('span', null, 'Synthetic test ', badge(before?.status)),
              h('span', null, 'AutoHeal ', badge(result.repair_status)),
            ),
            repair && h(AutoHealPanel, { data: result, studio: true }),
            before && h(Worlds, { result: before }),
            result.repair_status === 'REPAIRED' &&
              h(
                'div',
                { className: 'holdout' },
                h('h3', null, 'After repair ', badge(result.counterfactual.status)),
                h(Worlds, { result: result.counterfactual }),
              ),
            h(
              'details',
              { className: 'step' },
              h('summary', null, 'Intent contract and semantic checks', glyph('chevron-down')),
              h(IntentPanel, { data: result }),
            ),
          )),
  )
}
function SignedChain({ body }) {
  return h(
    'div',
    { className: 'spine dna-chain' },
    body.chain.map((s, i) =>
      h(
        'details',
        { key: s.stage },
        h(
          'summary',
          null,
          h('i', null, String(i + 1).padStart(2, '0')),
          h('strong', null, s.stage.replaceAll('_', ' ')),
          h('code', null, s.hash.slice(0, 18) + '…'),
          glyph('chevron-down', 15),
        ),
        h('pre', null, JSON.stringify(s, null, 2)),
      ),
    ),
  )
}
