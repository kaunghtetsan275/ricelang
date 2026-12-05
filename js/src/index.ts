/**
 * ricelang — syllable tokenization for Burmese and Myanmar-script ethnic
 * languages (Karen, Mon, Shan), Thai, Lao and Khmer. A faithful port of the
 * syllable tokenizer from the `ricelang` Python package
 * (https://pypi.org/project/ricelang/).
 *
 * Only the regex syllable tokenizer is ported. The Python package's CRF word
 * segmentation, BPE, and fastText language detection require bundled models and
 * are out of scope here.
 */

import { spokenThai, syllablesKhmer, syllablesLao, syllablesThai } from "./syllable.ts"

export { spokenThai, syllablesKhmer, syllablesLao, syllablesThai }

export type Lang = "mm" | "karen" | "mon" | "shan" | "th" | "lo" | "km"

const GRAMMAR_LANGS: Record<string, (text: string) => string[]> = {
  th: syllablesThai, thai: syllablesThai, tha: syllablesThai,
  lo: syllablesLao, lao: syllablesLao,
  km: syllablesKhmer, khmer: syllablesKhmer, khm: syllablesKhmer,
}

// Consonant sets per language (verbatim from ricelang/tokenize.py).
const KAREN_CONSONANT = "ကခဂဃငစဆၡညတထဒနပဖဘမယရလဝသဟအဧၦ"
const SHAN_CONSONANT = "ၵၶငၸသၹၺတထၼပၽၾမယလဝရႁဢၷႀၻၿ"
const MON_CONSONANT = "ကခဂဃၚစဆဇၛညဋဌဍဎဏတထဒဓနပဖဗဘမယရလဝသဟဠၜအၝ"
const BURMESE_CONSONANT = "က-အ"
const OTHERS = "၀-၉၊။!-/:-@[-`{-~\\s."
const BURMESE_OTHERS = "ဣဤဥဦဧဩဪဿ၌၍၏၀-၉၊။!-/:-@[-`{-~\\s.,"

const VIRAMA = "္" // ္  (Myanmar sign virama / "stacker")
const ASAT = "်" // ်  (Myanmar sign asat)
const DOT_BELOW = "့" // ့  (Myanmar sign dot below); before asat in UTN #11 order

// (?<![VIRAMA])([consonant])(?![ASAT VIRAMA]|DOT_BELOW ASAT)  |  ([others])
const BURMESE_SYLLABLE_RE = new RegExp(
  `(?<![${VIRAMA}])([${BURMESE_CONSONANT}])(?![${ASAT}${VIRAMA}]|${DOT_BELOW}${ASAT})|([${BURMESE_OTHERS}])`,
  "gu",
)
const KAREN_SYLLABLE_RE = new RegExp(`([${KAREN_CONSONANT}])|([${OTHERS}])`, "gu")
const SHAN_SYLLABLE_RE = new RegExp(
  `([${SHAN_CONSONANT}])(?![${ASAT}${VIRAMA}]|${DOT_BELOW}${ASAT})|([${OTHERS}])`,
  "gu",
)
const MON_SYLLABLE_RE = new RegExp(
  `(?<![${VIRAMA}])([${MON_CONSONANT}])(?![${ASAT}${VIRAMA}]|${DOT_BELOW}${ASAT})|([${OTHERS}])`,
  "gu",
)

const LATIN_AFTER_BURMESE_RE = /(?<=[က-ၴ])([a-zA-Z0-9])/gu
const DIGIT_RUN_RE = /([0-9၀-၉])\s+([0-9၀-၉])\s*/gu
const DIGIT_PLUS_RE = /([0-9၀-၉])\s+(\+)/gu

const LANG_TO_RE: Record<"mm" | "karen" | "mon" | "shan", RegExp> = {
  mm: BURMESE_SYLLABLE_RE,
  karen: KAREN_SYLLABLE_RE,
  shan: SHAN_SYLLABLE_RE,
  mon: MON_SYLLABLE_RE,
}

/** Any Myanmar-script codepoint (main block + extended-A/B). */
const MYANMAR_RE = /[က-႟ꧠ-꧿ꩠ-ꩿ]/u

/** True if the text contains any Myanmar-family script character. */
export function hasMyanmar(text: string): boolean {
  return MYANMAR_RE.test(text)
}

/**
 * Split `text` into syllables. `lang`: "mm" (default), "karen", "mon",
 * "shan", "th", "lo" or "km" (also "thai", "lao", "khmer").
 * Latin runs and punctuation are kept as their own tokens (not split).
 * Thai, Lao and Khmer are lossless: tokens join back to the text minus its
 * whitespace.
 */
export function tokenize(text: string, lang: Lang | "thai" | "tha" | "lao" | "khmer" | "khm" = "mm"): string[] {
  const grammar = GRAMMAR_LANGS[lang]
  if (grammar) return grammar(text)
  const pattern = LANG_TO_RE[lang as keyof typeof LANG_TO_RE]
  if (!pattern) throw new Error(`unsupported lang: ${lang}`)
  let line = text.replace(pattern, " $1$2").trim()
  line = line.replace(LATIN_AFTER_BURMESE_RE, " $1")
  line = line.replace(DIGIT_RUN_RE, "$1$2 ")
  line = line.replace(DIGIT_PLUS_RE, "$1 $2 ")
  return line.split(/\s+/).filter(Boolean)
}

/** Alias of {@link tokenize}. */
export const syllables = tokenize
