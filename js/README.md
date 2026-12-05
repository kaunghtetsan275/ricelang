# ricelang

**Syllable tokenization** for Burmese and Myanmar-script ethnic languages —
**Karen, Mon, Shan** — and **Thai, Lao, Khmer**. A faithful JS/TS port of the
syllable tokenizer in the [`ricelang`](https://pypi.org/project/ricelang/)
Python package.

Zero dependencies. Output matches the Python package token-for-token. The
Thai syllable list makes the bundle about 340 KB.

```bash
npm install ricelang
```

```ts
import { tokenize, syllables, hasMyanmar } from "ricelang"

tokenize("မလုပ်တတ်ဘူး")            // ["မ", "လုပ်", "တတ်", "ဘူး"]
tokenize("Khatta မလုပ်တတ်ဘူး")     // ["Khatta", "မ", "လုပ်", "တတ်", "ဘူး"]
tokenize("တၢ်မ့ၢ်တၢ်တီ", "karen")  // ["တၢ်", "မ့ၢ်", "တၢ်", "တီ"]
tokenize("မႂ်ႇသုင်ၶႃႈ", "shan")    // ["မႂ်ႇ", "သုင်", "ၶႃႈ"]
tokenize("สวัสดีครับ", "th")        // ["สวัส", "ดี", "ครับ"]
tokenize("ສະບາຍດີ, ເຈົ້າ", "lo")    // ["ສະ", "ບາຍ", "ດີ", ",", "ເຈົ້າ"]
tokenize("សួស្តី សប្បាយទេ?", "km")  // ["សួ", "ស្តី", "ស", "ប្បាយ", "ទេ", "?"]

hasMyanmar("Khatta မလုပ်")          // true
```

## API

### `tokenize(text, lang?)` → `string[]`
Split into syllables. `lang` is one of `"mm"` (Burmese, default), `"karen"`,
`"mon"`, `"shan"`, `"th"`, `"lo"`, `"km"` (also `"thai"`, `"lao"`,
`"khmer"`). Latin runs, digits and punctuation are kept as their own tokens.
Thai, Lao and Khmer never drop text. `syllables` is an alias;
`syllablesThai`, `syllablesLao` and `syllablesKhmer` are exported too.

### `spokenThai(text)` → `[string, number][]`
Thai spoken syllables as written pieces with the number of spoken syllables
each holds: `spokenThai("สวัสดี")` → `[["ส", 1], ["วัส", 1], ["ดี", 1]]`,
`spokenThai("แสดง")` → `[["แสดง", 2]]`.

### `hasMyanmar(text)` → `boolean`
True if the text contains any Myanmar-family script character (main block +
Extended-A/B).

## Scope

Only the **regex syllable tokenizer** is ported. The Python package's CRF word
segmentation, BPE subwords, and fastText language detection rely on bundled
models and are not included here.

## License

MIT
