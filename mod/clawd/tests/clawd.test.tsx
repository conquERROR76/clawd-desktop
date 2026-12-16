import { expect, mock, test } from 'claude-code/testing'

const BAND = {
  plugin: 'clawd',
  component: 'AbovePrompt',
  props: { hasSurvey: false, isCollapsed: false, isWorking: false },
} as const

function engine(on: Parameters<Parameters<typeof test>[1]>[1]): void {
  on('command.register', () => ({ value: { command: 'clawd' } }))
  on('command.run', () => ({ text: '' }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('fs.read', () => {
    throw new Error('ENOENT')
  })
}

test('Clawd is drawn above the prompt on every surface', async ($, on) => {
  engine(on)
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  const desk = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const svg = await desk.find({ type: 'Svg' })
  expect(svg === undefined).toBe(false)
  await desk.unmount()

  const term = await $.ui.mount({ ...BAND, surface: 'terminal' })
  const face = await term.find({ type: 'Text' })
  expect(face === undefined).toBe(false)
  await term.unmount()
})

test('the tray choice "desktop only" hides the mod', async ($, on) => {
  on('command.register', () => ({ value: { command: 'clawd' } }))
  on('session.start', (_, e) => ({ cwd: e.cwd }))
  on('fs.read', () => ({ value: JSON.stringify({ gorunum: 'masaustu', mod: false, masaustu: true }) }))
  on('ui.render', ($, e) => {
    const { Text } = $.ui.resolve(e)
    return <Text>engine</Text>
  })
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'desktop', isInteractive: true })

  const desk = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await desk.find({ type: 'Svg' })) === undefined).toBe(true)
  await desk.unmount()
})

const HELPER_LINES =
  '{"t":"bilgi","aks":{"el":"injector","govde":"takim-mor"},"ter":2,"rozet":"madalya"}\n' +
  '{"t":"imlec","x":100,"y":100,"pen":[0,0,1000,800],"dpi":96}\n'

function helper(on: Parameters<Parameters<typeof test>[1]>[1]): void {
  on('process.hookEnv', () => ({ value: { CLAUDE_CODE_SESSION_ID: 's1', CLAUDE_PID: '1' } }))
  on('process.spawn', async function* () {
    yield { stream: 'stdout', text: HELPER_LINES }
    return { value: { code: 0, signal: null } }
  })
}

async function source(desk: { find: (q: { type: 'Svg' }) => Promise<unknown> }): Promise<string> {
  const node = (await desk.find({ type: 'Svg' })) as { props?: { source?: string }; source?: string } | undefined
  return node?.props?.source ?? node?.source ?? ''
}

test('the helper turns the eyes toward the mouse and brings project gear', async ($, on) => {
  engine(on)
  helper(on)
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: null, isInteractive: false })
  await clock.advance(10)

  const desk = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const svg = await source(desk)
  // İmleç sol üstte, Clawd altta: gözler yukarı (0 -3) kayar.
  expect(svg.includes('translate(0 -3)')).toBe(true)
  expect(svg.includes('#6b3fa0')).toBe(true) // mor takım
  expect(svg.includes('#8fd3ff')).toBe(true) // ter damlası
  await desk.unmount()

  // Fare durunca etrafa bakınır, sonra ekrandan bakar (gözde parıltı).
  await clock.advance(3600)
  await clock.advance(2700)
  const after = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await source(after)).includes('#ffffff')).toBe(true)
  await after.unmount()
})

test('/clawd oyun dans plays a dance with notes', async ($, on) => {
  engine(on)
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  mock.clock(on)
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  const reply = await $.command.run({ command: 'clawd', args: 'oyun dans' })
  expect(JSON.stringify(reply).includes('dans')).toBe(true)

  const desk = await $.ui.mount({ ...BAND, surface: 'desktop' })
  expect((await source(desk)).includes('&#9834;')).toBe(true)
  await desk.unmount()
})

test('a permission prompt makes Clawd wave with a sign', async ($, on) => {
  engine(on)
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  mock.clock(on)
  on('session.state', (_, e) => ({ status: e.status }))
  await $.session.start({ cwd: '/', surface: 'terminal', isInteractive: true })
  await $.session.state({ status: 'waiting', waitingFor: 'permission prompt' })

  const term = await $.ui.mount({ ...BAND, surface: 'terminal' })
  expect((await term.find({ type: 'Text', text: /!\?/ })) === undefined).toBe(false)
  await term.unmount()
})

test('the eyes use the spot the helper found and loops keep their phase', async ($, on) => {
  engine(on)
  on('process.hookEnv', () => ({ value: { CLAUDE_CODE_SESSION_ID: 's1', CLAUDE_PID: '1' } }))
  on('process.spawn', async function* () {
    // Clawd ekranda solda bulundu; imleç tam üstünde: tahmine göre sol üste, bulunan yere göre düz yukarı bakmalı.
    yield { stream: 'stdout', text: '{"t":"yer","x":100,"y":700,"pen":[0,0,1000,800]}\n{"t":"imlec","x":100,"y":400,"pen":[0,0,1000,800],"dpi":96}\n' }
    return { value: { code: 0, signal: null } }
  })
  mock.env(on, { USERPROFILE: 'C:/Users/test' })
  mock.store(on)
  const clock = mock.clock(on)
  await $.session.start({ cwd: '/', surface: null, isInteractive: false })
  await clock.advance(10)

  const desk = await $.ui.mount({ ...BAND, surface: 'desktop' })
  const svg = await source(desk)
  expect(svg.includes('translate(0 -3)')).toBe(true)
  expect(svg.includes('translate(-4 -3)')).toBe(false)
  // Tekrarlayan her animasyon saate bağlı (negatif begin) ya da bir olaya bağlı.
  const loops = svg.match(/<animate(Transform)?\b[^>]*repeatCount="indefinite"[^>]*>/g) ?? []
  expect(loops.length > 0).toBe(true)
  expect(loops.every(tag => /begin="(-[\d.]+|0)s"/.test(tag))).toBe(true)
  await desk.unmount()
})
