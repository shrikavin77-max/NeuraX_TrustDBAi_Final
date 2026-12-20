// Speech recognition is optional. Recording starts only after pressing Start.
function VoicePanel({ initial, close, submit, edit }) {
  const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition
  const [phase, status] = useState('ready'),
    [notice, explain] = useState('')
  const [text, write] = useState(initial),
    [lang, language] = useState('en-IN')
  const [local, available] = useState([])
  const session = useRef(null),
    wave = useRef(null)
  const busy = ['starting', 'listening', 'stopping'].includes(phase)
  useEffect(() => {
    let live = true
    if (Recognition?.available)
      for (const locale of ['ta-IN', 'en-IN', 'en-US']) {
        Promise.resolve()
          .then(() => Recognition.available({ langs: [locale], processLocally: true }))
          .then((s) => {
            if (live && s === 'available') available((old) => [...old, locale])
          })
          .catch(() => {})
      }
    return () => {
      live = false
      release(true)
    }
  }, [])
  function release(abort) {
    const current = session.current
    if (!current) return
    session.current = null
    clearTimeout(current.timeout)
    if (abort)
      try {
        current.rec.abort()
      } catch {}
    cancelAnimationFrame(current.frame)
    current.stream?.getTracks().forEach((t) => t.stop())
    current.audio?.close().catch(() => {})
  }
  async function meter(current) {
    if (!navigator.mediaDevices?.getUserMedia || !window.AudioContext) return
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      if (session.current !== current || current.stopping) {
        stream.getTracks().forEach((t) => t.stop())
        return
      }
      current.stream = stream
      const audio = (current.audio = new AudioContext())
      const analyser = audio.createAnalyser()
      analyser.fftSize = 512
      audio.createMediaStreamSource(stream).connect(analyser)
      const values = new Uint8Array(analyser.fftSize)
      function paint() {
        if (session.current !== current || !wave.current) return
        analyser.getByteTimeDomainData(values)
        const canvas = wave.current,
          ctx = canvas.getContext('2d')
        ctx.clearRect(0, 0, canvas.width, canvas.height)
        ctx.fillStyle = getComputedStyle(canvas).color
        for (let i = 0; i < 64; i++) {
          const sample = values.subarray(i * 8, i * 8 + 8)
          const amplitude = Math.min(30, Math.max(...sample.map((v) => Math.abs(v - 128))) * 1.6)
          ctx.fillRect(5 * i, 31 - amplitude, 3, 1 + amplitude * 2)
        }
        current.frame = requestAnimationFrame(paint)
      }
      paint()
    } catch {
      /* No simulated meter when Web Audio is unavailable. */
    }
  }
  function start() {
    if (!Recognition || session.current) return
    window.speechSynthesis?.cancel()
    explain('')
    try {
      const rec = new Recognition()
      const current = (session.current = { rec })
      rec.lang = lang
      rec.interimResults = true
      rec.continuous = false
      if (local.includes(lang)) rec.processLocally = true
      rec.onstart = () => {
        if (session.current !== current || current.stopping) return
        status('listening')
        meter(current)
      }
      rec.onresult = (e) => {
        if (session.current !== current) return
        const parts = Array.from(e.results)
        write(
          parts
            .map((r) => r[0].transcript)
            .join(' ')
            .trim(),
        )
        current.final = parts.every((r) => r.isFinal)
      }
      rec.onerror = (e) => {
        if (session.current !== current) return
        release(false)
        status('ready')
        explain(
          {
            'not-allowed': 'Microphone permission denied. Allow access in your browser or type below.',
            'service-not-allowed': 'Speech service disabled. You can still type below.',
            'no-speech': 'No speech detected. Try again or type below.',
            'audio-capture': 'No microphone available. Check your input device.',
            'language-not-supported': 'This speech service does not support that language.',
            network: 'Speech service unavailable. Try a network connection or type below.',
          }[e.error] || 'Recognition stopped. Review or edit the text below.',
        )
      }
      rec.onend = () => {
        if (session.current !== current) return
        release(false)
        status(current.final ? 'final' : 'ready')
      }
      status('starting')
      rec.start()
      current.timeout = setTimeout(() => {
        if (session.current === current) {
          release(true)
          status('ready')
          explain('Session ended. Review the transcript.')
        }
      }, 45000)
    } catch {
      release(true)
      status('ready')
      explain('Cannot start recognition. Check microphone permissions or type below.')
    }
  }
  function stop() {
    const current = session.current
    if (!current) return
    current.stopping = true
    status('stopping')
    current.stream?.getTracks().forEach((t) => t.stop())
    clearTimeout(current.timeout)
    current.timeout = setTimeout(() => {
      if (session.current === current) {
        release(true)
        status('ready')
      }
    }, 2000)
    try {
      current.rec.stop()
    } catch {
      release(true)
      status('ready')
    }
  }
  return h(
    Modal,
    { title: 'NEURA-X Voice', close },
    h(
      'div',
      { className: 'voice ' + phase },
      h('div', { className: 'orb' }, glyph('mic', 32)),
      phase === 'listening' &&
        h('canvas', { width: 320, height: 64, ref: wave, 'aria-label': 'Microphone waveform' }),
      h(
        'strong',
        { role: 'status' },
        !Recognition
          ? 'Speech recognition unavailable'
          : {
              starting: 'Requesting microphone…',
              listening: 'Listening…',
              ready: 'Ready when you are',
              final: 'Transcript ready',
              stopping: 'Finishing…',
            }[phase],
      ),
    ),
    h(
      'p',
      null,
      !Recognition
        ? 'Your browser does not offer voice input. Type your question below.'
        : local.includes(lang)
          ? 'Local recognition pack reported by this browser. Review the text before sending.'
          : 'Browser recognition may send audio to an external service and may need internet. Language availability varies. Audio is not saved by NEURA-X.',
    ),
    h(
      'div',
      { className: 'actions' },
      h(
        'select',
        {
          'aria-label': 'Speech language',
          disabled: busy || !Recognition,
          onChange: (e) => language(e.target.value),
          value: lang,
        },
        h('option', { value: 'en-IN' }, 'English · India'),
        h('option', { value: 'en-US' }, 'English · US'),
        local.includes('ta-IN') && h('option', { value: 'ta-IN' }, 'Tamil · India'),
      ),
      h(
        'button',
        { disabled: !Recognition || phase === 'stopping', onClick: busy ? stop : start },
        glyph(busy ? 'square' : 'mic'),
        busy ? 'Stop recording' : 'Start recording',
      ),
    ),
    notice && h('p', { role: 'alert' }, notice),
    lang === 'ta-IN' &&
      h('p', null, 'No translation is applied. Use English for offline query interpretation.'),
    h('textarea', {
      'aria-label': 'Transcript',
      className: 'transcript',
      disabled: busy,
      value: text,
      onChange: (e) => write(e.target.value),
      placeholder: 'Review or type your question…',
    }),
    h(
      'div',
      { className: 'actions' },
      h('button', { onClick: close }, 'Cancel'),
      h('button', { disabled: busy, onClick: () => edit(text) }, 'Use as draft'),
      h(
        'button',
        { className: 'gold-btn', disabled: busy || !text.trim(), onClick: () => submit(text) },
        'Submit transcript',
        glyph('arrow-up'),
      ),
    ),
  )
}
function useSpeaker() {
  const synth = window.speechSynthesis
  const [voices, set] = useState([]),
    [name, choose] = useState(''),
    [speed, rate] = useState(1)
  const [playing, play] = useState(null),
    [paused, pause] = useState(false),
    [error, report] = useState('')
  const current = useRef(null)
  function stop() {
    if (current.current) {
      current.current = null
      synth.cancel()
    }
    play(null)
    pause(false)
  }
  useEffect(() => {
    if (!synth) return
    const load = () => set(synth.getVoices().filter((v) => v.localService))
    load()
    synth.addEventListener('voiceschanged', load)
    return () => {
      synth.removeEventListener('voiceschanged', load)
      stop()
    }
  }, [])
  function read(result) {
    stop()
    report('')
    const v = result.verification
    const warning =
      v?.status === 'VERIFIED' ? '' : v?.reason || 'Use caution. This answer has not been verified.'
    const speech = new SpeechSynthesisUtterance(
      [v?.status || 'Verification unavailable', warning, result.natural_answer]
        .join('. ')
        .replaceAll('**', ''),
    )
    speech.voice =
      voices.find((v) => v.voiceURI === name) || voices.find((v) => v.lang.startsWith('en')) || voices[0]
    speech.rate = speed
    current.current = speech
    speech.onend = () => {
      if (current.current === speech) stop()
    }
    speech.onerror = () => {
      if (current.current === speech) {
        stop()
        report('Playback unavailable on this device.')
      }
    }
    try {
      play(result)
      synth.speak(speech)
    } catch {
      stop()
      report('Playback could not start.')
    }
  }
  function controls(r) {
    if (!voices.length || !window.SpeechSynthesisUtterance)
      return h('small', null, 'Local speech unavailable')
    return playing === r
      ? h(
          'span',
          { className: 'row' },
          tool(paused ? 'play' : 'pause', paused ? 'Resume' : 'Pause', () => {
            if (paused) synth.resume()
            else synth.pause()
            pause(!paused)
          }),
          tool('square', 'Stop playback', stop),
        )
      : h(
          'details',
          { className: 'reader' },
          h('summary', null, glyph('volume-2'), 'Read aloud'),
          h(
            'div',
            { className: 'actions' },
            h(
              'select',
              { 'aria-label': 'Local voice', value: name, onChange: (e) => choose(e.target.value) },
              h('option', { value: '' }, 'Local voice'),
              voices.map((v) => h('option', { key: v.voiceURI, value: v.voiceURI }, v.name)),
            ),
            h(
              'select',
              { 'aria-label': 'Speed', value: speed, onChange: (e) => rate(+e.target.value) },
              [0.75, 1, 1.25, 1.5, 2].map((v) => h('option', { key: v, value: v }, v + '×')),
            ),
            h('button', { onClick: () => read(r) }, 'Play answer'),
            error && h('span', { role: 'alert' }, error),
          ),
        )
  }
  return { controls, stop }
}
