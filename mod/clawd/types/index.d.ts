export type Face =
  | 'idle'
  | 'typing'
  | 'curious'
  | 'loud'
  | 'bored'
  | 'asleep'
  | 'thinking'
  | 'happy'
  | 'sad'
  | 'surprised'
  | 'tickled'
  /** Senden onay ya da cevap bekliyor: el sallar, başında "!" yanar. */
  | 'waiting'
  /** Bir araç hata verdi: başından duman çıkar. */
  | 'oops'
  /** Uzun bir iş bitti: konfeti, parti şapkası. */
  | 'party'
  /** Bağlam sıkıştırılıyor: ezilir, oklar. */
  | 'squish'
  /** /clawd oyun ile başlatılan oyun (dans, müzik, kitap, resim). */
  | 'play'

/** Claude çalışırken elindeki iş. */
export type Job =
  | 'none'
  | 'read'
  | 'write'
  | 'run'
  | 'web'
  | 'art'
  | 'film'
  | 'search'
  | 'memory'
  | 'plan'
  | 'agent'
  | 'install'

/** Boşken gözler: fareye, etrafa ya da ekrandan sana bakar; none = yardımcı yok, gözler kendi gezinir. */
export type Look = 'none' | 'mouse' | 'around' | 'me'

export type Game = '' | 'dans' | 'müzik' | 'kitap' | 'resim' | 'uyu' | 'kutla'

export type Pet = {
  face: Face
  /** Yazarken imlecin satır içindeki sütunu; gözler onu izler. */
  col: number
  job: Job
  /** Baloncuktaki söz; `sayId` her yeni sözde artar. */
  say: string
  sayId: number
  isWorking: boolean
  isLong: boolean
  look: Look
  /** Bakış yönü: -1, 0, 1 (sol/sağ, yukarı/aşağı). */
  gx: number
  gy: number
  /** Şerit içindeki yeri (SVG pikseli) ve yürüyüşün süresi (0: durmuş). */
  x: number
  walkMs: number
  game: Game
}

export type Prefs = {
  name: string
  color: string
  gear: string
  isHidden: boolean
  isMuted: boolean
  /** "GG.AA" ya da boş. */
  birthday: string
  messages: number
  days: number
  lastDay: string
  /** Fare takibi kapalı mı (/clawd göz kapat). */
  isGazeOff: boolean
  /** /clawd göz ayar ile ölçülen yer: pencerenin alt ortasına göre CSS pikseli. */
  hasCal: boolean
  calDx: number
  calDy: number
}

/** Clawd masaüstü uygulamasının tepsi menüsünde seçilen görünüm. */
export type View = {
  /** false: kullanıcı "yalnızca masaüstü" seçti, mod gizlenir. */
  isOn: boolean
}

/** Yardımcının masaüstü Clawd dosyalarından okudukları. */
export type Info = {
  /** Proje aksesuarları: kafa, boyun, yuz, el, govde yuvaları. */
  aks: Record<string, string>
  /** Kullanım terlemesi: 0, 1, 2. */
  ter: number
  /** Dünün rozeti: bandaj, madalya ya da boş. */
  rozet: string
}

declare module 'claude-code' {
  interface PluginState {
    clawd: { pet: Pet; prefs: Prefs; view: View; info: Info }
  }
}
