/**
 * Thai, Lao and Khmer syllable splitting: a port of ricelang/syllable.py.
 * The grammars and Thai syllable costs come from ./grammar.ts, generated
 * from the Python package by scripts/export_js_syllables.py.
 *
 * Lossless: tokens join back to the input minus its whitespace.
 */

import * as G from "./grammar.ts"

type Valid = { test: (s: string) => boolean; cost: number | ((s: string) => number); endOnly: boolean }

const DIGITS = "0-9\\u0E50-\\u0E59\\u0ED0-\\u0ED9\\u17E0-\\u17E9"
const LATIN = "A-Za-z\\u00C0-\\u024F"
const MOD = "[\\uFE0E\\uFE0F\\u{1F3FB}-\\u{1F3FF}]*"
const OTHER = new RegExp(
  "\\s+" +
    `|[${LATIN}0-9]*[${LATIN}][${LATIN}0-9]*(?:[-'\\u2019][${LATIN}0-9]+)*` +
    `|[${DIGITS}]+(?:[.,:/\\-][${DIGITS}]+)*` +
    "|([^\\p{L}\\p{N}_\\s])\\1+" + // Python's [^\w\s] is Unicode-aware; this matches it
    `|.${MOD}(?:\\u200D.${MOD})*`,
  "uy",
)

const SYLLABLE_ATTACH = 20
const ALONE = 100
const REPEAT = 0.6

function anchored(src: string): RegExp {
  return new RegExp(`^(?:${src})$`, "u")
}

function splitRun(
  run: string,
  valid: Valid[],
  maxlen: number,
  attach: RegExp,
  penalty?: (run: string, i: number, j: number) => number,
): string[] {
  const n = run.length
  const best = new Array<number>(n + 1).fill(Infinity)
  const back: [number, string][] = new Array(n + 1).fill([0, ""])
  best[0] = 0
  for (let i = 0; i < n; i++) {
    if (best[i] === Infinity) continue
    for (let j = i + 1; j <= Math.min(n, i + maxlen); j++) {
      const piece = run.slice(i, j)
      for (const v of valid) {
        if (v.endOnly && j !== n) continue
        if (v.test(piece)) {
          let c = best[i] + (typeof v.cost === "function" ? v.cost(piece) : v.cost)
          if (penalty) c += penalty(run, i, j)
          if (c < best[j]) {
            best[j] = c
            back[j] = [i, "syl"]
          }
          break
        }
      }
    }
    let kind: string, c: number
    if (i > 0 && run[i] === run[i - 1] && !/[0-9]/.test(run[i])) {
      kind = "attach"
      c = best[i] + REPEAT
    } else if (i > 0 && attach.test(run[i])) {
      kind = "attach"
      c = best[i] + SYLLABLE_ATTACH
    } else {
      kind = "alone"
      c = best[i] + ALONE
    }
    if (c < best[i + 1]) {
      best[i + 1] = c
      back[i + 1] = [i, kind]
    }
  }
  const pieces: [string, string][] = []
  for (let j = n; j > 0; ) {
    const [i, kind] = back[j]
    pieces.push([run.slice(i, j), kind])
    j = i
  }
  const out: string[] = []
  for (const [piece, kind] of pieces.reverse()) {
    if (kind === "attach" && out.length) out[out.length - 1] += piece
    else out.push(piece)
  }
  return out
}

type Tok = [string, number, boolean] // token, start, is script text

function scan(
  text: string,
  script: string,
  valid: Valid[],
  maxlen: number,
  attach: RegExp,
  penalty?: (run: string, i: number, j: number) => number,
  post?: (toks: Tok[]) => Tok[],
): string[] {
  const runRe = new RegExp(`[${script}]+`, "uy")
  let out: Tok[] = []
  let i = 0
  while (i < text.length) {
    runRe.lastIndex = i
    const m = runRe.exec(text)
    if (m) {
      let k = i
      for (const tok of splitRun(m[0], valid, maxlen, attach, penalty)) {
        out.push([tok, k, true])
        k += tok.length
      }
      i += m[0].length
      continue
    }
    OTHER.lastIndex = i
    const o = OTHER.exec(text)!
    if (o[0].trim()) out.push([o[0], i, false])
    i += o[0].length
  }
  out = mergeStretched(out)
  if (post) out = post(out)
  return out.map((t) => t[0])
}

function adjacent(prev: Tok, start: number): boolean {
  return prev[2] && prev[1] + prev[0].length === start
}

function mergeStretched(toks: Tok[]): Tok[] {
  const res: Tok[] = []
  for (const [tok, start, script] of toks) {
    const prev = res[res.length - 1]
    if (script && prev && adjacent(prev, start) && new Set(tok).size === 1 && prev[0].endsWith(tok[0])) {
      res[res.length - 1] = [prev[0] + tok, prev[1], true]
    } else res.push([tok, start, script])
  }
  return res
}

// ---------------------------------------------------------------- Lao

const LO_VALID: Valid[] = G.LO_VALID.map(([src, cost]) => {
  const re = anchored(src)
  return { test: (s) => re.test(s), cost, endOnly: false }
})
const LO_ATTACH = new RegExp(`[${G.LO_SCRIPT}]`, "u")

/** Split Lao text into syllables: `ສະບາຍດີ` → `["ສະ", "ບາຍ", "ດີ"]`. */
export function syllablesLao(text: string): string[] {
  return scan(text, G.LO_SCRIPT, LO_VALID, 9, LO_ATTACH)
}

// ---------------------------------------------------------------- Khmer

const KM_VALID: Valid[] = G.KM_VALID.map(([src, cost, endOnly]) => {
  const re = anchored(src)
  return { test: (s) => re.test(s), cost, endOnly }
})
const KM_ATTACH = new RegExp(`[${G.KM_SCRIPT}]`, "u")

function kmPenalty(run: string, i: number, j: number): number {
  if (j + 1 < run.length && run[j + 1] === "្" && run[j - 1] >= "ក" && run[j - 1] <= "អ" && j - 1 > i) {
    const c1 = run[j]
    const c2 = j + 2 < run.length ? run[j + 2] : ""
    if (G.KM_NASAL.includes(c1) || c1 === c2) return 1.5
  }
  return 0
}

/** Split Khmer text into syllables: `សប្បាយ` → `["ស", "ប្បាយ"]`. */
export function syllablesKhmer(text: string): string[] {
  return scan(text, G.KM_SCRIPT, KM_VALID, 12, KM_ATTACH, kmPenalty)
}

// ---------------------------------------------------------------- Thai

let thValid: Valid[] | null = null

function thaiValid(): Valid[] {
  if (!thValid) {
    const cost = new Map<string, number>()
    for (const line of G.TH_SYLLABLES.split("\n")) {
      const tab = line.indexOf("\t")
      cost.set(line.slice(0, tab), Number(line.slice(tab + 1)))
    }
    const grammar = anchored(G.TH_GRAMMAR)
    thValid = [
      { test: (s) => cost.has(s), cost: (s) => cost.get(s)!, endOnly: false },
      { test: (s) => grammar.test(s), cost: G.TH_GRAMMAR_COST, endOnly: false },
    ]
  }
  return thValid
}

const TH_ATTACH = new RegExp(`[${G.TH_SCRIPT}]`, "u")
const TH_S_CLUSTER = new RegExp(`^(?:${G.TH_S_CLUSTER})`, "u")

function thPenalty(run: string, i: number, _j: number): number {
  return i > 0 && TH_S_CLUSTER.test(run.slice(i)) ? G.TH_S_COST : 0
}
const TH_ABBREV = anchored(G.TH_ABBREV)

function thaiPost(toks: Tok[]): Tok[] {
  const res: Tok[] = []
  for (const [tok, start, script] of toks) {
    const prev = res[res.length - 1]
    if (tok === "." && prev && adjacent(prev, start) && TH_ABBREV.test(prev[0])) {
      res[res.length - 1] = [prev[0] + tok, prev[1], true]
    } else res.push([tok, start, script])
  }
  return res
}

/** Split Thai text into written syllables: `สวัสดี` → `["สวัส", "ดี"]`. */
export function syllablesThai(text: string): string[] {
  return scan(text, G.TH_SCRIPT, thaiValid(), 12, TH_ATTACH, thPenalty, thaiPost)
}

// ---------------------------------------------------------------- Thai, spoken
// See ricelang/syllable.py for the hidden-vowel rule and its limits.

const TH_CLUSTER = anchored(G.TH_CLUSTER)
const TH_GRAMMAR = anchored(G.TH_GRAMMAR)
const TH_SILENT = new RegExp(G.TH_SILENT, "gu")
const TH_CONS = /^[ก-ฮ]$/u

function thHidden(c1: string, c2: string, rest: string, pre = false): boolean {
  if (!TH_CONS.test(c2) || "อฤฦ".includes(c2) || TH_CLUSTER.test(c1 + c2)) return false
  const heard = rest.replace(TH_SILENT, "")
  const k = heard.indexOf(c2)
  const tail = k >= 0 ? heard.slice(k + 1) : ""
  if ((!tail && !(pre && "ใไ".includes(rest[0]) && c2 !== "ย")) || (tail.startsWith("ร") && c2 === "ร")) return false
  if (c2 === "ว" && TH_CONS.test(tail)) return false
  return TH_GRAMMAR.test(rest)
}

function thSpoken(syl: string): [string, number][] {
  if (syl.length > 2 && TH_CONS.test(syl[0])) {
    const c1 = syl[0]
    const rest = syl.slice(1)
    const hidden =
      G.TH_PRE.includes(rest[0]) && rest.length > 1
        ? TH_GRAMMAR.test(rest) && !TH_CLUSTER.test(c1 + rest[1])
        : thHidden(c1, rest[0], rest)
    if (hidden) return [[c1, 1] as [string, number]].concat(thSpoken(rest))
  }
  if (syl.length > 2 && G.TH_PRE.includes(syl[0]) && TH_CONS.test(syl[1])) {
    if (thHidden(syl[1], syl[2], syl[0] + syl.slice(2), true)) return [[syl, 2]]
  }
  return [[syl, 1]]
}

/**
 * Split Thai text into spoken syllables, as written pieces with the number of
 * spoken syllables each holds: `สวัสดี` → `[["ส", 1], ["วัส", 1], ["ดี", 1]]`;
 * `แสดง` → `[["แสดง", 2]]`. ๆ counts like the syllable before it; other
 * non-Thai tokens count 0.
 */
export function spokenThai(text: string): [string, number][] {
  const out: [string, number][] = []
  let prev = 0
  for (const tok of syllablesThai(text)) {
    if (tok.endsWith(".") && TH_ABBREV.test(tok.slice(0, -1))) {
      const pieces: [string, number][] = [...tok.slice(0, -2)].map((c) => [c, 1])
      pieces.push([tok.slice(-2), 1])
      prev = pieces.length
      out.push(...pieces)
    } else if (/^[ก-ฮ]/u.test(tok) || G.TH_PRE.includes(tok[0])) {
      const pieces = thSpoken(tok)
      prev = pieces.reduce((a, [, n]) => a + n, 0)
      out.push(...pieces)
    } else if (tok === "ๆ") out.push([tok, prev])
    else {
      out.push([tok, 0])
      prev = 0
    }
  }
  return out
}
