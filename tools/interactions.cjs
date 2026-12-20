const assert = require('node:assert/strict')
module.exports = async function interactions({ p, click, button, contains, shot, errors }) {
  const field = p.locator('#query-input')
  const press = async (text) => {
    await field.fill(text)
    await field.press('Enter')
    await p.locator('.turn:last-child .answer-main').waitFor()
  }
  const close = async () => {
    await p.keyboard.press('Escape')
    await p.waitForTimeout(90)
    if (await p.locator('dialog[open]').count()) await p.keyboard.press('Escape')
  }
  const menu = async (id) => {
    if (p.viewportSize().width <= 900) await button('Open menu')
    await click('#nav-' + id)
  }
  await button('Light')
  await button('Collapse sidebar')
  await p.locator('.royal[data-saving=false]').waitFor()
  await p.reload()
  await p.locator('.compact').waitFor()
  assert.equal(await p.locator('html').getAttribute('class'), 'light')
  await shot('compact')
  await button('Expand sidebar')
  await button('Dark')
  await menu('new')
  await field.fill('first line')
  await field.press('Shift+Enter')
  assert.equal(await field.inputValue(), 'first line\n')
  await button('Clear input')
  assert.equal(await field.inputValue(), '')
  await press('Who has the highest attendance?')
  await contains('Arun')
  await button('Pin this conversation')
  await p.locator('.royal[data-saving=false]').waitFor()
  await p.reload()
  await contains('Arun')
  await menu('lab')
  assert.match(await p.getByLabel('Candidate SQL').inputValue(), /attendance_percentage/)
  await menu('repair')
  await contains('No repair required —')
  await menu('ask')
  await button('Unpin this conversation')
  await menu('search')
  await p.locator('.thread-row button[aria-expanded]').first().click()
  await button('Rename conversation')
  await p.getByLabel('Conversation title').fill('Attendance record')
  await button('Save')
  await p.getByRole('searchbox').fill('Arun')
  await contains('Attendance record')
  await p.getByRole('searchbox').fill('missing-xyz')
  await contains('No matching')
  await close()
  await menu('new')
  await press('Top 3 students by CGPA')
  await field.fill('top 2 instead')
  await contains('Follow-up will send')
  const second = p.waitForRequest((r) => r.url().endsWith('/api/query'))
  await field.press('Enter')
  assert.equal((await second).postDataJSON().question, 'top 2 students by CGPA')
  await p.locator('.turn:nth-child(2) .answer-main').waitFor()
  await p.selectOption('#db-selector', 'ecommerce_store')
  await contains('What would you like')
  assert.equal(await p.locator('.turn').count(), 0)
  await field.fill('top 2 instead')
  assert.equal(await p.locator('.expansion').count(), 0)
  await press('Average price of products.')
  await menu('lab')
  await contains('Average price of products.')
  assert.match(await p.getByLabel('Candidate SQL').inputValue(), /AVG\("price"\)/)
  await menu('repair')
  await contains('No repair required —')
  await menu('dna')
  await contains('ecommerce_store · Average price of products.')
  await menu('search')
  await p.getByRole('searchbox').fill('attendance record')
  await p.locator('.thread-row .name').click()
  assert.equal(await p.inputValue('#db-selector'), 'college_records')
  await contains('Arun')
  await menu('repair')
  assert.match(await p.getByLabel('Candidate SQL').inputValue(), /attendance_percentage/)
  await menu('ask')
  await button('Pin this conversation')
  await p.locator('.thread-row button[aria-expanded]').first().click()
  await shot('pinned')
  await button('Delete conversation')
  await button('Cancel')
  await button('Delete conversation')
  await button('Delete permanently')
  await p.locator('.thread-row').filter({hasText:'Attendance record'}).waitFor({state:'detached'})
  await p.locator('.royal[data-saving=false]').waitFor()
  await p.reload()
  await menu('search')
  await p.getByRole('searchbox').fill('Attendance record')
  await contains('No matching')
  await close()
  await menu('new')
  const save = p.getByLabel('Save chat and results')
  await save.uncheck()
  await press('Who has the highest attendance?')
  await p.locator('.royal[data-saving=false]').waitFor()
  await p.reload()
  await menu('search')
  await p.getByRole('searchbox').fill('Who has the highest attendance?')
  await contains('No matching')
  await close()
  await menu('new')
  console.log(
    'Theme, rail, editing, restoration, scoped follow-up, database switch, pinning, deletion and temporary mode passed',
  )
  const support = await p.evaluate(async () => ({
    permission: (await navigator.permissions.query({ name: 'microphone' })).state,
    recognition: !!(window.SpeechRecognition || window.webkitSpeechRecognition),
    localVoices: window.speechSynthesis?.getVoices().filter((v) => v.localService).length,
    inputs: (await navigator.mediaDevices?.enumerateDevices())?.filter((d) => d.kind === 'audioinput').length,
  }))
  console.log('Headless device capabilities', support)
  // Recognition event contracts are tested separately from genuine microphone access.
  await p.context().grantPermissions([])
  if (support.recognition) {
    await click('#voice-input-btn')
    await button('Start recording')
    await p.locator('dialog [role=alert]').waitFor({ timeout: 4500 })
    console.log('Browser denied recording', await p.locator('dialog [role=alert]').innerText())
    await button('Cancel')
  }
  await p.evaluate(() => {
    window.SpeechRecognition = window.webkitSpeechRecognition = undefined
  })
  await click('#voice-input-btn')
  await contains('Speech recognition unavailable')
  await button('Cancel')
  await p.evaluate(() => {
    window.SpeechRecognition = class {
      start() {
        this.onerror({ error: 'not-allowed' })
      }
      abort() {}
    }
  })
  await click('#voice-input-btn')
  await button('Start recording')
  await contains('Microphone permission denied')
  await button('Cancel')
  await p.evaluate(() => {
    window.SpeechRecognition = class {
      start() {
        const result = [{ transcript: 'Who has the highest attendance' }]
        result.isFinal = true
        this.onresult({ results: [result] })
        this.onend()
      }
      abort() {}
    }
  })
  await click('#voice-input-btn')
  await button('Start recording')
  await contains('Transcript ready')
  const transcript = p.getByLabel('Transcript', { exact: true })
  assert.equal(await transcript.inputValue(), 'Who has the highest attendance')
  assert.equal(await p.locator('.turn').count(), 0)
  await transcript.fill('Who has the highest attendance?')
  await button('Submit transcript')
  await contains('Arun')
  await p.locator('.royal[data-saving=false]').waitFor()
  await p.reload()
  await contains('Arun')
  console.log('Recognition fallback, denial and editable transcript event tests passed')
  if (support.localVoices) {
    await p.getByText('Read aloud', { exact: true }).click()
    await p.getByLabel('Speed').selectOption('0.75')
    await button('Play answer')
    await button('Pause')
    await button('Resume')
    await button('Stop playback')
    console.log('Local speech synthesis controls passed')
  }
  if (process.argv.includes('--voice')) return
  await p.emulateMedia({ reducedMotion: 'reduce' })
  for (const [width, height] of [
    [1920, 1080],
    [1440, 900],
    [1366, 768],
    [1024, 768],
    [768, 1024],
    [390, 844],
  ]) {
    await p.setViewportSize({ width, height })
    await p.waitForTimeout(150)
    if (width <= 900) {
      await button('Open menu')
      if (width === 390) await shot('drawer')
      await close()
      assert.equal(await p.locator('dialog[open]').count(), 0)
    }
    const seen = []
    for (const page of [
      'overview',
      'ask',
      'trust',
      'hallucination',
      'lab',
      'repair',
      'dna',
      'arena',
      'explore',
      'history',
      'settings',
    ]) {
      await menu(page)
      if (page === 'ask') {
        await field.waitFor()
        const bounds = await field.boundingBox()
        assert(bounds.y + bounds.height <= height, 'hidden composer')
        await click('#voice-input-btn')
        await contains('NEURA-X Voice')
        if (width === 390) await shot('mobile-voice')
        await close()
      }
      if (page === 'lab') {
        if (await p.getByRole('button',{name:'Demo Scenarios'}).getAttribute('aria-pressed') !== 'true') await button('Demo Scenarios')
        await button('Audit candidate')
        await contains('COUNTEREXAMPLE')
      }
      if (page === 'repair') {
        await button('Audit and Repair')
        await contains('REPAIRED')
      }
      if (page === 'dna') await contains('Key fingerprint')
      if (page === 'arena') await contains('Full pipeline by category')
      await p.waitForTimeout(90)
      const overflow = await p.evaluate(() =>
        [
          document.documentElement,
          ...document.querySelectorAll(
            'main,.feed,.compose-wrap,.composer,.mast,.modal-content,dialog[open]',
          ),
        ]
          .filter((el) => el.scrollWidth > el.clientWidth + 2)
          .map((el) => el.tagName + '.' + el.className + ' ' + el.clientWidth + '/' + el.scrollWidth),
      )
      if (overflow.length) seen.push([page, overflow])
      if (page === 'overview' || (width === 390 && ['lab', 'ask', 'trust'].includes(page)))
        await shot(page + '-' + width)
      if (page === 'settings') await close()
    }
    console.log(width, height, JSON.stringify(seen))
    if (seen.length) errors.push('Horizontal overflow ' + width + ' ' + JSON.stringify(seen))
  }
  await p.setViewportSize({ width: 1366, height: 768 })
  await p.addInitScript(() =>
    Object.defineProperty(window, 'indexedDB', {
      get() {
        throw new Error('Storage disabled for test')
      },
    }),
  )
  await p.reload()
  await contains('Browser storage unavailable')
  await menu('new')
  await press('Who has the highest attendance?')
  await contains('Arun')
  await p.getByText('Inspect verification trace', { exact: true }).click()
  await p.locator('.trace').waitFor()
  await p.getByText('Trust Pipeline', { exact: true }).click()
  await contains('Database Executed')
  console.log('Disabled browser storage, trace and trust pipeline passed')
}
