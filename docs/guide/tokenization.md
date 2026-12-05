# Tokenization

ricelang exposes three tokenization modes via the same `tokenize()` function:

| `form` | Algorithm | Languages |
|---|---|---|
| `"syllable"` (default) | Regex-based syllable split; grammar + syllable list for Thai, Lao, Khmer | Burmese (`mm`), Karen (`karen`), Mon (`mon`), Shan (`shan`), Thai (`th`), Lao (`lo`), Khmer (`km`) |
| `"word"` | CRF word segmentation | Burmese only |
| `"bpe"` | Byte-pair encoding subwords | Per-language model (24 langs) + multilingual (`multi`) |

## Syllable (default)

Splits on regex rules that respect each language's consonant + virama
patterns. Cheap, fast, good for text statistics and downstream ML inputs.

```python
import ricelang as rl

rl.tokenize("Alan Turingကို Artificial Intelligence")
# ['Alan', 'Turing', 'ကို', 'Artificial', 'Intelligence']

rl.tokenize("ဖေဖေနဲ့မေမေ၏ကျေးဇူး")
# ['ဖေ', 'ဖေ', 'နဲ့', 'မေ', 'မေ', '၏', 'ကျေး', 'ဇူး']

rl.tokenize("လူၤစံယၤ အခီၣ်စ့ၣ်တကပၤ", lang="karen")
# ['လူၤ', 'စံ', 'ယၤ', 'အ', 'ခီၣ်', 'စ့ၣ်', 'တ', 'က', 'ပၤ']
```

### Thai, Lao and Khmer

```python
rl.tokenize("สวัสดีครับ ไป รพ. กัน", lang="th")
# ['สวัส', 'ดี', 'ครับ', 'ไป', 'รพ.', 'กัน']

rl.tokenize("ຫຍັງ? ມື້ນີ້ 10 ໂມງ", lang="lo")
# ['ຫຍັງ', '?', 'ມື້', 'ນີ້', '10', 'ໂມງ']

rl.tokenize("សេដ្ឋកិច្ចក្រៅប្រព័ន្ធ", lang="km")
# ['សេដ្ឋ', 'កិច្ច', 'ក្រៅ', 'ប្រ', 'ព័ន្ធ']
```

Each language has a grammar of valid syllables. At every position all valid
syllables are candidates, and a shortest-path search picks the split that
leaves nothing outside a syllable, then the one with the fewest syllables. So a
consonant goes where it makes the whole run valid (Lao ຄຳບອກ is ຄຳ|ບອກ, not
ຄຳບ|ອກ). Thai leaves vowels unwritten, so it also uses a bundled list of
10,322 syllables weighted by Thai National Corpus frequency (both from
PyThaiNLP, CC0).

- **Lossless.** Tokens join back to the input minus its whitespace. Digits
  (`1,500`, `088-888-8888`), Latin words (`iPhone15`), punctuation runs
  (`...`, `!!`) and emoji are their own tokens; ๆ, ฯ and ៗ are too.
- **Written syllables, not spoken ones.** Thai ตลาด (tà-làat) is one token,
  as in its spelling. Khmer and Lao are split the same way.
- Stretched words (มากกก, โว้ยย) stay whole, and Thai abbreviations keep their
  dot (รพ.).

How they compare, measured on 2026-12-05 with `scripts/eval_syllables.py`
(which downloads its test data):

| Language | Test | ricelang | Other tools |
|---|---|---|---|
| Thai | Han-solo test set (CC-BY-4.0), syllable F1 | **0.981** (Thai syllables only: **0.987**) | PyThaiNLP 5.4 `han_solo` 0.971 (trained on this set), `dict` 0.939, `ssg` 0.920 |
| Lao | 27,592 LaoNLP dictionary words | drops nothing; agrees with LaoNLP on 98.1% | LaoNLP 1.3.0 drops text from 338 words (`ເຄສ` → nothing, `ມື້ນີ້ 10 ໂມງ` loses `10`) and reads ເ-C-ລ-V as one syllable (ເຈລະຈາ) |
| Khmer | Royal Academy dictionary, syllable count of 37,347 words | **68.6%** | khmer-nltk 1.6 `seg_kcc` (character clusters) 21.6%; khmer-nltk has no syllable splitter |

The Khmer misses are mostly Pali and Sanskrit words with vowels that are
spoken but not written, which no spelling-based split can get.

## Word (Burmese only, CRF-based)

Segments Burmese into linguistic words using a trained CRF model
(`tokenizer.crfsuite`, ~1.4 MB). Slower than syllable but much closer to
what a human reader would produce.

```python
rl.tokenize("ဖေဖေနဲ့မေမေ၏ကျေးဇူးတရားမှာကြီးမားလှပေသည်", form="word")
# ['ဖေဖေ', 'နဲ့', 'မေမေ', '၏', 'ကျေးဇူးတရား', 'မှာ',
#  'ကြီးမား', 'လှ', 'ပေ', 'သည်']
```

## BPE subwords

Byte-pair encoding via [HuggingFace tokenizers](https://github.com/huggingface/tokenizers).
Useful as input to downstream LLM / embedding pipelines that expect subword
units.

Two flavors are bundled:

- **`multi`** (default): 32k-vocab tokenizer trained on the full corpus.
  Handles every supported script in one model. Best for code-switching or
  unknown-language input.
- **Per-language** (24 of them): 16k-vocab tokenizer trained on one
  language's corpus. Tighter splits on the target language at the cost of
  not handling other scripts well.

```python
# multilingual (default for form="bpe")
rl.tokenize("Pathian nih van", form="bpe")
# ['Pathian', 'nih', 'van']

# per-language Burmese
rl.tokenize("ဖေဖေနဲ့မေမေ၏ကျေးဇူး", form="bpe", lang="mya")
# ['ဖေ', 'ဖေ', 'နဲ့', 'မေ', 'မေ', '၏', 'ကျေးဇူး']

# per-language Thai
rl.tokenize("สวัสดีครับ ขอบคุณมากครับ", form="bpe", lang="tha")
```

### Available per-language BPE models

`mya`, `ksw`, `pwo`, `kvq`, `cnh`, `cfm`, `ctd`, `eky`, `shn`,
`eng`, `hin`, `khm`, `lao`, `msa`, `tam`, `tgl`, `tha`, `vie`, `zho`,
`ban`, `hnn`, `kac`, `mnw`, `sun`.

(No `zgi` BPE — Zawgyi text should be normalized to Unicode via
[`cvt2uni()`](conversion.md) before tokenizing.)

Unknown lang silently falls back to `multi`.

## Retraining BPEs

Both the per-language and multilingual BPEs can be retrained from your own
corpus — see [Training BPEs](../training/bpe.md).

## Choosing the right form

| Use case | Recommended |
|---|---|
| Quick word count / text statistics | `syllable` |
| Search index / phrase matching for Burmese | `word` |
| Feeding into an LLM / embedding model | `bpe` (multi or per-language) |
| Building a non-Burmese SE Asian word-level pipeline | `syllable` + custom rules |
