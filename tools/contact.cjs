// Assemble actual browser captures in a local review grid.
const { chromium } = require('playwright-core'),
  fs = require('node:fs')
;(async () => {
  const b = await chromium.launch({ channel: 'msedge' })
  try {
    const p = await b.newPage({ viewport: { width: 1440, height: 1000 } })
    for (const [i, names] of [
      ['a', ['overview', 'welcome', 'voice', 'chat', 'trust', 'lab', 'repair']],
      ['b', ['evidence', 'arena', 'explore', 'history', 'settings', 'Audit', 'Hallucination']],
    ]) {
      const src = names.flatMap((name) =>
        ['dark', 'light'].map((mode) => 'docs/royal/' + mode + '-' + name + '.png'),
      )
      await p.setContent(
        '<style>body{margin:0;display:grid;grid-template-columns:1fr 1fr}img{width:720px}</style>' +
          src
            .map(
              (path) => '<img src="data:image/png;base64,' + fs.readFileSync(path).toString('base64') + '">',
            )
            .join(''),
      )
      await p.screenshot({ path: 'docs/royal/review-' + i + '.png', fullPage: true })
    }
  } finally {
    await b.close()
  }
})()
