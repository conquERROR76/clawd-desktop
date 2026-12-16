// Clawd modu: mesaj kutusunun üstünde yaşayan piksel Clawd.
// Davranış mantığı (yazarken izleme, gıdıklanma, seviye, aksesuar, komut) Kaan'ın
// arkadaşının "maskot" modundan uyarlandı; çizim Clawd masaüstü uygulamasının
// piksel yengeci. Clawd uygulamasının tepsi menüsünde "yalnızca masaüstü"
// seçilirse ~/.claude/clawd_gorunum.json içinde "mod": false yazar ve mod gizlenir.
//
// Boşken gözleri fareyi izler: mod fareyi göremediği için ../yardimci.py
// (stdlib Python) imleci, Claude penceresini ve masaüstü Clawd'ının proje
// aksesuarlarını, kullanım terini, dünün rozetini satır satır JSON olarak yazar.
import { atom, read, update } from 'claude-code'
import type { EngineInterface, Register, Timer } from 'claude-code'

import type { Face, Game, Info, Job, Pet, Prefs, View } from '../types'

// ───────────────────────── ayarlar ─────────────────────────

const REST_MS = 3000 // yazmayı bırakınca boşa dönme
const SLEEP_MS = 120_000 // hiçbir şey olmayınca uyuma
const BORED_AFTER_MS = 40_000
const BORED_AFTER_CHARS = 450
const LONG_WORK_MS = 60_000
const PARTY_AFTER_MS = 120_000 // bu kadar süren iş bitince konfeti
const BREAK_EVERY_MS = 50 * 60_000
const BUBBLE_MS = 3600
const VIEW_POLL_MS = 2000 // tepsi menüsündeki seçimi okuma aralığı
const STILL_MS = 3500 // fare bu kadar durunca etrafa bakınır
const AROUND_MS = 2600 // bakınma süresi, sonra ekrandan sana bakar
const NEAR_PX = 45 // fare bu kadar yakındaysa (CSS px) doğrudan sana bakar
const GAZE_MS = 120 // bakış en fazla bu sıklıkta değişir
const GAME_MS = 30_000
const STROLL_EVERY_MS = 20_000
const WALK_PX_S = 30 // yürüme hızı, SVG pikseli / saniye
const MAX_X = 90 // şeritte yürüyebileceği en uzak yer
const OOPS_MS = 1800
const SWEEP_CHARS = 70 // yazarken gözler bu kadar harfte soldan sağa varır
const LEVELS = [0, 10, 30, 75, 150] // seviye başına gereken mesaj
const GEAR_LEVEL: Record<string, number> = { yok: 1, fular: 2, gözlük: 3, şapka: 4, taç: 5 }
const GAMES: readonly Game[] = ['dans', 'müzik', 'kitap', 'resim', 'uyu', 'kutla']
const COLORS: Record<string, string> = {
  turuncu: '#D97757',
  mavi: '#5B8DEF',
  yeşil: '#5BAA6A',
  mor: '#9B6BD6',
  pembe: '#E77BA6',
  sarı: '#DDA63A',
}
// Clawd'ın gözlerinin, Claude penceresinin alt ortasına göre tahmini yeri (CSS px).
// Kenar çubuğu açık, mesaj kutusu ortada varsayımı; /clawd göz ayar ile ölçülür.
const GUESS_DX = -190
const GUESS_DY = 150

const LINES = {
  hello: ['merhaba!', 'selam!', 'hoş geldin!', 'hazırım!', 'bugün ne yapıyoruz?'],
  typing: ['izliyorum…', 'yaz yaz, okuyorum', 'hımm, devam et', 'dinliyorum…', 'evet evet…'],
  curious: ['soru mu geliyor?', 'merak ettim!', 'hmm, neymiş?'],
  loud: ['bağırma yaa!', 'kulaklarım!', 'sakin, sakin…'],
  bored: ['esn… daha bitmedi mi?', 'roman mı yazıyorsun?', 'ben bi oturayım…', 'uzun oldu bu…'],
  paste: ['vay, bu ne kadar çok!', 'hoop, yapıştırdın!', 'bunu kim okuyacak?'],
  erase: ['aa, sildin!', 'vazgeçtin mi?', 'gitti hepsi!'],
  fast: ['ne hızlı yazıyorsun!', 'yavaş, yetişemiyorum!', 'parmakların alev aldı!'],
  wake: ['hı? uyumuyordum!', 'buradayım, buradayım!', 'ne oldu, ne kaçırdım?'],
  poke: ['uyandırdın beni!', 'fareyle mi dürttün?', 'hı? neredeyim?'],
  think: ['hmm, düşünüyorum…', 'bir bakalım…', 'hallediyoruz…', 'dur, buldum galiba…'],
  read: ['okuyorum…', 'şuna bir bakayım', 'satır satır…'],
  write: ['yazıyorum…', 'tık tık tık…', 'kodluyorum!'],
  run: ['baretimi taktım!', 'çalıştırıyorum…', 'dikkat, komut!'],
  web: ['internete bakıyorum', 'sayfayı açıyorum…', 'ağda geziniyorum…'],
  search: ['arıyorum…', 'neredeydi bu?', 'iz sürüyorum…'],
  memory: ['hatırlamaya çalışıyorum…', 'eski yazışmalara bakıyorum', 'bunu konuşmuştuk…'],
  plan: ['plan yapıyorum…', 'adım adım…', 'listeyi yazıyorum'],
  agent: ['yardımcı çağırdım!', 'ekip kuruyorum…', 'minik Clawd iş başında!'],
  install: ['kuruyorum…', 'kutu açılıyor…', 'paket geliyor!'],
  art: ['çiziyorum!', 'biraz renk lazım…', 'fırça bende!', 'tasarım zamanı!'],
  film: ['kamera… motor!', 'kurguluyorum…', 'sahne bir, çekim bir!'],
  long: ['uzun sürdü bu…', 'az kaldı, az kaldı…', 'hâlâ uğraşıyorum…'],
  done: ['bitti!', 'oldu bu iş!', 'tamamdır!', 'işte bu!', 'buyur!'],
  party: ['uzun işti, bitti!', 'yaşasın!', 'helal bize!'],
  fail: ['off, olmadı…', 'bir şey ters gitti…', 'üzgünüm…'],
  oops: ['ups!', 'hata çıktı…', 'tamir ediyorum…'],
  waiting: ['sana soracağım!', 'onay lazım!', 'bakar mısın?'],
  squish: ['sıkıştırıyorum…', 'biraz yer açayım', 'toparlanıyorum…'],
  stop: ['hop, durdum!', 'tamam tamam, bıraktım', 'aa, kestin!'],
  rest: ['bir su iç!', 'biraz ara verelim mi?', 'esne, gerin, gel', 'gözlerini dinlendir!'],
  tickle: ['hihihi! dur dur!', 'gıdıklanıyorum!', 'ahahah yapma!'],
  annoyed: ['yeter ama!', 'tamam, anladık!', 'bak kızarım!'],
  sulk: ['küstüm.', 'konuşmuyorum.', 'hıh.'],
  dans: ['dans zamanı!', 'ritmi tuttum!'],
  müzik: ['şarkı dinliyorum…', 'bu parça çok iyi!'],
  kitap: ['kitap okuyorum…', 'bir bölüm daha…'],
  resim: ['resim yapıyorum!', 'biraz mavi…'],
  uyu: ['biraz kestireyim…'],
  kutla: ['kutlama!', 'yaşasın!'],
} as const

type LineKey = keyof typeof LINES

// ───────────────────────── durum ─────────────────────────

const START: Pet = {
  face: 'idle',
  col: 0,
  job: 'none',
  say: '',
  sayId: 0,
  isWorking: false,
  isLong: false,
  look: 'none',
  gx: 0,
  gy: 0,
  x: 0,
  walkMs: 0,
  game: '',
}
const DEFAULTS: Prefs = {
  name: '',
  color: 'turuncu',
  gear: 'yok',
  isHidden: false,
  isMuted: false,
  birthday: '',
  messages: 0,
  days: 0,
  lastDay: '',
  isGazeOff: false,
  hasCal: false,
  calDx: 0,
  calDy: 0,
}
const NO_INFO: Info = { aks: {}, ter: 0, rozet: '' }

const pet = atom({ plugin: 'clawd', key: 'pet' } as const, START)
const prefsAtom = atom({ plugin: 'clawd', key: 'prefs' } as const, DEFAULTS)
const viewAtom = atom({ plugin: 'clawd', key: 'view' } as const, { isOn: true } as View)
const infoAtom = atom({ plugin: 'clawd', key: 'info' } as const, NO_INFO)

type Cursor = { x: number; y: number; pen: number[] | null; dpi: number }

let cur: Pet = START
let prefs: Prefs = DEFAULTS
let info: Info = NO_INFO
let viewOn = true
let viewPath = ''
let rest: Timer | undefined
let sleep: Timer | undefined
let longWork: Timer | undefined
let still: Timer | undefined
let around: Timer | undefined
let gameEnd: Timer | undefined
let walkEnd: Timer | undefined
let oopsEnd: Timer | undefined
let typingSince = 0
let lastEditAt = 0
let lastActiveAt = 0
let lastFastAt = 0
let lastMoveAt = 0
let turnStartAt = 0
let mouse: Cursor | undefined
let edits: number[] = []
let tickles = 0
const lastLine: Partial<Record<LineKey, string>> = {}

function line(key: LineKey): string {
  const all: readonly string[] = LINES[key]
  const fresh = all.filter(one => one !== lastLine[key])
  const picked = fresh[Math.floor(Math.random() * fresh.length)] ?? all[0] ?? ''
  lastLine[key] = picked
  return picked
}

function levelOf(messages: number): number {
  let level = 1
  LEVELS.forEach((need, index) => {
    if (messages >= need) {
      level = index + 1
    }
  })
  return level
}

function today(): string {
  const d = new Date()
  return `${d.getFullYear()}-${d.getMonth() + 1}-${d.getDate()}`
}

const PET_KEYS = Object.keys(START) as (keyof Pet)[]

async function show($: EngineInterface, patch: Partial<Pet>, say?: string): Promise<void> {
  const to: Pet = { ...cur, ...patch }
  if (say !== undefined) {
    to.say = say
    to.sayId = cur.sayId + 1
  }
  if (PET_KEYS.every(key => key === 'say' || to[key] === cur[key])) {
    return
  }
  cur = to
  await update($, pet, () => to)
}

async function savePrefs($: EngineInterface, patch: Partial<Prefs>): Promise<void> {
  const to: Prefs = { ...prefs, ...patch }
  prefs = to
  await update($, prefsAtom, () => to)
  await $.store.set('prefs', to)
}

/** Tepsi menüsündeki seçim: dosya yoksa ya da okunamazsa mod açık kalır. */
async function readView($: EngineInterface): Promise<void> {
  let isOn = true
  if (viewPath !== '') {
    try {
      const data: unknown = JSON.parse(await $.fs.read(viewPath))
      if (typeof data === 'object' && data !== null && (data as { mod?: unknown }).mod === false) {
        isOn = false
      }
    } catch {
      isOn = true
    }
  }
  if (isOn !== viewOn) {
    viewOn = isOn
    await update($, viewAtom, () => ({ isOn }))
  }
}

function isFree(): boolean {
  return !cur.isWorking && cur.face === 'idle' && cur.game === '' && cur.walkMs === 0
}

function sleepLater($: EngineInterface): void {
  sleep?.cancel()
  sleep = $.clock.after(SLEEP_MS, () => {
    if (!cur.isWorking && cur.face === 'idle' && cur.walkMs === 0) {
      void show($, { face: 'asleep', game: '' })
    }
  })
}

function restLater($: EngineInterface, ms: number): void {
  rest?.cancel()
  rest = $.clock.after(ms, () => {
    tickles = 0
    void show($, { face: 'idle', col: 0 })
    sleepLater($)
  })
}

function tickle($: EngineInterface): void {
  tickles += 1
  if (tickles <= 2) {
    void show($, { face: 'tickled' }, line('tickle'))
  } else if (tickles <= 4) {
    void show($, { face: 'loud' }, line('annoyed'))
  } else {
    void show($, { face: 'sad' }, line('sulk'))
  }
  restLater($, tickles > 4 ? 6000 : 1800)
}

function jobOf(tool: string, input: unknown): Job {
  const name = tool.toLowerCase()
  let args = ''
  try {
    args = (JSON.stringify(input) ?? '').slice(0, 800).toLowerCase()
  } catch {
    args = ''
  }
  const reads = /^(read|grep|glob)$/.test(name)
  if (/search_session_transcripts|list_events|get_session|export_transcript/.test(name)) return 'memory'
  if (reads && /\.claude[\\/]+projects|memory/.test(args)) return 'memory'
  if (/^(todowrite|exitplanmode|enterplanmode)$/.test(name) || /update_plan/.test(name)) return 'plan'
  if (/^(agent|task|workflow)$/.test(name) || /start_session|sendmessage/.test(name)) return 'agent'
  if ((name === 'bash' || name === 'powershell') && /pip3? install|npm (i|install)\b|npx |git clone|yt-dlp|winget |choco |cargo install|uv (pip|add)/.test(args)) {
    return 'install'
  }
  if (/video|audio|movie|clip|remotion|premiere|filmcraft|resolve|capcut|ffmpeg/.test(name)) return 'film'
  if (/image|photoshop|illustrator|design|svg|artifact|visualize|widget|font|brand|photocraft|vectorcraft/.test(name)) return 'art'
  if (/^(grep|glob|toolsearch)$/.test(name)) return 'search'
  if (name === 'read' || /read|search_files|get_/.test(name)) return 'read'
  if (/^(edit|write|notebookedit)$/.test(name)) return 'write'
  if (name === 'bash' || name === 'powershell') return 'run'
  if (/web|browser|chrome|navigate|fetch/.test(name)) return 'web'
  return cur.job
}

// ───────────────────────── fare ─────────────────────────

/** Yardımcının ekranda bulduğu göz ortası; pencere aynı kaldıkça geçerli. */
let seen: { x: number; y: number; pen: string; walkX: number } | undefined
let gazeAt = 0
let gazeLater: Timer | undefined

/** Clawd'ın gözlerinin ekrandaki yeri (fiziksel piksel): bulunan yer, yoksa ölçüm ya da tahmin. */
function eyesOnScreen(m: Cursor): { x: number; y: number; s: number } | undefined {
  if (m.pen === null || m.pen.length !== 4) return undefined
  const [left = 0, , right = 0, bottom = 0] = m.pen
  const s = m.dpi / 96
  if (seen !== undefined && seen.pen === m.pen.join(',')) {
    return { x: seen.x + (cur.x - seen.walkX) * s, y: seen.y, s }
  }
  const dx = prefs.hasCal ? prefs.calDx : GUESS_DX
  const dy = prefs.hasCal ? prefs.calDy : GUESS_DY
  return { x: (left + right) / 2 + (dx + cur.x) * s, y: bottom - dy * s, s }
}

/** Bir eksende bakış: sınırda gidip gelmesin diye, yön değiştirmek için daha çok eğim ister. */
function axis(u: number, was: number, on: number, off: number, onNeg: number, offNeg: number): number {
  if (was === 1 && u > off) return 1
  if (was === -1 && u < -offNeg) return -1
  return u > on ? 1 : u < -onNeg ? -1 : 0
}

function gazeOf(m: Cursor): { gx: number; gy: number; isNear: boolean } {
  const eyes = eyesOnScreen(m)
  if (eyes === undefined) return { gx: 0, gy: 0, isNear: false }
  const vx = m.x - eyes.x
  const vy = m.y - eyes.y
  const dist = Math.hypot(vx, vy)
  const nearPx = NEAR_PX * eyes.s * (cur.look === 'me' ? 1.3 : 1)
  if (dist < nearPx) return { gx: 0, gy: 0, isNear: true }
  const was = cur.look === 'mouse'
  const gx = axis(vx / dist, was ? cur.gx : 0, 0.42, 0.3, 0.42, 0.3)
  const gy = axis(vy / dist, was ? cur.gy : 0, 0.6, 0.45, 0.5, 0.35)
  return { gx, gy, isNear: false }
}

function lookLater($: EngineInterface): void {
  still?.cancel()
  around?.cancel()
  still = $.clock.after(STILL_MS, () => {
    if (!isFree()) return
    void show($, { look: 'around' })
    around = $.clock.after(AROUND_MS, () => {
      if (isFree() && cur.look === 'around') {
        void show($, { look: 'me', gx: 0, gy: 0 })
      }
    })
  })
}

async function onCursor($: EngineInterface, m: Cursor): Promise<void> {
  mouse = m
  if (prefs.isGazeOff) {
    if (cur.look !== 'none') await show($, { look: 'none', gx: 0, gy: 0 })
    return
  }
  lastMoveAt = Date.now()
  const gaze = gazeOf(m)
  if (cur.face === 'asleep' && !cur.isWorking) {
    if (gaze.isNear) {
      await show($, { face: 'surprised', game: '' }, line('poke'))
      restLater($, 1600)
    }
    return
  }
  if (!isFree()) return
  sleepLater($)
  lookLater($)
  const to: Partial<Pet> = gaze.isNear ? { look: 'me', gx: 0, gy: 0 } : { look: 'mouse', gx: gaze.gx, gy: gaze.gy }
  if (to.look === cur.look && to.gx === cur.gx && to.gy === cur.gy) return
  // Her bakış değişimi resmi yeniden kurar: çok sık olmasın, son hâli biraz sonra uygula.
  const wait = gazeAt + GAZE_MS - Date.now()
  if (wait > 0) {
    gazeLater?.cancel()
    gazeLater = $.clock.after(wait, () => {
      if (mouse !== undefined) void onCursor($, mouse)
    })
    return
  }
  gazeAt = Date.now()
  await show($, to)
}

async function onSeen($: EngineInterface, d: Record<string, unknown>): Promise<void> {
  if (typeof d.x !== 'number' || typeof d.y !== 'number' || !Array.isArray(d.pen)) return
  seen = { x: d.x, y: d.y, pen: d.pen.join(','), walkX: cur.x }
  if (mouse !== undefined && cur.look === 'mouse') await onCursor($, mouse)
}

async function onLine($: EngineInterface, text: string): Promise<void> {
  let data: unknown
  try {
    data = JSON.parse(text)
  } catch {
    return
  }
  if (typeof data !== 'object' || data === null) return
  const d = data as Record<string, unknown>
  if (d.t === 'imlec' && typeof d.x === 'number' && typeof d.y === 'number') {
    const pen = Array.isArray(d.pen) && d.pen.every(v => typeof v === 'number') ? (d.pen as number[]) : null
    await onCursor($, { x: d.x, y: d.y, pen, dpi: typeof d.dpi === 'number' && d.dpi > 0 ? d.dpi : 96 })
  } else if (d.t === 'yer') {
    await onSeen($, d)
  } else if (d.t === 'bilgi') {
    const aks: Record<string, string> = {}
    if (typeof d.aks === 'object' && d.aks !== null) {
      for (const [k, v] of Object.entries(d.aks as Record<string, unknown>)) {
        if (typeof v === 'string') aks[k] = v
      }
    }
    const to: Info = {
      aks,
      ter: typeof d.ter === 'number' ? d.ter : 0,
      rozet: typeof d.rozet === 'string' ? d.rozet : '',
    }
    info = to
    await update($, infoAtom, () => to)
  }
}

/** Yardımcıyı başlatır; mod kapanınca ya da yeniden yüklenince motor onu sonlandırır. */
let helperStarted = false

function startHelper($: EngineInterface): void {
  void (async () => {
    let env: Record<string, string>
    try {
      env = await $.process.hookEnv()
    } catch {
      return
    }
    const sid = env.CLAUDE_CODE_SESSION_ID ?? ''
    const parent = env.CLAUDE_PID ?? ''
    // pythonw: Windows'ta konsol penceresi açmaz; yoksa python.
    for (const exe of ['pythonw', 'python']) {
      let heard = false
      try {
        const child = $.process.spawn({ argv: [exe, '-I', `${$.plugin.root}/yardimci.py`, sid, parent] })
        let buf = ''
        for await (const piece of child) {
          if (piece.stream !== 'stdout') continue
          heard = true
          buf += piece.text
          let at = buf.indexOf('\n')
          while (at >= 0) {
            const one = buf.slice(0, at).trim()
            buf = buf.slice(at + 1)
            if (one !== '') await onLine($, one)
            at = buf.indexOf('\n')
          }
        }
      } catch {
        // Bu Python başlatılamadı: sıradakini dene; hiçbiri yoksa Clawd fare olmadan yaşar.
      }
      if (heard) return
    }
  })()
}

function strollMaybe($: EngineInterface): void {
  const now = Date.now()
  if (!isFree() || now - lastMoveAt < STROLL_EVERY_MS || now - lastEditAt < STROLL_EVERY_MS || Math.random() > 0.35) {
    return
  }
  let to = Math.round(Math.random() * MAX_X)
  if (Math.abs(to - cur.x) < 30) to = cur.x > MAX_X / 2 ? 0 : MAX_X
  const ms = Math.round((Math.abs(to - cur.x) / WALK_PX_S) * 1000)
  still?.cancel()
  around?.cancel()
  void show($, { x: to, walkMs: ms, look: cur.look === 'none' ? 'none' : 'mouse', gx: to > cur.x ? 1 : -1, gy: 0 })
  walkEnd?.cancel()
  walkEnd = $.clock.after(ms + 50, () => {
    void show($, { walkMs: 0, look: cur.look === 'none' ? 'none' : 'me', gx: 0, gy: 0 })
    sleepLater($)
  })
}

// ───────────────────────── çizim ─────────────────────────
// Clawd, masaüstü uygulamasındaki gibi bir piksel ızgarası: 1 piksel = P birim.
// Gövde 12×6 piksel (BX0, BY0'dan), 4 bacak, 2 kol, gözler 1×2 piksel.

type Pose = { px: number; py: number; by: number; rot: number; ay: number }
type Gear = {
  head: string
  hand: string
  glasses: '' | 'gozluk' | '3d'
  neck: '' | 'fular' | 'papyon' | 'kamera'
  suit: boolean
  phones: boolean
  badge: string
  sweat: number
}
type Drawn = { pose: Pose; face: Face; gear: Gear; sayId: number; saidAt: number; x: number }

const P = 4
const BX0 = 6
const BY0 = 7
const E1 = BX0 + 3 // sol göz
const E2 = BX0 + 8 // sağ göz
const R = BX0 + 14 // gövdenin sağındaki boşluk
const DARK = '#1d1d1f'
const W = 480
const H = 64
const BX = 118 // baloncuğun kuyruğunun x'i
let drawn: Drawn | undefined

function n(value: number): string {
  return String(Math.round(value * 100) / 100)
}

function px(x: number, y: number, w: number, h: number, c: string, inner = ''): string {
  return `<rect x="${n(x * P)}" y="${n(y * P)}" width="${n(w * P)}" height="${n(h * P)}" fill="${c}"${inner === '' ? '/>' : `>${inner}</rect>`}`
}

/** Satır desenini piksel piksel çizer: `cmap` her harfin rengi. */
function pat(x: number, y: number, rows: readonly string[], cmap: Record<string, string>): string {
  let out = ''
  rows.forEach((row, j) => {
    for (let i = 0; i < row.length; i++) {
      const c = cmap[row.charAt(i)]
      if (c !== undefined) out += px(x + i, y + j, 1, 1, c)
    }
  })
  return out
}

function ease(count: number): string {
  return `calcMode="spline" keySplines="${Array(count).fill('0.4 0 0.2 1').join(';')}"`
}

function esc(text: string): string {
  // ASCII dışı harfler sayısal varlık olur: çerçevenin kodlaması ne olursa olsun doğru çıkar.
  return text
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/[^\x20-\x7e]/gu, ch => `&#${ch.codePointAt(0) ?? 63};`)
}

/** Bir kez oynayan, yumuşak ivmeli geçiş; a ile b aynıysa hiçbir şey. */
function glide(type: string, a: string, b: string, dur: number): string {
  return a === b
    ? ''
    : `<animateTransform attributeName="transform" type="${type}" values="${a};${b}" keyTimes="0;1" ${ease(1)} dur="${dur}s"/>`
}

/** Sürekli tekrarlayan yanıp sönme. */
function blinkAnim(dur: number, begin = 0): string {
  return `<animate attributeName="opacity" values="0.2;1;0.2" keyTimes="0;0.5;1" ${ease(2)} dur="${dur}s" begin="${n(begin)}s" repeatCount="indefinite"/>`
}

/** Yukarı süzülüp sönen nota, z, kalp gibi küçük şeyler. */
function floatUp(y0: number, y1: number, dur: number, begin: number): string {
  return `<animate attributeName="opacity" values="0;1;0" keyTimes="0;0.3;1" dur="${dur}s" begin="${n(begin)}s" repeatCount="indefinite"/><animate attributeName="y" values="${n(y0)};${n(y1)}" dur="${dur}s" begin="${n(begin)}s" repeatCount="indefinite"/>`
}

const FADE_IN = `<animate attributeName="opacity" values="0;1" keyTimes="0;1" ${ease(1)} dur="0.28s"/>`
const FADE_OUT = `<animate attributeName="opacity" values="1;0" keyTimes="0;1" ${ease(1)} dur="0.28s"/>`

function poseOf(p: Pet, face: Face): Pose {
  // Satır boyunca soldan sağa kayar; yalnızca yeni satırda (col 0) başa döner.
  const step = Math.min(p.col, SWEEP_CHARS) / SWEEP_CHARS
  const sweep = -4 + 8 * step
  switch (face) {
    case 'typing':
      return { px: sweep, py: 3, by: 0, rot: 0, ay: 0 }
    case 'curious':
      return { px: sweep, py: -1, by: 0, rot: 0, ay: -3 }
    case 'loud':
      return { px: 0, py: 0, by: 0, rot: 0, ay: -8 }
    case 'bored':
      return { px: 0, py: 2, by: 4, rot: 0, ay: 0 }
    case 'asleep':
      return { px: 0, py: 0, by: 4, rot: 0, ay: 0 }
    case 'thinking':
      if (p.job === 'read' || p.job === 'write') return { px: 0, py: 3, by: 0, rot: 0, ay: 0 }
      if (p.job === 'search') return { px: 2, py: -1, by: 0, rot: 0, ay: -2 }
      if (p.job === 'none') return { px: 3, py: -3, by: 0, rot: 0, ay: 0 }
      return { px: 4, py: 0, by: 0, rot: 0, ay: 0 }
    case 'happy':
    case 'party':
      return { px: 0, py: 0, by: 0, rot: 0, ay: -8 }
    case 'sad':
      return { px: 0, py: 3, by: 2, rot: 0, ay: 2 }
    case 'waiting':
      return { px: 0, py: 0, by: 0, rot: 0, ay: -6 }
    case 'oops':
      return { px: 0, py: 1, by: 1, rot: 0, ay: 2 }
    case 'squish':
      return { px: 0, py: 0, by: 2, rot: 0, ay: 1 }
    case 'play':
      if (p.game === 'kitap') return { px: 0, py: 3, by: 0, rot: 0, ay: 0 }
      if (p.game === 'resim') return { px: 4, py: 0, by: 0, rot: 0, ay: 0 }
      return { px: 0, py: 0, by: 0, rot: 0, ay: p.game === 'dans' ? -6 : 0 }
    default:
      if (p.look === 'mouse') return { px: p.gx * 4, py: p.gy * 3, by: 0, rot: 0, ay: 0 }
      return { px: 0, py: 0, by: 0, rot: 0, ay: 0 }
  }
}

const SQUINT =
  px(E1 - 1, BY0 + 1, 1, 1, DARK) + px(E1, BY0 + 2, 1, 1, DARK) + px(E1 - 1, BY0 + 3, 1, 1, DARK) +
  px(E2 + 1, BY0 + 1, 1, 1, DARK) + px(E2, BY0 + 2, 1, 1, DARK) + px(E2 + 1, BY0 + 3, 1, 1, DARK)
const MOUTH = px(BX0 + 5, BY0 + 4, 2, 1, DARK)
const HAPPY_EYES = [E1, E2].map(e => px(e - 1, BY0 + 2, 1, 1, DARK) + px(e, BY0 + 1, 1, 1, DARK) + px(e + 1, BY0 + 2, 1, 1, DARK)).join('')
// Ekrandan sana bakarken gözlerdeki küçük parıltı.
const GLINT = px(E1, BY0 + 1, 0.5, 0.5, '#ffffff') + px(E2, BY0 + 1, 0.5, 0.5, '#ffffff')

/** Yüzün göz (ve gerekirse ağız) katmanı. */
function faceOf(p: Pet, face: Face, to: Pose, from: Pose, skin: string, isLooping: boolean): string {
  // Göz kırpma gözlerle birlikte kayar: göz kapağı üstten iner, altta bir çizgi kalır.
  const lid = (h: number, dy: number) =>
    `<rect x="${E1 * P - 1}" y="${(BY0 + 1 + dy) * P - 1}" width="${(E2 - E1 + 1) * P + 2}" height="0" fill="${skin}"><animate attributeName="height" values="0;0;${h * P - 1};0;0" keyTimes="0;0.46;0.5;0.54;1" ${ease(4)} dur="4.4s" repeatCount="indefinite"/></rect>`
  const eyes = (h: number, dy: number, loop: string, blinks = false, glint = '') =>
    `<g transform="translate(${n(to.px)} ${n(to.py)})">${glide('translate', `${n(from.px)} ${n(from.py)}`, `${n(to.px)} ${n(to.py)}`, 0.1)}<g>${isLooping ? loop : ''}${px(E1, BY0 + 1 + dy, 1, h, DARK)}${px(E2, BY0 + 1 + dy, 1, h, DARK)}${glint}${blinks && isLooping ? lid(h, dy) : ''}</g></g>`
  const wander = `<animateTransform attributeName="transform" type="translate" values="0 0;0 0;4 0;4 0;-4 0;-4 0;0 0" keyTimes="0;0.5;0.56;0.7;0.76;0.9;1" ${ease(6)} dur="9s" repeatCount="indefinite"/>`
  const scan = `<animateTransform attributeName="transform" type="translate" values="-4 0;4 0;-4 0" keyTimes="0;0.85;1" ${ease(2)} dur="2.2s" repeatCount="indefinite"/>`
  // Fare durunca: bir sola, bir sağa bakar, sonra ortada kalır (sana bakar).
  const glance = `<animateTransform attributeName="transform" type="translate" values="0 0;-4 0;-4 0;4 0;4 0;0 0" keyTimes="0;0.15;0.4;0.55;0.8;1" ${ease(5)} dur="${n(AROUND_MS / 1000)}s" fill="freeze"/>`

  switch (face) {
    case 'tickled':
      return SQUINT
    case 'loud':
      return SQUINT + MOUTH
    case 'happy':
    case 'party':
      return HAPPY_EYES
    case 'asleep':
      return px(E1 - 1, BY0 + 2, 2, 1, DARK) + px(E2, BY0 + 2, 2, 1, DARK)
    case 'surprised':
      return eyes(3, -0.5, '') + MOUTH
    case 'sad':
    case 'oops':
      return `${eyes(1, 1, '')}${
        face === 'sad'
          ? px(E1, BY0 + 3, 1, 1, '#8fd3ff', isLooping ? `<animate attributeName="y" values="${(BY0 + 3) * P};${(BY0 + 6) * P}" dur="1.4s" repeatCount="indefinite"/><animate attributeName="opacity" values="1;0" dur="1.4s" repeatCount="indefinite"/>` : '')
          : ''
      }`
    case 'squish':
      return SQUINT
    case 'bored':
      return `${eyes(1, 1, '')}<rect x="${(BX0 + 5) * P}" y="${(BY0 + 4) * P}" width="${2 * P}" height="0" fill="${DARK}">${
        isLooping
          ? `<animate attributeName="height" values="0;0;${P};${P};0;0" keyTimes="0;0.5;0.62;0.78;0.9;1" ${ease(5)} dur="6s" repeatCount="indefinite"/>`
          : ''
      }</rect>`
    case 'curious':
      return eyes(2, 0, '') + px(BX0 + 13, BY0 - 4, 2, 1, DARK) + px(BX0 + 15, BY0 - 3, 1, 1, DARK) + px(BX0 + 14, BY0 - 2, 1, 1, DARK) + px(BX0 + 14, BY0, 1, 1, DARK)
    case 'thinking':
      return eyes(2, 0, p.job === 'read' || p.job === 'memory' ? scan : '', true)
    case 'typing':
      return eyes(2, 0, '')
    case 'waiting':
      return eyes(2, 0, '', true, GLINT)
    case 'play':
      if (p.game === 'dans' || p.game === 'müzik') return HAPPY_EYES
      return eyes(2, 0, p.game === 'kitap' ? scan : '', true)
    default:
      if (p.walkMs > 0) return eyes(2, 0, '')
      if (p.look === 'mouse') return eyes(2, 0, '', true)
      if (p.look === 'around') return eyes(2, 0, glance, false)
      if (p.look === 'me') return eyes(2, 0, '', true, GLINT)
      return eyes(2, 0, wander, true)
  }
}

function headOf(head: string): string {
  const y = BY0 - 1 // gövdenin hemen üstü
  const cap = (c: string, dark: string) => px(BX0 + 1, y - 1, 10, 2, c) + px(BX0 + 9, y, 5, 1, dark) + px(BX0 + 5, y - 2, 2, 1, c)
  switch (head) {
    case 'şapka':
      return px(BX0 + 1, y, 10, 1, DARK) + px(BX0 + 3, y - 4, 6, 4, DARK) + px(BX0 + 3, y - 1, 6, 1, '#C8443C')
    case 'taç':
      return (
        px(BX0 + 2, y - 1, 8, 2, '#F2C230') +
        px(BX0 + 2, y - 2, 1, 1, '#F2C230') + px(BX0 + 5, y - 2, 2, 1, '#F2C230') + px(BX0 + 9, y - 2, 1, 1, '#F2C230') +
        px(BX0 + 5, y - 1, 2, 1, '#E5484D')
      )
    case 'gece':
      return (
        px(BX0, y, 12, 1, '#7f9cff') + px(BX0 + 1, y - 1, 10, 1, '#7f9cff') + px(BX0 + 3, y - 2, 7, 1, '#7f9cff') +
        px(BX0 + 7, y - 3, 4, 1, '#7f9cff') + px(BX0 + 10, y - 2, 2, 1, '#7f9cff') + px(BX0 + 12, y - 2, 2, 2, '#ffffff')
      )
    case 'yılbaşı':
      return (
        px(BX0 + 1, y - 1, 10, 1, '#D8343A') + px(BX0 + 3, y - 2, 7, 1, '#D8343A') + px(BX0 + 7, y - 3, 4, 1, '#D8343A') +
        px(BX0 + 10, y - 2, 2, 1, '#D8343A') + px(BX0 + 12, y - 2, 2, 2, '#ffffff') + px(BX0 - 1, y, 14, 1, '#ffffff')
      )
    case 'parti':
      return (
        px(BX0 + 3, y, 6, 1, '#E77BA6') + px(BX0 + 4, y - 1, 4, 1, '#E77BA6') + px(BX0 + 5, y - 2, 2, 1, '#E77BA6') +
        px(BX0 + 4, y, 1, 1, '#ffffff') + px(BX0 + 6, y - 1, 1, 1, '#ffffff') + px(BX0 + 5, y - 3, 2, 1, '#F2C230')
      )
    case 'kask':
      return px(BX0 - 1, y, 14, 1, '#DDA63A') + px(BX0 + 1, y - 1, 10, 1, '#F2C230') + px(BX0 + 3, y - 2, 6, 1, '#F2C230') + px(BX0 + 5, y - 2, 2, 2, '#DDA63A')
    case 'bere':
      return px(BX0, y, 11, 1, '#8E2B3A') + px(BX0 + 1, y - 1, 9, 1, '#8E2B3A') + px(BX0 + 6, y - 2, 1, 1, '#8E2B3A')
    case 'kep-mor':
      return cap('#7a4fc0', '#5a3594')
    case 'kep-kırmızı':
      return cap('#D8343A', '#a8262b')
    case 'pervane':
      // Pervaneli şapka: kanatlar genişleyip daralarak döner gibi görünür.
      return (
        px(BX0 + 3, y, 6, 1, '#5B8DEF') + px(BX0 + 4, y - 1, 4, 1, '#F2C230') + px(BX0 + 5.5, y - 2, 1, 1, '#4a4f57') +
        `<rect x="${(BX0 + 2) * P}" y="${(y - 3) * P}" width="${8 * P}" height="${P}" fill="#E5484D"><animate attributeName="width" values="${8 * P};${P};${8 * P}" dur="0.32s" repeatCount="indefinite"/><animate attributeName="x" values="${(BX0 + 2) * P};${(BX0 + 5.5) * P};${(BX0 + 2) * P}" dur="0.32s" repeatCount="indefinite"/></rect>`
      )
    default:
      return ''
  }
}

const LENS = ['.GGGGG.', 'GbbbbbG', 'GwwbbbG', 'GwbbbbG', 'GbbbbbG', 'GbbbbbG', '.GGGGG.']

function handOf(hand: string, skin: string): string {
  const sway = (values: string, dur: number) =>
    `<animateTransform attributeName="transform" type="rotate" values="${values}" keyTimes="0;0.5;1" ${ease(2)} dur="${dur}s" repeatCount="indefinite"/>`
  switch (hand) {
    case 'kitap':
      return `${px(BX0 + 2, BY0 + 3, 8, 3, '#f6f1e4')}${px(BX0 + 5.9, BY0 + 3, 0.2, 3, '#b5ad9c')}${px(BX0 + 3, BY0 + 4, 2, 0.25, '#b5ad9c')}${px(BX0 + 7, BY0 + 4, 2, 0.25, '#b5ad9c')}`
    case 'klavye':
      return `${px(BX0 - 1, BY0 + 6, 14, 2, '#3A3A3A')}${[0, 1, 2, 3, 4, 5]
        .map(i =>
          px(BX0 + i * 2, BY0 + 6.5, 1, 1, '#bbbbbb', `<animate attributeName="opacity" values="1;0.25;1" keyTimes="0;0.5;1" dur="0.5s" begin="${n(((i * 5) % 6) * 0.11)}s" repeatCount="indefinite"/>`),
        )
        .join('')}`
    case 'büyüteç':
      return `<g>${sway(`-8 ${R * P} ${(BY0 + 4) * P};8 ${R * P} ${(BY0 + 4) * P};-8 ${R * P} ${(BY0 + 4) * P}`, 2.6)}${px(R, BY0 + 3, 1, 1, '#6e4428')}${px(R + 1, BY0 + 2, 1, 1, '#6e4428')}${pat(R + 1, BY0 - 5, LENS, { G: '#4a4f57', b: '#b9e3ff', w: '#ffffff' })}</g>`
    case 'arama':
      // Büyüteç gözünün önünde: arkasında dev bir göz; ara sıra düşürüp geri alır.
      return `<g><animateTransform attributeName="transform" type="translate" values="0 0;0 0;0 18;0 18;0 0" keyTimes="0;0.62;0.7;0.84;1" ${ease(4)} dur="5s" repeatCount="indefinite"/>${px(E2 + 3, BY0 + 3, 1, 1, '#6e4428')}${px(E2 + 4, BY0 + 4, 1, 1, '#6e4428')}${pat(E2 - 3, BY0 - 2, LENS, { G: '#4a4f57', b: '#b9e3ff', w: '#ffffff' })}${px(E2 - 0.5, BY0 - 0.5, 2, 3, DARK)}${px(E2 - 0.5, BY0 - 0.5, 0.75, 0.75, '#ffffff')}</g>`
    case 'fırça':
      return `<g>${sway(`-14 ${R * P} ${(BY0 + 4) * P};12 ${R * P} ${(BY0 + 4) * P};-14 ${R * P} ${(BY0 + 4) * P}`, 1.5)}${px(R, BY0 + 2, 1, 1, '#a0673f')}${px(R + 1, BY0 + 1, 1, 1, '#a0673f')}${px(R + 2, BY0, 1, 1, '#a0673f')}${px(R + 3, BY0 - 2, 2, 2, '#5B8DEF')}</g>${['#E5484D', '#F2C230', '#5B8DEF', '#5BAA6A']
        .map((color, i) =>
          px(R + 5 + (i % 2) * 2, BY0 - 4 + i * 2, 1, 1, color, `<animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.2;0.8;1" dur="3s" begin="${n(i * 0.7)}s" repeatCount="indefinite"/>`),
        )
        .join('')}`
    case 'klaket':
      return `${px(R, BY0 + 1, 7, 4, DARK)}${px(R + 1, BY0 + 2, 5, 0.5, '#ffffff')}<g><animateTransform attributeName="transform" type="rotate" values="-24 ${R * P} ${(BY0 + 1) * P};0 ${R * P} ${(BY0 + 1) * P};0 ${R * P} ${(BY0 + 1) * P};-24 ${R * P} ${(BY0 + 1) * P}" keyTimes="0;0.15;0.8;1" ${ease(3)} dur="1.6s" repeatCount="indefinite"/>${px(R, BY0 - 1, 7, 2, DARK)}${px(R + 1, BY0 - 1, 1, 2, '#ffffff')}${px(R + 3, BY0 - 1, 1, 2, '#ffffff')}${px(R + 5, BY0 - 1, 1, 2, '#ffffff')}</g>`
    case 'terminal':
      return `${px(R, BY0 - 1, 8, 7, '#4a4f57')}${px(R + 1, BY0, 6, 5, '#1e2230')}${px(R + 2, BY0 + 1, 2, 1, '#3ccf8e')}${px(R + 2, BY0 + 3, 3, 1, '#8a9099')}${px(R + 4.5, BY0 + 1, 1, 1, '#ffffff', `<animate attributeName="opacity" values="1;1;0;0" keyTimes="0;0.5;0.5;1" dur="0.9s" repeatCount="indefinite"/>`)}`
    case 'kahve':
      return `${px(BX0 - 5, BY0 + 2, 3, 3, '#ffffff')}${px(BX0 - 6, BY0 + 3, 1, 1, '#ffffff')}${px(BX0 - 5, BY0 + 2, 3, 1, '#6e4428')}<g>${px(BX0 - 5, BY0, 1, 1, '#c9ced6')}${px(BX0 - 3, BY0 - 1, 1, 1, '#c9ced6')}<animate attributeName="opacity" values="0.2;1;0.2" keyTimes="0;0.5;1" ${ease(2)} dur="2.4s" repeatCount="indefinite"/></g>`
    case 'hatıra': {
      // Düşünce bulutu: içinde eski bir film karesi renk değiştirir.
      const cloud = '#ffffff'
      return (
        px(R - 1, BY0 + 1, 1, 1, cloud) + px(R, BY0 - 1, 1.5, 1.5, cloud) +
        px(R + 2, BY0 - 7, 10, 5, cloud) + px(R + 3, BY0 - 8, 8, 7, cloud) + px(R + 1, BY0 - 6, 12, 3, cloud) +
        px(R + 4, BY0 - 6.5, 6, 3.5, '#4a4f57') +
        px(R + 4.5, BY0 - 6, 5, 2.5, '#8fd3ff', `<animate attributeName="fill" values="#8fd3ff;#5cc96b;#ffcc33;#ef6f9a;#8fd3ff" dur="2.4s" calcMode="discrete" repeatCount="indefinite"/>`) +
        px(R + 4.5, BY0 - 3.5, 1, 0.5, '#c9ced6') + px(R + 6.5, BY0 - 3.5, 1, 0.5, '#c9ced6') + px(R + 8.5, BY0 - 3.5, 1, 0.5, '#c9ced6')
      )
    }
    case 'pano':
      // Plan panosu: satırlar sırayla yeşil tik alır.
      return (
        px(R, BY0 - 2, 7, 9, '#a0673f') + px(R + 1, BY0 - 1, 5, 7, '#f6f1e4') + px(R + 2, BY0 - 3, 3, 1.5, '#8a9099') +
        [0, 1, 2]
          .map(
            i =>
              px(R + 3, BY0 + 0.25 + i * 2, 2.5, 0.5, '#b5ad9c') +
              px(R + 1.5, BY0 + i * 2, 1, 1, '#3ccf8e', `<animate attributeName="opacity" values="0;0;1;1;0" keyTimes="0;${n(0.2 + i * 0.2)};${n(0.25 + i * 0.2)};0.95;1" dur="3.2s" repeatCount="indefinite"/>`),
          )
          .join('')
      )
    case 'mini':
      // Yardımcı ajan: yanında zıplayan minik bir Clawd.
      return `<g><animateTransform attributeName="transform" type="translate" values="0 0;0 -4;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="0.5s" repeatCount="indefinite"/>${px(R + 1, BY0 + 2, 6, 3, skin)}${px(R, BY0 + 3, 1, 1, skin)}${px(R + 7, BY0 + 3, 1, 1, skin)}${px(R + 2.5, BY0 + 2.5, 0.75, 1, DARK)}${px(R + 4.75, BY0 + 2.5, 0.75, 1, DARK)}${px(R + 1.5, BY0 + 5, 0.75, 1, skin)}${px(R + 5.75, BY0 + 5, 0.75, 1, skin)}</g>`
    case 'kutu':
      // Kurulum: kutunun kapağı açılır, içinden parçalar fırlar.
      return (
        px(R, BY0 + 1, 7, 5, '#c8955a') + px(R + 3, BY0 + 1, 1, 5, '#e8c48a') +
        `<g><animateTransform attributeName="transform" type="rotate" values="0 ${R * P} ${(BY0 + 1) * P};-35 ${R * P} ${(BY0 + 1) * P};0 ${R * P} ${(BY0 + 1) * P}" keyTimes="0;0.5;1" ${ease(2)} dur="1.2s" repeatCount="indefinite"/>${px(R - 0.5, BY0, 8, 1.2, '#b07f45')}</g>` +
        ['#5B8DEF', '#3ccf8e', '#F2C230']
          .map((c, i) => `<rect x="${(R + 1.5 + i * 2) * P}" y="${BY0 * P}" width="${P}" height="${P}" fill="${c}" opacity="0">${floatUp(BY0 * P, (BY0 - 6) * P, 1.2, i * 0.4)}</rect>`)
          .join('')
      )
    case 'injector':
      // Injector / M&C projesi: elinde piksel bir enjektör.
      return px(R - 1, BY0 + 2.5, 1, 1, '#3ccf8e') + px(R, BY0 + 2, 6, 2, '#c9ced6') + px(R + 1, BY0 + 2, 1, 2, '#4a4f57') + px(R + 4, BY0 + 2, 0.5, 2, '#8a9099') + px(R + 6, BY0 + 2.5, 2, 1, '#8a9099') + px(R + 8, BY0 + 2.75, 1, 0.5, '#4a4f57')
    default:
      return ''
  }
}

function gearSvg(gear: Gear, skin: string): string {
  const neck =
    gear.neck === 'fular'
      ? px(BX0, BY0 + 4, 12, 1, '#C8443C') + px(BX0 + 8, BY0 + 5, 2, 2, '#B03A33')
      : gear.neck === 'papyon'
        ? px(BX0 + 4, BY0 + 4, 1.5, 1.5, DARK) + px(BX0 + 6.5, BY0 + 4, 1.5, 1.5, DARK) + px(BX0 + 5.5, BY0 + 4.25, 1, 1, '#3a3a3a')
        : gear.neck === 'kamera'
          ? px(BX0 + 2, BY0 + 3.5, 1, 0.5, DARK) + px(BX0 + 9, BY0 + 3.5, 1, 0.5, DARK) + px(BX0 + 4, BY0 + 3.5, 4, 2.5, '#2c3036') + px(BX0 + 5.25, BY0 + 4, 1.5, 1.5, '#b9e3ff') + px(BX0 + 7, BY0 + 3.5, 0.75, 0.5, '#ff4d4d')
          : ''
  const frame = (e: number, fill: string) =>
    `<rect x="${(e - 1) * P}" y="${(BY0 + 0.5) * P}" width="${3 * P}" height="${3 * P}" fill="${fill}" fill-opacity="0.45" stroke="${DARK}" stroke-width="1.6"/>`
  const bridge = `<path d="M${(E1 + 2) * P} ${(BY0 + 2) * P}H${(E2 - 1) * P}" stroke="${DARK}" stroke-width="1.6"/>`
  const glasses =
    gear.glasses === 'gozluk'
      ? `${frame(E1, 'none')}${frame(E2, 'none')}${bridge}`
      : gear.glasses === '3d'
        ? `${frame(E1, '#E5484D')}${frame(E2, '#5B8DEF')}${bridge}`
        : ''
  const suit = gear.suit
    ? px(BX0, BY0 + 3, 12, 3, '#6b3fa0') + px(BX0 + 4.5, BY0 + 3, 3, 1, '#ffffff') + px(BX0 + 5.5, BY0 + 3.5, 1, 2, '#3a2060')
    : ''
  const phones = gear.phones
    ? px(BX0 - 1, BY0 - 1, 14, 1, '#c9ced6') + px(BX0 - 2, BY0 + 1, 2, 3, '#C8443C') + px(BX0 + 12, BY0 + 1, 2, 3, '#C8443C')
    : ''
  const badge =
    gear.badge === 'bandaj'
      ? px(BX0 + 0.5, BY0 + 3.5, 3, 1, '#f2d3b0') + px(BX0 + 1.5, BY0 + 3, 1, 2, '#f2d3b0') + px(BX0 + 1.75, BY0 + 3.75, 0.5, 0.5, '#c9a27e')
      : gear.badge === 'madalya'
        ? px(BX0 + 8, BY0 + 3, 1, 1.5, '#5B8DEF') + px(BX0 + 9, BY0 + 3, 1, 1.5, '#E5484D') + px(BX0 + 8, BY0 + 4.5, 2, 1.5, '#F2C230')
        : ''
  const drop = (x: number, dur: number, begin: number) =>
    `<rect x="${x * P}" y="${(BY0 - 1) * P}" width="${P}" height="${1.5 * P}" fill="#8fd3ff" opacity="0"><animate attributeName="opacity" values="0;1;0" dur="${dur}s" begin="${begin}s" repeatCount="indefinite"/><animate attributeName="y" values="${(BY0 - 1) * P};${(BY0 + 3) * P}" dur="${dur}s" begin="${begin}s" repeatCount="indefinite"/></rect>`
  const sweat = gear.sweat >= 2 ? drop(BX0 + 12.5, 1, 0) + drop(BX0 - 1.5, 1, 0.5) : gear.sweat === 1 ? drop(BX0 + 12.5, 1.8, 0) : ''
  return suit + badge + neck + glasses + phones + headOf(gear.head) + handOf(gear.hand, skin) + sweat
}

const PROJECT_HEAD: Record<string, string> = {
  baret: 'kask',
  tac: 'taç',
  'kep-mor': 'kep-mor',
  'kep-kirmizi': 'kep-kırmızı',
  bere: 'bere',
  pervane: 'pervane',
}

function gearOf(p: Pet, face: Face): Gear {
  const now = new Date()
  const hour = now.getHours()
  const day = `${String(now.getDate()).padStart(2, '0')}.${String(now.getMonth() + 1).padStart(2, '0')}`
  const level = levelOf(prefs.messages)
  const own = (GEAR_LEVEL[prefs.gear] ?? 99) <= level ? prefs.gear : 'yok'
  const working = face === 'thinking'
  const aks = info.aks

  // Sıra: gece takkesi < proje şapkası < kendi şapkası/tacı < yılbaşı < doğum günü < işin şapkası.
  let head = hour >= 23 || hour < 6 ? 'gece' : ''
  head = PROJECT_HEAD[aks.kafa ?? ''] ?? head
  if (own === 'şapka' || own === 'taç') head = own
  if ((now.getMonth() === 11 && now.getDate() >= 25) || (now.getMonth() === 0 && now.getDate() === 1)) head = 'yılbaşı'
  if (prefs.birthday !== '' && prefs.birthday === day) head = 'parti'
  if (working && (p.job === 'run' || p.job === 'install')) head = 'kask'
  if (working && p.job === 'art') head = 'bere'
  if (face === 'party') head = 'parti'
  if (face === 'play' && p.game === 'resim') head = 'bere'

  let hand = ''
  if (face === 'idle' && hour >= 6 && hour < 10) hand = 'kahve'
  if ((face === 'idle' || face === 'happy') && aks.el === 'injector') hand = 'injector'
  if (working) {
    const byJob: Record<Job, string> = {
      none: '',
      read: 'kitap',
      write: 'klavye',
      run: 'terminal',
      web: 'büyüteç',
      art: 'fırça',
      film: 'klaket',
      search: 'arama',
      memory: 'hatıra',
      plan: 'pano',
      agent: 'mini',
      install: 'kutu',
    }
    hand = byJob[p.job]
  }
  if (face === 'play') hand = p.game === 'kitap' ? 'kitap' : p.game === 'resim' ? 'fırça' : ''

  let glasses: Gear['glasses'] = own === 'gözlük' || aks.yuz === 'gozluk' || (working && p.job === 'read') ? 'gozluk' : ''
  if (aks.yuz === 'gozluk-3d') glasses = '3d'
  if (hand === 'arama') glasses = ''
  const neck: Gear['neck'] =
    own === 'fular' || aks.boyun === 'fular' ? 'fular' : aks.boyun === 'papyon' ? 'papyon' : aks.boyun === 'kamera' ? 'kamera' : ''

  return {
    head,
    hand,
    glasses,
    neck,
    suit: aks.govde === 'takim-mor',
    phones: face === 'play' && p.game === 'müzik',
    badge: info.rozet,
    sweat: info.ter,
  }
}

function sameGear(a: Gear, b: Gear): boolean {
  return (
    a.head === b.head && a.hand === b.hand && a.glasses === b.glasses && a.neck === b.neck &&
    a.suit === b.suit && a.phones === b.phones && a.badge === b.badge && a.sweat === b.sweat
  )
}

function bubble(text: string, inner: string, x: number): string {
  const shown = esc(text.length > 34 ? `${text.slice(0, 33)}…` : text)
  const width = 20 + Math.min(text.length, 34) * 6.9
  return `<g transform="translate(${n(BX + x)} 30)" shape-rendering="auto">${inner}<path d="M0 4l10-5v9z" fill="#fff8ec" stroke="#0000003a"/><rect x="8" y="-12" width="${n(width)}" height="26" rx="13" fill="#fff8ec" stroke="#0000003a"/><path d="M8.6 -1.6v7.2" stroke="#fff8ec" stroke-width="2"/><text x="${n(8 + width / 2)}" y="5.5" text-anchor="middle" font-family="Segoe UI,ui-sans-serif,system-ui,sans-serif" font-size="12" font-weight="600" fill="#b4532f">${shown}</text></g>`
}

/** Gövdenin dışında, yüz ve aksesuar dışındaki süsler: z, düşünce, duman, konfeti, nota, ünlem. */
function extrasOf(p: Pet, face: Face, skin: string): string {
  const notes = (color: string) =>
    [0, 1, 2]
      .map(i => `<text x="${(R - 1 + i * 3) * P}" y="${BY0 * P}" font-family="Segoe UI Symbol,sans-serif" font-size="${10 + (i % 2) * 2}" fill="${color}" opacity="0">${i % 2 === 0 ? '&#9834;' : '&#9835;'}${floatUp(BY0 * P, (BY0 - 6) * P, 2.2, i * 0.7)}</text>`)
      .join('')
  if (face === 'thinking' && p.job === 'none') {
    return [0, 1, 2]
      .map(i =>
        px(BX0 + 13 + i * 2, BY0 - 2 - i * 2, 1 + i * 0.25, 1 + i * 0.25, skin, `<animate attributeName="opacity" values="0.25;1;0.25" keyTimes="0;0.5;1" ${ease(2)} dur="1.3s" begin="${n(i * 0.25)}s" repeatCount="indefinite"/>`),
      )
      .join('')
  }
  if (face === 'asleep' || face === 'bored') {
    return [0, 1]
      .map(
        i =>
          `<text x="${80 + i * 8}" y="22" font-family="Consolas,ui-monospace,monospace" font-weight="700" font-size="${9 + i * 3}" fill="#7f9cff" opacity="0">z<animate attributeName="opacity" values="0;1;0" keyTimes="0;0.4;1" dur="3.2s" begin="${n(1.2 + i * 0.9)}s" repeatCount="indefinite"/><animate attributeName="y" values="24;8" dur="3.2s" begin="${n(1.2 + i * 0.9)}s" repeatCount="indefinite"/></text>`,
      )
      .join('')
  }
  if (face === 'waiting') {
    return `<g>${blinkAnim(0.9)}${px(BX0 + 5.5, BY0 - 7, 1.25, 3, '#F2C230')}${px(BX0 + 5.5, BY0 - 3.25, 1.25, 1, '#F2C230')}</g>`
  }
  if (face === 'oops') {
    return [0, 1, 2]
      .map(i => `<rect x="${(BX0 + 3 + i * 3) * P}" y="${(BY0 - 2) * P}" width="${(2 + (i % 2)) * P}" height="${(2 + (i % 2)) * P}" fill="${i === 1 ? '#9a9a9a' : '#cfcfcf'}" opacity="0">${floatUp((BY0 - 2) * P, (BY0 - 8) * P, 1.2, i * 0.3)}</rect>`)
      .join('')
  }
  if (face === 'party') {
    return ['#E5484D', '#F2C230', '#5B8DEF', '#5BAA6A', '#E77BA6', '#9B6BD6', '#F2C230']
      .map((c, i) => `<rect x="${(BX0 - 4 + i * 3) * P}" y="0" width="${P}" height="${P}" fill="${c}" opacity="0"><animate attributeName="opacity" values="0;1;1;0" keyTimes="0;0.1;0.8;1" dur="1.6s" begin="${n((i * 0.23) % 1)}s" repeatCount="indefinite"/><animate attributeName="y" values="-4;${H - 4}" dur="1.6s" begin="${n((i * 0.23) % 1)}s" repeatCount="indefinite"/></rect>`)
      .join('')
  }
  if (face === 'squish') {
    const arrow = (x: number) =>
      `<g>${blinkAnim(1)}${px(x, BY0 - 3, 1, 2, '#7f9cff')}${px(x - 1, BY0 - 1, 3, 1, '#7f9cff')}${px(x, BY0, 1, 1, '#7f9cff')}</g>`
    return arrow(BX0 - 3) + arrow(BX0 + 14)
  }
  if (face === 'play' && (p.game === 'dans' || p.game === 'müzik')) {
    return notes(p.game === 'dans' ? '#E77BA6' : '#5B8DEF')
  }
  return ''
}

function svg(p: Pet, face: Face, isLive: boolean): string {
  const time = Date.now()
  const skin = COLORS[prefs.color] ?? '#D97757'
  const to = poseOf(p, face)
  const gear = gearOf(p, face)
  const was: Drawn = drawn ?? { pose: to, face, gear, sayId: -1, saidAt: 0, x: p.x }
  const from = was.pose
  const isNewSay = p.sayId !== was.sayId
  const saidAt = isNewSay ? time : was.saidAt
  drawn = { pose: to, face, gear, sayId: p.sayId, saidAt, x: p.x }

  const sitting = to.by >= 4
  const scale = 0.9 + 0.025 * (levelOf(prefs.messages) - 1)
  const typingLike = face === 'typing' || face === 'curious' || face === 'loud'
  const walking = p.walkMs > 0
  const walkSec = walking ? p.walkMs / 1000 : 0.4

  // Yüz: değiştiyse eskisi solarken yenisi belirir.
  const faceNow = faceOf(p, face, to, from, skin, true)
  const faces =
    was.face === face
      ? `<g>${faceNow}</g>`
      : `<g opacity="0">${FADE_OUT}${faceOf(p, was.face, from, from, skin, false)}</g><g>${FADE_IN}${faceNow}</g>`

  // Aksesuar: değiştiyse yukarıdan süzülerek gelir, eskisi solar.
  const gears = sameGear(was.gear, gear)
    ? `<g>${gearSvg(gear, skin)}</g>`
    : `<g opacity="0">${FADE_OUT}${gearSvg(was.gear, skin)}</g><g>${FADE_IN}${glide('translate', '0 -5', '0 0', 0.32)}${gearSvg(gear, skin)}</g>`

  // Tıklama aşamaları (yalnızca canlı çerçevede): gül, gül, kız, küs.
  const laughAt = 'hit1.click;hit2.click'
  const hide = isLive
    ? `<set attributeName="opacity" to="0" begin="${laughAt}" dur="1s"/><set attributeName="opacity" to="0" begin="hit3.click" dur="1.6s"/><set attributeName="opacity" to="0" begin="hit4.click" fill="freeze"/>`
    : ''
  const stage = (begin: string, timing: string, body: string) =>
    `<g opacity="0"><set attributeName="opacity" to="1" begin="${begin}" ${timing}/>${body}</g>`
  const angry = px(E1 - 1, BY0 + 1, 2, 1, DARK) + px(E1, BY0 + 2, 1, 1, DARK) + px(E2, BY0 + 1, 2, 1, DARK) + px(E2, BY0 + 2, 1, 1, DARK)
  const sulky = px(E1 - 1, BY0 + 2, 2, 1, DARK) + px(E2, BY0 + 2, 2, 1, DARK)
  const stagesFace = isLive
    ? stage(laughAt, 'dur="1s"', SQUINT) + stage('hit3.click', 'dur="1.6s"', angry + MOUTH) + stage('hit4.click', 'fill="freeze"', sulky)
    : ''
  const stagesSay = isLive
    ? stage(laughAt, 'dur="1s"', bubble(line('tickle'), '', p.x)) +
      stage('hit3.click', 'dur="1.6s"', bubble(line('annoyed'), '', p.x)) +
      stage('hit4.click', 'fill="freeze"', bubble(line('sulk'), '', p.x))
    : ''
  const hits = isLive
    ? ['', 'hit1.click+1s', 'hit2.click+1s', 'hit3.click+1.6s']
        .map(
          (begin, i) =>
            `<rect id="hit${i + 1}" x="${n(12 + p.x)}" y="4" width="76" height="60" fill="#000" fill-opacity="0" style="cursor:pointer"${
              begin === '' ? '/>' : ` display="none"><set attributeName="display" to="inline" begin="${begin}" fill="freeze"/></rect>`
            }`,
        )
        .join('')
    : ''

  const pivot = `${(BX0 + 6) * P} ${(BY0 + 6) * P}`
  const wiggleValues = [0, -9, 8, -7, 6, -4, 0].map(a => `${a} ${pivot}`).join(';')
  const wiggleTimes = `keyTimes="0;0.16;0.33;0.5;0.66;0.83;1" ${ease(6)}`
  const wiggle =
    face === 'tickled'
      ? `<animateTransform attributeName="transform" type="rotate" values="${wiggleValues}" ${wiggleTimes} dur="0.6s" repeatCount="indefinite"/>`
      : isLive
        ? `<animateTransform attributeName="transform" type="rotate" values="${wiggleValues}" ${wiggleTimes} begin="${laughAt}" dur="1s"/>`
        : ''

  // Gövdenin kendi hayatı: yazarken her harfte eğilme, sevinince zıplama, yoksa nefes.
  let life: string
  if (typingLike) {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 1.2;0 0" keyTimes="0;0.4;1" ${ease(2)} dur="0.18s"/>`
  } else if (face === 'happy' || face === 'party') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0;0 -4;0 0" keyTimes="0;0.25;0.5;0.72;1" ${ease(4)} dur="0.9s" repeatCount="indefinite"/>`
  } else if (face === 'surprised') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 -8;0 0" keyTimes="0;0.4;1" ${ease(2)} dur="0.36s"/>`
  } else if (face === 'waiting') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 -3;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="0.7s" repeatCount="indefinite"/>`
  } else if (face === 'squish') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 3;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="1s" repeatCount="indefinite"/>`
  } else if (face === 'play' && p.game === 'dans') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;-4 -3;0 0;4 -3;0 0" keyTimes="0;0.25;0.5;0.75;1" ${ease(4)} dur="0.8s" repeatCount="indefinite"/>`
  } else if (face === 'play' && p.game === 'müzik') {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 1.5;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="0.6s" repeatCount="indefinite"/>`
  } else if (walking) {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 -1.5;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="0.3s" repeatCount="indefinite"/>`
  } else {
    life = `<animateTransform attributeName="transform" type="translate" values="0 0;0 -1.4;0 0" keyTimes="0;0.5;1" ${ease(2)} dur="${sitting ? 4.6 : 3.2}s" repeatCount="indefinite"/>`
  }

  // Kollar: yazarken tıklar, beklerken sağ kol el sallar.
  const armTap = (begin: number) =>
    face === 'thinking' && p.job === 'write'
      ? `<animate attributeName="y" values="${(BY0 + 2) * P};${(BY0 + 4) * P};${(BY0 + 2) * P}" keyTimes="0;0.5;1" ${ease(2)} dur="0.32s" begin="${begin}s" repeatCount="indefinite"/>`
      : ''
  const wave =
    face === 'waiting'
      ? `<animate attributeName="y" values="${(BY0 + 2) * P};${(BY0 - 1) * P};${(BY0 + 2) * P}" keyTimes="0;0.5;1" ${ease(2)} dur="0.45s" repeatCount="indefinite"/>`
      : armTap(0.16)
  const arms = `<g transform="translate(0 ${n(to.ay)})">${glide('translate', `0 ${n(from.ay)}`, `0 ${n(to.ay)}`, 0.3)}${px(BX0 - 2, BY0 + 2, 2, 2, skin, armTap(0))}${px(BX0 + 12, BY0 + 2, 2, 2, skin, wave)}</g>`

  const tapDur = p.isLong ? 0.28 : 0.5
  const taps = face === 'thinking' && (p.job === 'none' || p.isLong)
  const step = (begin: number) =>
    `<animate attributeName="height" values="${2 * P};${1.1 * P};${2 * P}" keyTimes="0;0.5;1" dur="0.3s" begin="${begin}s" repeatDur="${n(walkSec)}s"/>`
  const leg = (dx: number, tap: boolean, walkBegin: number) =>
    px(
      BX0 + dx,
      BY0 + 6,
      1,
      2,
      skin,
      walking
        ? step(walkBegin)
        : tap
          ? `<animate attributeName="height" values="${2 * P};${1.2 * P};${2 * P}" keyTimes="0;0.5;1" ${ease(2)} dur="${tapDur}s" repeatCount="indefinite"/>`
          : '',
    )

  const extra = extrasOf(p, face, skin)

  let said = ''
  const left = BUBBLE_MS - (time - saidAt)
  if (p.say !== '' && left > 0) {
    const bx = BX + p.x
    const pop = isNewSay
      ? `<animateTransform attributeName="transform" type="translate" values="${n(bx - 10)} 34;${n(bx + 1.5)} 30;${n(bx)} 30" keyTimes="0;0.7;1" ${ease(2)} dur="0.32s"/><animate attributeName="opacity" values="0;1" keyTimes="0;1" ${ease(1)} dur="0.22s"/>`
      : ''
    const fade = `<animate attributeName="opacity" values="1;0" keyTimes="0;1" ${ease(1)} begin="${n(left / 1000)}s" dur="0.5s" fill="freeze"/>`
    said = `<g>${hide}${bubble(p.say, pop + fade, p.x)}</g>`
  }

  // Şeritte yürüme: tüm Clawd x'e kayar; yürürken bacaklar adım atar.
  const moveX = `<g transform="translate(${n(p.x)} 0)">${
    was.x === p.x ? '' : `<animateTransform attributeName="transform" type="translate" values="${n(was.x)} 0;${n(p.x)} 0" keyTimes="0;1" dur="${n(walkSec)}s"/>`
  }`

  const base = `${(BX0 + 6) * P} ${H}`
  return inPhase(time, `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" shape-rendering="crispEdges">
${moveX}
<g transform="translate(${base}) scale(${n(scale)}) translate(-${(BX0 + 6) * P} -${H})">
<g>${wiggle}
${leg(1, false, 0)}${leg(3, false, 0.15)}${leg(8, false, 0)}${leg(10, taps, 0.15)}
<g transform="translate(0 ${n(to.by)})">${glide('translate', `0 ${n(from.by)}`, `0 ${n(to.by)}`, 0.42)}
<g transform="rotate(${n(to.rot)} ${pivot})">${glide('rotate', `${n(from.rot)} ${pivot}`, `${n(to.rot)} ${pivot}`, 0.3)}
<g>${life}
${arms}
${px(BX0, BY0, 12, 6, skin)}
<g>${hide}${faces}</g>${stagesFace}
${gears}
</g></g></g>
</g>
${extra}
</g>
</g>
${said}${stagesSay}
${hits}
</svg>`)
}

/**
 * Resim her değiştiğinde SVG baştan yüklenir ve tekrarlayan animasyonlar (nefes,
 * göz kırpma, bacaklar) sıfırdan başlar: gözler her kaydığında Clawd "pır pır"
 * ederdi. Tekrarlayan her animasyonun başlangıcı saate bağlanır; yeni resim eski
 * resmin kaldığı yerden devam eder.
 */
function inPhase(time: number, doc: string): string {
  const now = time / 1000
  return doc.replace(/<(animate|animateTransform)\b[^>]*repeatCount="indefinite"[^>]*>/g, tag => {
    const dur = /\bdur="([\d.]+)s"/.exec(tag)
    if (dur === null) return tag
    const d = Number(dur[1])
    const begin = /\bbegin="([^"]*)"/.exec(tag)
    if (begin !== null && !/^-?[\d.]+s$/.test(begin[1] ?? '')) return tag
    const b = begin === null ? 0 : Number((begin[1] ?? '0').replace('s', ''))
    if (!(d > 0) || !Number.isFinite(b)) return tag
    const at = `begin="${n(-(((now - b) % d) + d) % d)}s"`
    return begin === null ? tag.replace(/^<(animate|animateTransform)\b/, m => `${m} ${at}`) : tag.replace(begin[0], at)
  })
}

const TEXT_FACE: Record<Face, string> = {
  idle: '▐▛███▜▌',
  typing: '▐▙███▟▌ …',
  curious: '▐▛███▜▌ ?',
  loud: '▐>███<▌ !',
  bored: '▐▄███▄▌',
  asleep: '▐▄███▄▌ zZ',
  thinking: '▐▀███▀▌ …',
  happy: '▐^███^▌',
  sad: '▐▄███▄▌ …',
  surprised: '▐█o█o█▌ !',
  tickled: '▐>███<▌',
  waiting: '▐▛███▜▌ !?',
  oops: '▐x███x▌ ~',
  party: '▐^███^▌ *',
  squish: '▐>▄▄▄<▌',
  play: '▐^███^▌ ♪',
}

// ───────────────────────── komut ─────────────────────────

const HELP =
  'Kullanım: /clawd [durum | gizle | göster | sessiz | sesli | isim <ad> | renk <turuncu|mavi|yeşil|mor|pembe|sarı> | aksesuar <yok|fular|gözlük|şapka|taç> | doğumgünü <GG.AA> | oyun <dans|müzik|kitap|resim|uyu|kutla> | göz <aç|kapat|ayar|sıfırla>]'

async function startGame($: EngineInterface, game: Game): Promise<void> {
  gameEnd?.cancel()
  walkEnd?.cancel()
  still?.cancel()
  around?.cancel()
  sleep?.cancel()
  await show($, { game, face: 'idle', walkMs: 0, look: cur.look === 'none' ? 'none' : 'me', gx: 0, gy: 0 }, line(game === '' ? 'hello' : game))
  gameEnd = $.clock.after(GAME_MS, () => {
    void show($, { game: '' })
    sleepLater($)
  })
}

async function command($: EngineInterface, args: string): Promise<string> {
  const [verb = '', ...restWords] = args.trim().split(/\s+/)
  const value = restWords.join(' ').trim()
  const level = levelOf(prefs.messages)
  const who = prefs.name === '' ? 'Clawd' : prefs.name

  switch (verb.toLocaleLowerCase('tr')) {
    case '':
    case 'durum': {
      const next = LEVELS[level]
      const toGo = next === undefined ? 'en üst seviyede' : `sonraki seviyeye ${next - prefs.messages} mesaj`
      const view = viewOn ? '' : ' Tepsi menüsünde "yalnızca masaüstü" seçili, mod şu an gizli.'
      const gaze = prefs.isGazeOff ? ', göz takibi kapalı' : mouse === undefined ? ', fare yardımcısı çalışmıyor' : ''
      return `${who}: seviye ${level}, ${prefs.messages} mesaj, ${prefs.days} gün birlikte (${toGo}). Renk ${prefs.color}, aksesuar ${prefs.gear}${prefs.isMuted ? ', sessiz' : ''}${gaze}.${view}\n${HELP}`
    }
    case 'gizle':
      await savePrefs($, { isHidden: true })
      return 'Clawd gizlendi. Geri getirmek için: /clawd göster'
    case 'göster':
    case 'goster':
      await savePrefs($, { isHidden: false })
      await show($, { face: 'happy' }, line('hello'))
      restLater($, 2200)
      return 'Clawd geri geldi.'
    case 'sessiz':
      await savePrefs($, { isMuted: true })
      return 'Sesler kapatıldı.'
    case 'sesli':
      await savePrefs($, { isMuted: false })
      return 'Sesler açıldı.'
    case 'isim':
      if (value === '') return 'Bir isim yaz: /clawd isim Pofuduk'
      await savePrefs($, { name: value.slice(0, 20) })
      await show($, { face: 'happy' }, `ben ${value.slice(0, 20)}!`)
      restLater($, 2200)
      return `Artık adı ${value.slice(0, 20)}.`
    case 'renk': {
      const color = value.toLocaleLowerCase('tr')
      if (COLORS[color] === undefined) return `Renkler: ${Object.keys(COLORS).join(', ')}`
      await savePrefs($, { color })
      return `Renk ${color} oldu.`
    }
    case 'aksesuar': {
      const gear = value.toLocaleLowerCase('tr')
      const need = GEAR_LEVEL[gear]
      if (need === undefined) return `Aksesuarlar: ${Object.keys(GEAR_LEVEL).join(', ')}`
      if (need > level) {
        return `"${gear}" seviye ${need}'te açılıyor (${(LEVELS[need - 1] ?? 0) - prefs.messages} mesaj kaldı).`
      }
      await savePrefs($, { gear })
      return `Aksesuar: ${gear}.`
    }
    case 'doğumgünü':
    case 'dogumgunu': {
      const match = /^(\d{1,2})[./](\d{1,2})$/.exec(value)
      if (match === null) return 'Gün ve ay yaz: /clawd doğumgünü 14.03'
      const birthday = `${String(match[1]).padStart(2, '0')}.${String(match[2]).padStart(2, '0')}`
      await savePrefs($, { birthday })
      return `Doğum günü ${birthday} olarak kaydedildi.`
    }
    case 'oyun': {
      const wanted = value.toLocaleLowerCase('tr').replace('muzik', 'müzik')
      const game = GAMES.find(g => g === wanted)
      if (game === undefined) return `Oyunlar: ${GAMES.join(', ')}`
      if (cur.isWorking) return 'Clawd şu an çalışıyor; iş bitince oynar.'
      await startGame($, game)
      return `Clawd ${game} oynuyor (30 saniye).`
    }
    case 'göz':
    case 'goz': {
      const sub = value.toLocaleLowerCase('tr')
      if (sub === 'kapat') {
        await savePrefs($, { isGazeOff: true })
        await show($, { look: 'none', gx: 0, gy: 0 })
        return 'Göz takibi kapandı. Açmak için: /clawd göz aç'
      }
      if (sub === 'aç' || sub === 'ac') {
        await savePrefs($, { isGazeOff: false })
        return mouse === undefined ? 'Göz takibi açık, ama fare yardımcısı çalışmıyor (Python bulunamadı mı?).' : 'Göz takibi açık.'
      }
      if (sub === 'sıfırla' || sub === 'sifirla') {
        await savePrefs($, { hasCal: false, calDx: 0, calDy: 0 })
        return 'Ölçüm silindi; Clawd yerini yeniden tahmin ediyor.'
      }
      if (sub === 'ayar') {
        if (mouse === undefined) return 'Fare yardımcısı çalışmıyor; ölçüm yapılamaz.'
        $.clock.after(4000, () => {
          const m = mouse
          if (m === undefined || m.pen === null || m.pen.length !== 4) return
          const [left = 0, , right = 0, bottom = 0] = m.pen
          const s = m.dpi / 96
          void savePrefs($, { hasCal: true, calDx: (m.x - (left + right) / 2) / s - cur.x, calDy: (bottom - m.y) / s }).then(() =>
            show($, { face: 'happy', look: 'me', gx: 0, gy: 0 }, 'tamam, yerimi öğrendim!'),
          )
          restLater($, 2200)
        })
        return 'Fareyi 4 saniye içinde Clawd\'ın gözlerinin üstüne getir ve kıpırdatma.'
      }
      return 'Kullanım: /clawd göz aç | kapat | ayar | sıfırla'
    }
    default:
      return HELP
  }
}

// ───────────────────────── olaylar ─────────────────────────

export const register: Register = on => {
  on('session.start', async ($, e, next) => {
    const stored = await $.store.get('prefs')
    const loaded: Prefs = { ...DEFAULTS, ...(typeof stored === 'object' && stored !== null ? stored : {}) }
    const day = today()
    if (loaded.lastDay !== day) {
      loaded.lastDay = day
      loaded.days += 1
    }
    await savePrefs($, loaded)
    await $.command.register({ name: 'clawd', description: 'Clawd modunun durumu, ayarları ve oyunları' })

    const home = (await $.env.get('USERPROFILE')) ?? (await $.env.get('HOME')) ?? ''
    viewPath = home === '' ? '' : `${home}/.claude/clawd_gorunum.json`
    viewOn = (await read($, viewAtom)).isOn
    await readView($)
    $.clock.every(VIEW_POLL_MS, () => {
      void readView($)
    })
    info = { ...NO_INFO, ...(await read($, infoAtom)) }

    const d = new Date()
    const isBirthday =
      loaded.birthday === `${String(d.getDate()).padStart(2, '0')}.${String(d.getMonth() + 1).padStart(2, '0')}`
    const hello = isBirthday ? 'iyi ki doğdun!' : loaded.name === '' ? line('hello') : `ben ${loaded.name}, ${line('hello')}`
    // Eski sürümün sakladığı durumda yeni alanlar yok: varsayılanlarla tamamlanır.
    cur = { ...START, ...(await read($, pet)) }
    await show($, { face: 'idle', col: 0, job: 'none', isWorking: false, isLong: false, walkMs: 0, game: '', look: 'none' }, hello)
    sleepLater($)

    $.clock.every(BREAK_EVERY_MS, () => {
      if (Date.now() - lastActiveAt < 15 * 60_000) {
        void show($, {}, line('rest'))
      }
    })
    $.clock.every(STROLL_EVERY_MS, () => strollMaybe($))

    // Masaüstü uygulaması oturumu SDK olarak açar (surface null, isInteractive false):
    // yardımcı ilk masaüstü çiziminde başlar, burada değil.
    return next(e)
  })

  on('command.run', { command: 'clawd' }, async ($, e) => ({ text: await command($, e.args) }))

  on('prompt.edit', async ($, e, next) => {
    const box = await next(e)
    const now = Date.now()
    const before = e.text
    const text = box.text
    const wasAsleep = cur.face === 'asleep'
    lastActiveAt = now
    sleep?.cancel()
    still?.cancel()
    around?.cancel()

    if (now - lastEditAt > REST_MS + 1000) {
      typingSince = now
    }
    lastEditAt = now
    edits = edits.filter(at => now - at < 2000)
    edits.push(now)

    if (text.length === 0) {
      const erased = before.length > 20
      await show($, { face: erased ? 'surprised' : 'idle', col: 0, game: '' }, erased ? line('erase') : undefined)
      restLater($, erased ? 1500 : REST_MS)
      return box
    }

    const letters = text.replace(/[^\p{L}]/gu, '')
    const isBored = now - typingSince > BORED_AFTER_MS || text.length > BORED_AFTER_CHARS
    const face: Face = isBored
      ? 'bored'
      : letters.length >= 8 && letters === letters.toLocaleUpperCase('tr')
        ? 'loud'
        : text.trimEnd().endsWith('?')
          ? 'curious'
          : 'typing'
    const lineStart = text.lastIndexOf('\n', box.cursor - 1) + 1
    const col = isBored ? 0 : box.cursor - lineStart

    let say: string | undefined
    if (wasAsleep) {
      say = line('wake')
    } else if (text.length - before.length > 40) {
      say = line('paste')
    } else if (before.length - text.length > 15) {
      say = line('erase')
    } else if (edits.length >= 16 && now - lastFastAt > 20_000) {
      lastFastAt = now
      say = line('fast')
    } else if (face !== cur.face) {
      say = line(face === 'bored' ? 'bored' : face === 'loud' ? 'loud' : face === 'curious' ? 'curious' : 'typing')
    }

    await show($, { face, col, game: '', walkMs: 0 }, say)
    restLater($, isBored ? REST_MS * 3 : REST_MS)

    return box
  })

  on('prompt.submit', async ($, e, next) => {
    rest?.cancel()
    sleep?.cancel()
    longWork?.cancel()
    still?.cancel()
    around?.cancel()
    gameEnd?.cancel()
    walkEnd?.cancel()
    typingSince = 0
    lastEditAt = 0
    lastActiveAt = Date.now()
    turnStartAt = Date.now()

    const before = levelOf(prefs.messages)
    await savePrefs($, { messages: prefs.messages + 1 })
    const after = levelOf(prefs.messages)
    const unlocked = Object.keys(GEAR_LEVEL).find(gear => GEAR_LEVEL[gear] === after)
    const say =
      after > before ? `seviye ${after}! ${unlocked === undefined ? '' : `${unlocked} açıldı`}`.trim() : line('think')

    await show($, { face: 'idle', col: 0, job: 'none', isWorking: true, isLong: false, game: '', walkMs: 0, look: cur.look === 'none' ? 'none' : 'me', gx: 0, gy: 0 }, say)
    longWork = $.clock.after(LONG_WORK_MS, () => {
      if (cur.isWorking) {
        void show($, { isLong: true }, line('long'))
      }
    })

    return next(e)
  })

  on('tool.call', async ($, e, next) => {
    const isMain = e.agentId === undefined
    if (isMain && cur.isWorking) {
      // Aracın girdileri olayın kendi alanlarında durur (Bash'te command, Read'de file_path).
      const job = jobOf(String(e.tool), e)
      if (job !== cur.job) {
        await show($, { job }, job === 'none' ? undefined : line(job))
      }
    }

    const result = await next(e)
    if (isMain && cur.isWorking && 'isError' in result && result.isError === true) {
      await show($, { face: 'oops' }, line('oops'))
      oopsEnd?.cancel()
      oopsEnd = $.clock.after(OOPS_MS, () => {
        if (cur.face === 'oops') void show($, { face: 'idle' })
      })
    }
    return result
  })

  on('session.state', async ($, e, next) => {
    const result = await next(e)
    const asks = e.status === 'waiting' && e.waitingFor !== undefined && e.waitingFor !== 'input needed'
    if (asks && cur.face !== 'waiting') {
      await show($, { face: 'waiting', game: '', walkMs: 0 }, line('waiting'))
    } else if (!asks && cur.face === 'waiting') {
      await show($, { face: 'idle' })
    }
    return result
  })

  on('session.compact', async ($, e, next) => {
    if (e.agentId !== undefined) return next(e)
    await show($, { face: 'squish' }, line('squish'))
    try {
      return await next(e)
    } finally {
      if (cur.face === 'squish') await show($, { face: 'idle' })
    }
  })

  on('turn.complete', async ($, e, next) => {
    if (e.agentId === undefined) {
      longWork?.cancel()
      oopsEnd?.cancel()
      const long = turnStartAt > 0 && Date.now() - turnStartAt >= PARTY_AFTER_MS
      turnStartAt = 0
      const face: Face = e.isAborted ? 'surprised' : e.reason === 'answer' ? (long ? 'party' : 'happy') : 'sad'
      const say = line(e.isAborted ? 'stop' : e.reason === 'answer' ? (long ? 'party' : 'done') : 'fail')
      await show($, { face, job: 'none', isWorking: false, isLong: false }, say)
      restLater($, face === 'party' ? 4200 : 2600)
      if ((face === 'happy' || face === 'party') && !prefs.isMuted && viewOn) {
        void $.audio.play({ asset: 'fx/bitti.wav' }, { gain: 0.35 }).catch(() => {})
      }
    }

    return next(e)
  })

  on('ui.render', { component: 'AbovePrompt' }, async ($, e, next) => {
    const p: Pet = { ...START, ...(await read($, pet)) }
    const settings = await read($, prefsAtom)
    const view = await read($, viewAtom)
    info = { ...NO_INFO, ...(await read($, infoAtom)) }

    if (e.props.hasSurvey || settings.isHidden || !view.isOn) {
      return next(e)
    }
    prefs = { ...DEFAULTS, ...settings }
    if (e.surface === 'desktop' && !helperStarted) {
      helperStarted = true
      startHelper($)
    }

    const isBusy = e.props.isWorking || p.isWorking
    const calm = p.face === 'idle' || p.face === 'asleep' || p.face === 'bored'
    let face: Face = isBusy && calm ? 'thinking' : p.face
    if (!isBusy && p.game !== '' && (p.face === 'idle' || p.face === 'asleep')) {
      face = p.game === 'uyu' ? 'asleep' : p.game === 'kutla' ? 'party' : 'play'
    }

    if (e.surface === 'desktop') {
      const { Box, Button, Svg } = $.ui.resolve(e)
      // Hep düz resim: etkileşimli çerçeve her bakış değişiminde baştan yüklenip
      // 1-3 kare boş kalıyordu (pır pır). Resimde yenisi gelene kadar eskisi durur.
      // Tıklama resmi saran düğmede; gıdıklama aşamaları tickle() ile.
      const alt = `Clawd: ${p.say}`

      return (
        <Box flexDirection="row" alignItems="flex-end">
          <Button key="clawd" plain label={alt} onPress={() => tickle($)}>
            <Svg source={svg(p, face, false)} alt={alt} width={W} height={H} />
          </Button>
        </Box>
      )
    }

    const { Box, Button, Text } = $.ui.resolve(e)

    return (
      <Box flexDirection="row" gap={1}>
        <Text color={COLORS[settings.color] ?? '#D97757'}>{TEXT_FACE[face]}</Text>
        <Button key="tickle" plain dimColor label={p.say === '' ? '…' : p.say} onPress={() => tickle($)} />
      </Box>
    )
  })
}

