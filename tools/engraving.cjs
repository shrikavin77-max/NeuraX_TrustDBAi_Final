// Engrave a continuous folded ribbon with cubic splines. No animation or network.
const fs = require('node:fs')
let seed = 821
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const curves = []
for (let i = 0; i <= 95; i++) {
  const t = i / 95,
    v = 1 - t,
    s = Math.sin(Math.PI * t),
    mix = (a, b) => Math.round(a * v + b * t)
  const path = [
    'M-30',
    mix(285, 195),
    'C',
    mix(101, 135),
    mix(319, 60),
    mix(146, 155),
    mix(202, 334),
    mix(253, 284),
    mix(124, 197),
    'S',
    mix(465, 449),
    mix(-9, -36),
    mix(505, 454),
    mix(100, 101),
    'C',
    mix(547, 463),
    mix(222, 183),
    mix(325, 368),
    mix(313, 212),
    mix(236, 263),
    mix(183, 139),
    'C',
    mix(166, 116),
    mix(82, -8),
    mix(276, 245),
    mix(-18, 170),
    mix(376, 334),
    mix(97, 201),
    'S',
    mix(534, 509),
    mix(216, 301),
    650,
    mix(67, 168),
  ].join(' ')
  const bright = i % 9 === 0
  curves.push(
    '<path opacity="' +
      (bright ? 0.95 : 0.26 + 0.47 * s).toFixed(2) +
      '" stroke-width="' +
      (bright ? 1 : 0.48) +
      '" d="' +
      path +
      '"/>',
  )
}
let dust = ''
for (let i = 0; i < 690; i++) {
  const x = Math.floor(rand() * 630),
    y = Math.floor(rand() * 314)
  dust +=
    '<circle cx="' +
    x +
    '" cy="' +
    y +
    '" r="' +
    (0.14 + rand() ** 4 * 1.12).toFixed(2) +
    '" opacity="' +
    (0.15 + rand() * 0.75).toFixed(2) +
    '"/>'
}
const stars = [
  [139, 109, 5],
  [325, 54, 9],
  [503, 163, 11],
  [241, 230, 6],
  [559, 59, 5],
  [198, 49, 3],
  [406, 239, 4],
  [78, 230, 5],
  [288, 122, 8],
]
fs.writeFileSync(
  'frontend/engraving.svg',
  `<svg viewBox="0 0 620 314" xmlns="http://www.w3.org/2000/svg">
<defs>
<linearGradient id="thread" x2="1" y2=".25">
<stop stop-color="#b47522"/><stop offset=".22" stop-color="#956321"/><stop offset=".36" stop-color="#ffdf91"/><stop offset=".43" stop-color="#fff3ca"/><stop offset=".49" stop-color="#e1a546"/><stop offset=".6" stop-color="#ffdc87"/><stop offset=".69" stop-color="#b27620"/><stop offset=".76" stop-color="#fff0af"/><stop offset=".87" stop-color="#dda03d"/><stop offset="1" stop-color="#97602a"/>
</linearGradient>
<radialGradient id="light"><stop stop-color="#ffdf82" stop-opacity=".85"/><stop offset="1" stop-color="#e0982a" stop-opacity="0"/></radialGradient>
<g id="flare"><circle r="3" fill="url(#light)"/><path fill="#fff8dc" d="M0 -1Q0 0 1 0Q0 0 0 1Q0 0 -1 0Q0 0 0 -1"/></g>
</defs>
<g fill="#fcd076">${dust}</g>
<g fill="none" stroke="url(#thread)">
<g opacity=".42" stroke-width=".6"><ellipse cx="346" cy="150" rx="164" ry="146" transform="rotate(-32 346 150)"/><circle cx="346" cy="150" r="129" stroke-dasharray="1 4"/><path d="M32 268 Q310 255 547 5 M30 102 Q350 0 620 263"/></g>
${curves.join('')}
</g>
${stars.map(([x, y, s]) => '<use href="#flare" transform="translate(' + x + ' ' + y + ') scale(' + s + ')"/>').join('')}
</svg>`,
)
