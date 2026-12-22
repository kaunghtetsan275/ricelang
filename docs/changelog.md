# Changelog

GitHub releases mirror this changelog and link to the diffs:
<https://github.com/kaunghtetsan275/ricelang/releases>.

## 0.6.3 — Thai spoken syllable fix

- Thai spoken syllables: ไทย (and other ไ-C-ย words) counted 2; the ย is
  silent, so it now counts 1.

## 0.6.2 — Thai spoken syllables

- New: Thai spoken syllables. `tokenize(text, lang="th", form="spoken")` (and
  `ricelang tokenize --form spoken`) splits a hidden vowel's consonant off
  (สวัสดี → ส|วัส|ดี), and `spoken_thai(text)` gives each piece with its
  number of spoken syllables (แสดง counts 2). Spelling rules only, no model:
  on a lesson app's 140 hyphenated words it matches PyThaiNLP's neural
  `pronunciate` (130 each). The JS package gets `spokenThai`.

## 0.6.1 — Thai syllable fixes

- Thai syllables: fixed เคลม (was เค|ลม), มังสวิรัติ (was มังส|วิ|รัติ) and
  พาสปอร์ต (was พา|สปอร์ต). Clusters may follow a written pre-vowel, a
  silent consonant may come before the final (ปอร์ต), and Pali double finals
  and s+stop loan clusters lend their consonant to the neighbouring syllable.
  Han-solo test F1 0.979 → 0.981.

## 0.6.0 — Thai, Lao and Khmer syllables

- New: Thai, Lao and Khmer syllable splitting, `tokenize(text, lang="th" |
  "lo" | "km")` and `ricelang tokenize --lang th`. Lossless; see the
  tokenization guide for how it compares with PyThaiNLP, LaoNLP and
  khmer-nltk. Bundles `model/syllables_th.tsv` (PyThaiNLP syllable list and
  TNC frequencies, both CC0). The JS package gets the same splitters.
- Fixed a ruff error in the 0.5.1 tests that failed CI.
- Bumped `requires-python` from `>=3.10` to `>=3.11`.
- This clears 17 Dependabot alerts (1 high, 12 medium, 4 low) on filelock.
  The fix, filelock 4.2.1, requires Python 3.11+ and has no 3.10 backport.
- Python 3.10 has been EOL since October 2026.

## 0.5.1 — Syllable tokenizer fix

- Fixed `tokenize(form="syllable")` splitting off a final consonant written
  with dot below (U+1037) before asat (U+103A), the order Unicode recommends
  (UTN #11): `ကြည့်` was `['ကြ', 'ည့်']`, now `['ကြည့်']`. Applies to the
  `mm`, `mon` and `shan` patterns; the JS port has the same fix.

## 0.5.0 — Audit fixes and CI hardening

- Changed the Adlam / Fulani script-rule label from `ff` to ISO-639-3
  `ful`, keeping the public label contract consistent.
- Fixed demo metadata so detector label `mon` means Mongolian script while
  syllable-tokenizer `mon` still means Mon.
- Refreshed the `uv.lock` package version and added locked uv checks to CI.
- Added Ruff and JS package build/test coverage to CI.
- Corrected Latin short-text documentation and added regression tests for
  the audited behavior.

## 0.4.3 — Documentation site

- New mkdocs-material documentation site at
  <https://kaunghtetsan275.github.io/ricelang/>.
- Source under `docs/`. Deployed via GitHub Actions on push to master.
- No code or behavior changes.

## 0.4.2 — Drop Python 3.9

- Bumped `requires-python` from `>=3.9` to `>=3.10`.
- This clears 6 Dependabot alerts (2 high, 4 medium) on urllib3, pytest,
  requests, filelock that were pinned to vulnerable versions specifically
  for Python 3.9 (no patched versions backport to 3.9).
- Python 3.9 has been EOL since October 2025.

## 0.4.1 — Shan script-rule + demo redesign + CLI docs

- **Shan (`shn`) detected by Unicode-rule** instead of ML for short text.
  Density-based check on U+1075–U+108A plus three Shan-only codepoints
  (U+1022, U+1079, U+1084) that Zawgyi never uses.
- **Demo UI redesign**: minimal monospace (JetBrains Mono only). Sample
  picker collapsed from chip walls to a single optgroup'd `<select>` per
  section.
- **README**: added top-level CLI section that was missing since 0.3.1.

## 0.4.0 — Unicode-script-rule detector

- **Hierarchical detector**: Unicode-block rule runs first; the trained
  fastText classifier only fires for shared scripts (Latin + Myanmar block).
- **27 new monopoly-script labels** added with no training data: `kor`,
  `jpn`, `ell`, `heb`, `hye`, `kat`, `amh`, `sin`, `bod`, `chr`, `nqo`,
  `mon`, `vai`, `ful`, `mww`, `bax`, `lep`, `lif`, `saz`, `bug`, `jav`,
  `cjm`, `mni`, `nod`, `sat`, `khb`, `tdd`.
- **Out-of-scope text returns `None`** instead of a confidently-wrong label.
- 50+ supported labels total.

## 0.3.1 — CLI

- New `ricelang` console command. Thin argparse wrapper over the public
  Python API. See [CLI reference](cli.md).
- Supports stdin via `-` and `--json` output for all subcommands.

## 0.3.0 — Per-language BPE tokenizers

- 24 per-language BPE tokenizers + 1 multilingual (`multi`, 32k vocab)
  bundled.
- `tokenize(text, form="bpe", lang="<iso>")` selects the per-language
  model; `lang="multi"` (default) uses the multilingual one.
- Lazy-loaded — only the tokenizers you use hit memory.

## 0.2.x — Revamp from `pyidaungsu`

- Renamed from `pyidaungsu` → `ricelang` (PyPI + GitHub + import path).
- 25 trained labels (was 3): added 22 SE/South Asian languages with full
  ISO 639-3 codes throughout.
- Retrained detector on a 787k-example corpus (YouVersion Bible scrapes +
  Mon Wikipedia). 99.85% P@1.
- `uv`-native packaging via `pyproject.toml`. No more `setup.py`.
- FastAPI demo server under `demo/`.

See [Migrating from pyidaungsu](migration.md) for upgrade details.
