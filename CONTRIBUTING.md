# Contributing

This dataset is structurally honest and substantively incomplete. The structure is solid; the substance needs canonical contribution from people who hold the system at depth.

## What needs canonical fill in v0

Each entry in `data/hexagrams.json` has these fields. Status of each:

| Field | Status |
|---|---|
| `id` | confident (1 to 64) |
| `line_count` | confident (always 6) |
| `frequencies` | confident (always `["shadow", "gift", "siddhi"]`) |
| `i_ching_number` | filled (equal to `id`; Gene Keys uses King Wen sequence) |
| `human_design_gate` | filled (equal to `id`; HD gates use the same 64-position King Wen numbering) |
| `i_ching_name_pinyin` | filled (toned pinyin romanization of the King Wen hexagram name; factual transliteration of ancient Chinese, public domain) |
| `name` | not accepted without Gene Keys Publishing's blessing (see below) |
| `codon` | filled (follows from the hexagram's lines, see below) |
| `amino_acid` | filled (standard genetic code translation of `codon`) |
| `programming_partner_id` | filled (line-inverted opposite, cross-checked against the published pair list, 2026-07-01) |
| `codon_ring_id` | filled (id in `data/codon-rings.json`) |

## Source guidance

- **Hexagram names (`name`).** This is the canonical Gene Keys name from Rudd's published material (e.g., "Beauty", "Unity", "Innocence"). Individually the words are ordinary English; the *curated list of 64* is plausibly Rudd's creative selection and therefore his IP. We don't accept PRs that fill `name` from a third-party transcription. The field stays null until Gene Keys Publishing communicates explicit permission to redistribute the list under CC0, or until a contributor produces a clearly-independent list with a different editorial justification. If you have a path to that permission, open an issue first.
- **Codon and amino acid mappings.** Each gate's amino acid is that of its codon ring (below), and `codon` encodes it under the standard genetic code ([NCBI translation table 1](https://www.ncbi.nlm.nih.gov/Taxonomy/Utils/wprintgc.cgi)). The codon itself follows from the hexagram's six lines ([King Wen trigram table](https://en.wikipedia.org/wiki/Hexagram_(I_Ching))): lines 1-2, 3-4 and 5-6 are codon positions 1 to 3, with yang yang A, yang yin C, yin yang G, yin yin T, lower line first. We found no published statement of this rule. It was derived: among every way of pairing the lines and assigning the bases, it is the only one that reproduces all 64 published amino acids. `examples/validate.py` enforces it.
- **I Ching number cross-reference.** The King Wen sequence is the standard. Note whether the Gene Keys numbering follows King Wen directly or applies a transformation; cite the source.
- **Human Design gate cross-reference.** Standard mapping is GK number equals HD gate number. Verify against Jovian Archive before committing.
- **Programming partner pairs.** 32 pairs across the 64 hexagrams. Defined in the Gene Keys 21-day Activation course material and in *The Codon Rings* (Rudd, 2018).
- **Codon rings.** 22 rings. Gate membership comes from Gene Keys Publishing's [codon ring page](https://genekeys.com/resource/codon-rings/) (retrieved 2026-12-24); its [overview](https://genekeys.com/codon-rings/) describes ring 9 (gate 12) as a ring within a ring, ring 8. Ring ids are this repo's own, ordered by lowest gate. Membership only: the 22 ring names are a curated list like the 64 key names, so `name` in `data/codon-rings.json` stays null on the same terms, and the text about each ring is Rudd's and stays out.

## PR conventions

- One PR per data category. Do not mix hexagram names and codon assignments in the same PR.
- Include the source citation in the PR description.
- Install dependencies with `pip install -r requirements.txt`, then run `python examples/validate.py` before submitting. Validation must pass; CI runs the same check on every PR.
- If a value is contested across sources, open an issue first and resolve the contention before submitting data.

## What does not belong in PRs

- Shadow, Gift, or Siddhi text descriptions. That is Rudd's IP.
- Personal birth-chart data. The repo is for the system; individual charts go elsewhere. This covers `app/` too: no real birth moment belongs in its code, fixtures, tests, or screenshots.
- Astrological computation code in `data/` or `examples/`. The dataset stays ephemeris-free; `examples/` takes positions from the caller. The one sanctioned computation surface is the client-side app under `app/`, which vendors its own ephemeris and never writes back into the dataset.

## Adding new data files

If you want to add a new structural file (a sequence, a transit cycle, an additional cross-reference), open an issue first describing:

- What the file holds
- The schema you propose
- Where the canonical source lives
- Why it belongs in this repo rather than a downstream one

Approved proposals become PRs that include both the data file and its schema.
