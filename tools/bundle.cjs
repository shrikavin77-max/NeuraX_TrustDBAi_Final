const fs = require('node:fs')
const dir = 'frontend/vendor/'
fs.mkdirSync(dir, { recursive: true })
for (const [pkg, path] of Object.entries({
  react: 'umd/react.production.min.js',
  'react-dom': 'umd/react-dom.production.min.js',
  'chart.js': 'dist/chart.umd.min.js',
  '@kurkle/color': null,
  tailwindcss: null,
})) {
  const root = 'node_modules/' + pkg + '/'
  const license = fs.readdirSync(root).find((n) => /^license/i.test(n))
  fs.copyFileSync(root + license, dir + pkg.replace('/', '-') + '.LICENSE.txt')
  if (path) fs.copyFileSync(root + path, dir + path.split('/').pop())
}
require('node:child_process').execFileSync(
  process.execPath,
  [
    'node_modules/tailwindcss/lib/cli.js',
    '--content',
    'frontend/*.{html,js}',
    '-i',
    'tools/input.css',
    '-o',
    dir + 'utilities.css',
    '--minify',
  ],
  { stdio: 'inherit' },
)

// Copy only the Latin variable faces and line icons used by the interface.
for (const font of ['dm-sans', 'cinzel', 'playfair-display']) {
  const src = 'node_modules/@fontsource-variable/' + font + '/'
  fs.copyFileSync(src + 'LICENSE', dir + font + '.LICENSE.txt')
  for (const style of font === 'playfair-display' ? ['normal', 'italic'] : ['normal']) {
    fs.copyFileSync(
      src + 'files/' + font + '-latin-wght-' + style + '.woff2',
      dir + font + '-' + style + '.woff2',
    )
  }
}
const icons =
  'layout-dashboard messages-square message-square-plus search pin message-square shield-check flask-conical wand-sparkles dna chart-no-axes-combined database history settings sun moon panel-left-close panel-left-open menu x chevron-down chevron-right arrow-right arrow-up-right arrow-up paperclip mic audio-lines play pause square circle-help copy check check-check trash-2 pencil ellipsis pin-off sparkles crown file-check-2 clock-3 circle-check shield-alert code-xml split key-round layers-3 scan-search fingerprint table-2 circle-alert circle-dashed refresh-cw git-compare-arrows workflow volume-2 gallery-vertical-end hard-drive cpu lock-keyhole plus download upload cloud-off command atom book-open folder-search list-filter'.split(
    ' ',
  )
fs.copyFileSync('node_modules/lucide-static/LICENSE', dir + 'lucide.LICENSE.txt')
fs.writeFileSync(
  dir + 'icons.svg',
  '<svg xmlns="http://www.w3.org/2000/svg">' +
    icons
      .map((id) => {
        const svg = fs.readFileSync('node_modules/lucide-static/icons/' + id + '.svg', 'utf8')
        return (
          '<symbol id="' +
          id +
          '" viewBox="0 0 24 24">' +
          svg.split(/<svg[^>]*>/)[1].split('</svg>')[0] +
          '</symbol>'
        )
      })
      .join('') +
    '</svg>',
)
