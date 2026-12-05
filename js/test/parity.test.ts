// Parity check: JS tokenizer output must match the Python ricelang package.
// Expected values are produced by ricelang (python) and pasted here.
import { spokenThai, tokenize } from "../src/index.ts"
import assert from "node:assert"
import { readFileSync } from "node:fs"

const CASES: [string, "mm" | "karen" | "mon" | "shan", string[]][] = [
  ["မလုပ်တတ်ဘူး", "mm", ["မ", "လုပ်", "တတ်", "ဘူး"]],
  [" မင်္ဂလာပါ", "mm", ["မင်္ဂ", "လာ", "ပါ"]],
  ["Khatta မလုပ်တတ်ဘူး", "mm", ["Khatta", "မ", "လုပ်", "တတ်", "ဘူး"]],
  ["ကမ္ဘာ", "mm", ["ကမ္ဘာ"]],
  ["တၢ်မ့ၢ်တၢ်တီ", "karen", ["တၢ်", "မ့ၢ်", "တၢ်", "တီ"]],
  ["ဘာသာမန်", "mon", ["ဘာ", "သာ", "မန်"]],
  ["မႂ်ႇသုင်ၶႃႈ", "shan", ["မႂ်ႇ", "သုင်", "ၶႃႈ"]],
  // dot below (U+1037) before asat (U+103A), UTN #11 order
  ["ကြည့်", "mm", ["ကြည့်"]],
  ["မုန့်ဟင်းခါး", "mm", ["မုန့်", "ဟင်း", "ခါး"]],
  ["မထည့်ပါနဲ့", "mm", ["မ", "ထည့်", "ပါ", "နဲ့"]],
  // swapped order (asat then dot below) still works
  ["ကြည့်", "mm", ["ကြည့်"]],
  ["ကိစ္စ", "mm", ["ကိစ္စ"]],
  ["ကြည့်လောင့်", "mon", ["ကြည့်", "လောင့်"]],
  ["မင့်သုင်", "shan", ["မင့်", "သုင်"]],
]

let pass = 0
for (const [text, lang, expected] of CASES) {
  const got = tokenize(text, lang)
  assert.deepStrictEqual(got, expected, `tokenize(${JSON.stringify(text)}, ${lang})`)
  pass++
}
console.log(`parity ok: ${pass}/${CASES.length} cases match Python ricelang`)

// Thai, Lao, Khmer: fixtures written from the Python output by
// scripts/export_js_syllables.py.
const fixtures: [string, "th" | "lo" | "km" | "th-spoken", unknown[]][] = JSON.parse(
  readFileSync(new URL("./fixtures_th_lo_km.json", import.meta.url), "utf8"),
)
let fx = 0
for (const [text, lang, expected] of fixtures) {
  const got = lang === "th-spoken" ? spokenThai(text) : tokenize(text, lang)
  assert.deepStrictEqual(got, expected, `${lang} ${JSON.stringify(text)}`)
  fx++
}
console.log(`parity ok: ${fx}/${fixtures.length} Thai/Lao/Khmer (and Thai spoken) fixtures match Python ricelang`)
