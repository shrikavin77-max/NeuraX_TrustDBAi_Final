const { chromium } = require('playwright-core'),
  { spawn } = require('node:child_process')
;(async () => {
  const server = spawn(
    '.venv/Scripts/python.exe',
    [
      '-c',
      `import sys,tempfile,uvicorn
sys.path.insert(0,'backend')
from app import config
with tempfile.TemporaryDirectory() as directory:
 config.UPLOAD_DIR=config.Path(directory)
 uvicorn.run('app.main:app',host='127.0.0.1',port=8149,log_level='error')`,
    ],
    { stdio: 'inherit' },
  )
  let browser
  try {
    browser = await chromium.launch({ channel: 'msedge' })
    const p = await browser.newPage({ viewport: { width: 1366, height: 768 } })
    const errors = []
    p.on('pageerror', (e) => console.error(e))
    await p.route('**/*', (route) => {
      const url = route.request().url()
      if (url.startsWith('http://127.0.0.1:8149/')) return route.continue()
      errors.push('external request blocked')
      return route.abort()
    })
    p.on('pageerror', (e) => errors.push(e.message))
    p.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text())
    })
    p.on('response', (r) => {
      if (r.status() >= 400) console.log(r.status(), r.url())
    })
    require('node:fs').mkdirSync('docs/royal/regression',{recursive:true})
    const shot = async (name) => {
      await p.waitForTimeout(260)
      await p.screenshot({ path: 'docs/royal/regression/' + name + '.png', animations: 'disabled' })
    }
    const url = 'http://127.0.0.1:8149'
    for (let i = 0; i < 60; i++) {
      if (await fetch(url + '/health').catch(() => false)) break
      await p.waitForTimeout(200)
    }
    if (server.exitCode !== null) throw Error('server failed')
    p.setDefaultTimeout(8000)
    await p.goto(url, { waitUntil: 'domcontentloaded', timeout: 35000 })
    await p.waitForTimeout(1100)
    const click = (s) => p.locator(s).click()
    const button = (name) => p.getByRole('button', { name, exact: true }).click()
    const contains = (s) => p.getByText(s, { exact: false }).filter({ visible: true }).first().waitFor()
    if (process.argv.includes('--interactions'))
      await require('./interactions.cjs')({ p, click, button, contains, shot, errors })
    else
      for (const mode of ['dark', 'light']) {
        if (mode === 'light') await button('Light')
        const capture = (name) => shot(mode + '-' + name)
        await click('#nav-overview')
        await capture('overview')
        await click('#nav-new')
        await capture('welcome')
        await click('#voice-input-btn')
        await capture('voice')
        await p.keyboard.press('Escape')
        await click('#nav-overview')
        await button('Grand Finale demo')
        await contains('Arun')
        await p.locator('.answer-main').first().waitFor()
        await capture('chat')
        await button('Refine question')
        if ((await p.locator('#query-input').inputValue()) !== 'Who has the highest attendance?')
          throw Error('Wrong question')
        await button('Clear input')
        await click('#nav-trust')
        await capture('trust')
        if ((await p.locator('.trace details').count()) !== 10) throw Error('Missing timeline')
        await p.locator('.trace summary').first().click()
        await p.locator('.trace pre').first().waitFor()
        await button('2 · Challenge')
        const current = p.locator('.studio')
        await current.getByRole('heading',{name:'Who has the highest attendance?',exact:true}).waitFor()
        const receipt = (await current.getByText(/Ask receipt/).innerText()).split(' · ')[1]
        if (!receipt || !await current.getByText(/college_records/).count()) throw Error('Missing Ask context')
        await current.getByText('PASSED', {exact:true}).first().waitFor()
        await button('Recheck SQL')
        await contains('Separate synthetic recheck')
        await button('3 · Repair')
        await contains('No repair required —')
        if(await current.getByText('Audit and Repair').count()) throw Error('Unnecessary repair')
        await button('4 · Receipt')
        await contains(receipt)
        await button('2 · Challenge')
        await button('Demo Scenarios')
        await button('Audit candidate')
        await contains('COUNTEREXAMPLE')
        await contains('6.625')
        if ((await p.locator('.duel .fail strong').innerText()) !== '7') throw Error('unexpected witness')
        await p.locator('.fixtures summary').click()
        await p.locator('.fixtures table').waitFor()
        await p.locator('.fixtures summary').click()
        await p.locator('main').evaluate((el) => (el.scrollTop = 0))
        await capture('lab')
        await button('3 · Repair')
        await contains('Average price of products')
        await contains('COUNTEREXAMPLE')
        await button('Audit and Repair')
        await contains('REPAIRED')
        await p.locator('.outcome').evaluate((el) => el.scrollIntoView({ block: 'start' }))
        await capture('repair')
        await p.locator('.holdout .world-grid button').last().click()
        await p.locator('.holdout button[aria-pressed=true]').getByText('holdout', { exact: true }).waitFor()
        await button('4 · Receipt')
        await contains('Demo Scenarios · Synthetic only · ecommerce_store')
        await button('Verify signature')
        await contains('Signature valid')
        await p.locator('main').evaluate((el) => (el.scrollTop = 0))
        await capture('evidence')
        if ((await p.locator('.dna-chain').first().locator('details').count()) !== 12) throw Error('Missing stages')
        await p.locator('.dna-chain summary').first().click()
        await p.locator('.dna-chain pre').first().waitFor()
        await button('5 · Evaluate')
        await contains('Full pipeline by category')
        await capture('arena')
        await contains('Independent offline benchmark')
        await button('Exit guide')
        await click('#nav-new')
        const input = p.locator('#query-input')
        await input.fill('Compose an emotional sonnet about the rainy monsoon season in Paris')
        const unsupported = p.waitForResponse(r => r.url().endsWith('/api/query'))
        await input.press('Enter')
        await unsupported
        await p.locator('.turn').first().waitFor()
        await click('#nav-lab')
        await contains('Verification limited.')
        await click('#nav-repair')
        await contains('Verification limited.')
        if (await p.getByText(/No repair required/).count()) throw Error('Unsupported query marked as passed')
        await click('#nav-dna')
        await contains('Compose an emotional sonnet')
        await button('Verify signature')
        await contains('Signature valid')
        for (const id of ['history', 'explore', 'settings']) {
          await click('#nav-' + id)
          await capture(id)
          if (id === 'explore') {
            await p.getByLabel('Find database').fill('student_id')
            await p.locator('.catalog-grid button[aria-expanded=false]').first().click()
            await p.locator('.sample summary').first().click()
            await p.locator('.sample table').first().waitFor()
            await p.getByLabel('Find database').fill('')
          }
        }
        await p.keyboard.press('Escape')
        for (const label of ['Audit an answer', 'Hallucination Lab']) {
          await click('#nav-trust')
          if(label==='Hallucination Lab'){
          await click('#nav-hallucination')
          await p.locator('[aria-label="Scenario database"]').selectOption('ecommerce_store')
          if(await p.inputValue('#db-selector')!=='ecommerce_store')throw Error('database mismatch')
          await p.selectOption('#db-selector','college_records')
          await p.locator('button.btn-champagne').filter({visible:true}).first().click()
          await contains('Hallucination Detected')
        }else await button(label)
          await capture(label.split(' ')[0])
        }
      }
    if (errors.length) throw Error(errors.join(','))
  } finally {
    server.kill()
    await browser?.close()
  }
})().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
