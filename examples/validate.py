"""Validate all data files against their schemas.

Run from the project root:
    python examples/validate.py

Requires: pip install jsonschema
"""
import json
import sys
from collections import Counter
from pathlib import Path

try:
    import jsonschema
except ImportError:
    print("jsonschema not installed. Run: pip install -r requirements.txt")
    sys.exit(2)

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "schemas"
DATA = ROOT / "data"

# Standard genetic code, NCBI translation table 1, codons in TCAG order.
CODONS = [a + b + c for a in "TCAG" for b in "TCAG" for c in "TCAG"]
TRANSLATE = dict(zip(CODONS, "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"))
AMINO_ACIDS = {
    "A": "Alanine", "C": "Cysteine", "D": "Aspartic acid", "E": "Glutamic acid",
    "F": "Phenylalanine", "G": "Glycine", "H": "Histidine", "I": "Isoleucine",
    "K": "Lysine", "L": "Leucine", "M": "Methionine", "N": "Asparagine", "P": "Proline",
    "Q": "Glutamine", "R": "Arginine", "S": "Serine", "T": "Threonine", "V": "Valine",
    "W": "Tryptophan", "Y": "Tyrosine", "*": "Stop",
}

# King Wen numbers by trigram pair (en.wikipedia.org/wiki/Hexagram_(I_Ching)): rows
# are the lower trigram, columns the upper, both in the TRIGRAMS order (heaven, lake,
# flame, thunder, wind, water, mountain, earth). Lines read bottom up, 1 is yang.
TRIGRAMS = ["111", "110", "101", "100", "011", "010", "001", "000"]
KING_WEN = [
    [1, 43, 14, 34, 9, 5, 26, 11],
    [10, 58, 38, 54, 61, 60, 41, 19],
    [13, 49, 30, 55, 37, 63, 22, 36],
    [25, 17, 21, 51, 42, 3, 27, 24],
    [44, 28, 50, 32, 57, 48, 18, 46],
    [6, 47, 64, 40, 59, 29, 4, 7],
    [33, 31, 56, 62, 53, 39, 52, 15],
    [12, 45, 35, 16, 20, 8, 23, 2],
]
LINES = {n: TRIGRAMS[low] + TRIGRAMS[up]
         for low, row in enumerate(KING_WEN) for up, n in enumerate(row)}
# Lines 1-2, 3-4 and 5-6 give codon positions 1, 2 and 3. This is the one rule,
# among every pairing and base assignment, that reproduces the published amino
# acid of all 64 gene keys.
BASES = {"11": "A", "10": "C", "01": "G", "00": "T"}

SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]


def unique_ids(items):
    dupes = [k for k, c in Counter(it["id"] for it in items).items() if c > 1]
    return f"duplicate ids: {sorted(dupes)}" if dupes else None


def codons_match_lines(hexagrams):
    bad = [h["id"] for h in hexagrams
           if h.get("codon") != "".join(BASES[LINES[h["id"]][i:i + 2]] for i in (0, 2, 4))]
    return f"codon does not follow from the hexagram's lines: {bad}" if bad else None


def amino_acids_match_codons(hexagrams):
    bad = [h["id"] for h in hexagrams
           if h.get("amino_acid") != AMINO_ACIDS.get(TRANSLATE.get(h.get("codon")))]
    return f"amino_acid is not the standard translation of codon: {bad}" if bad else None


def codon_rings_match(hexagrams):
    """hexagrams.json and codon-rings.json agree in both directions.

    Ring membership is transcribed from the publisher and codons are derived from
    line structure, so an amino acid that agrees on both sides is a real check.
    """
    with (DATA / "codon-rings.json").open() as f:
        rings = {r["id"]: r for r in json.load(f)["rings"]}
    if sorted(rings) != list(range(1, 23)):
        return "codon-rings.json ids are not 1..22"
    bad = []
    for h in hexagrams:
        home = [i for i, r in rings.items() if "within" not in r and h["id"] in r["gates"]]
        if home != [h.get("codon_ring_id")]:
            bad.append(f"gate {h['id']} codon_ring_id {h.get('codon_ring_id')}, listed in {home}")
    amino = {h["id"]: h.get("amino_acid") for h in hexagrams}
    for i, r in rings.items():
        if any(amino[g] != r["amino_acid"] for g in r["gates"]):
            bad.append(f"ring {i} is {r['amino_acid']}, its gates are not all that")
        if "within" in r and not set(r["gates"]) <= set(rings[r["within"]]["gates"]):
            bad.append(f"ring {i} is not inside ring {r['within']}")
    outer = [r["amino_acid"] for r in rings.values() if "within" not in r]
    if sorted(outer) != sorted(AMINO_ACIDS.values()):
        bad.append("outer rings are not one per amino acid and stop")
    return "; ".join(bad[:5]) if bad else None


def sphere_count_matches(seq):
    declared, actual = seq["sphere_count"], len(seq["spheres"])
    if declared != actual:
        return f"sphere_count {declared} != len(spheres) {actual}"
    return None


def unique_sphere_positions(seq):
    dupes = [p for p, c in Counter(s["position"] for s in seq["spheres"]).items() if c > 1]
    return f"duplicate sphere positions: {sorted(dupes)}" if dupes else None


def gate_partition(doc):
    seen = Counter(g for c in doc["centers"] for g in c["gates"])
    missing = sorted(set(range(1, 65)) - set(seen))
    dupes = sorted(g for g, n in seen.items() if n > 1)
    if missing or dupes:
        return f"gate partition broken: missing {missing}, duplicated {dupes}"
    return None


def channel_consistency(doc):
    gate_center = {g: c["name"] for c in doc["centers"] for g in c["gates"]}
    problems = []
    seen_pairs = Counter(tuple(sorted(ch["gates"])) for ch in doc["channels"])
    dupes = sorted(p for p, n in seen_pairs.items() if n > 1)
    if dupes:
        problems.append(f"duplicate channel pairs: {dupes}")
    for ch in doc["channels"]:
        a, b = ch["gates"]
        if ch["id"] != f"{min(a, b)}-{max(a, b)}":
            problems.append(f"channel id {ch['id']} != low-high of gates {a},{b}")
        if {gate_center[a], gate_center[b]} != set(ch["centers"]):
            problems.append(f"channel {ch['id']} centers {ch['centers']} != gate membership")
    return "; ".join(problems) if problems else None


def gate_wheel_partition(doc):
    seen = Counter(g["gate"] for g in doc["gates"])
    missing = sorted(set(range(1, 65)) - set(seen))
    dupes = sorted(g for g, n in seen.items() if n > 1)
    if missing or dupes:
        return f"gate partition broken: missing {missing}, duplicated {dupes}"
    return None


def gate_wheel_arcs(doc):
    step = doc["anchor"]["degreesPerGate"]
    start = doc["anchor"]["startLongitude"]
    gates = sorted(doc["gates"], key=lambda g: g["wheelPosition"])
    problems = []
    positions = [g["wheelPosition"] for g in gates]
    if positions != list(range(64)):
        problems.append(f"wheelPosition not 0..63 in order: {positions[:5]}...")
    for i, g in enumerate(gates):
        expect_start = round((start + i * step) % 360, 3)
        if abs(g["startLongitude"] - expect_start) > 1e-6:
            problems.append(f"gate {g['gate']} startLongitude {g['startLongitude']} != anchor math {expect_start}")
        expect_end = round((g["startLongitude"] + step) % 360, 3)
        if abs(g["endLongitude"] - expect_end) > 1e-6:
            problems.append(f"gate {g['gate']} endLongitude {g['endLongitude']} != start+{step}")
        nxt = gates[(i + 1) % 64]
        if abs(g["endLongitude"] - nxt["startLongitude"]) > 1e-6:
            problems.append(f"gate {g['gate']} arc not contiguous with next")
        sign_idx = int((g["startLongitude"] % 360) // 30)
        expect_sign = SIGNS[sign_idx]
        expect_deg = round(g["startLongitude"] % 30, 3)
        if g["sign"] != expect_sign or abs(g["signDegree"] - expect_deg) > 1e-6:
            problems.append(f"gate {g['gate']} sign {g['sign']} {g['signDegree']} != {expect_sign} {expect_deg}")
    return "; ".join(problems[:5]) if problems else None


def gate_wheel_joins_hexagrams(doc):
    with (DATA / "hexagrams.json").open() as f:
        hex_ids = {h["id"] for h in json.load(f)}
    orphans = sorted(g["gate"] for g in doc["gates"] if g["gate"] not in hex_ids)
    return f"gates with no hexagram row: {orphans}" if orphans else None


def gate_wheel_partners_opposite(doc):
    """The wheel's geometry and the hexagram pairing state the same fact.

    A gate's programming partner (hexagrams.json, the line-inverted hexagram,
    cross-checked against the published pair list) sits exactly opposite it on
    the wheel, 32 positions away, 180 degrees of ecliptic longitude. Two
    independent files, one from hexagram structure and one from zodiac
    geometry, agreeing on all 64 pairings is a strong join check, and it means
    the opposition relation in transit work IS the programming-partner axis.
    Skipped quietly for any gate whose partner field is still null.
    """
    with (DATA / "hexagrams.json").open() as f:
        partner = {h["id"]: h.get("programming_partner_id") for h in json.load(f)}
    order = [g["gate"] for g in sorted(doc["gates"], key=lambda g: g["wheelPosition"])]
    idx = {g: i for i, g in enumerate(order)}
    bad = [(g, order[(idx[g] + 32) % 64], partner[g])
           for g in order
           if partner.get(g) is not None and partner[g] != order[(idx[g] + 32) % 64]]
    if bad:
        return ("programming partner != wheel opposite: " +
                ", ".join(f"gate {g} opposite {o} partner {p}" for g, o, p in bad[:5]))
    return None


def validate_array(data_path, schema_path, invariants=()):
    with data_path.open() as f:
        data = json.load(f)
    with schema_path.open() as f:
        schema = json.load(f)

    if not isinstance(data, list):
        print(f"  FAIL {data_path.name}: expected JSON array")
        return False

    errors = []
    for i, item in enumerate(data):
        try:
            jsonschema.validate(item, schema)
        except jsonschema.ValidationError as e:
            errors.append((i, e.message))

    if errors:
        print(f"  FAIL {data_path.name}: {len(errors)} schema error(s)")
        for i, msg in errors[:5]:
            print(f"    [{i}] {msg}")
        if len(errors) > 5:
            print(f"    ... and {len(errors) - 5} more")
        return False

    for inv in invariants:
        msg = inv(data)
        if msg:
            print(f"  FAIL {data_path.name}: {msg}")
            return False

    print(f"  OK   {data_path.name} ({len(data)} entries)")
    return True


def validate_object(data_path, schema_path, invariants=()):
    with data_path.open() as f:
        data = json.load(f)
    with schema_path.open() as f:
        schema = json.load(f)

    try:
        jsonschema.validate(data, schema)
    except jsonschema.ValidationError as e:
        print(f"  FAIL {data_path.name}: {e.message}")
        return False

    for inv in invariants:
        msg = inv(data)
        if msg:
            print(f"  FAIL {data_path.name}: {msg}")
            return False

    print(f"  OK   {data_path.name}")
    return True


def main():
    array_targets = [
        (
            DATA / "hexagrams.json",
            SCHEMAS / "hexagram.schema.json",
            [unique_ids, codons_match_lines, amino_acids_match_codons, codon_rings_match],
        ),
    ]
    object_targets = [
        (
            seq_path,
            SCHEMAS / "sequence.schema.json",
            [sphere_count_matches, unique_sphere_positions],
        )
        for seq_path in sorted((DATA / "sequences").glob("*.json"))
    ]
    object_targets.append(
        (
            DATA / "human-design.json",
            SCHEMAS / "human-design.schema.json",
            [gate_partition, channel_consistency],
        )
    )
    object_targets.append(
        (
            DATA / "gate-wheel.json",
            SCHEMAS / "gate-wheel.schema.json",
            [gate_wheel_partition, gate_wheel_arcs, gate_wheel_joins_hexagrams,
             gate_wheel_partners_opposite],
        )
    )
    # its cross-checks against the gates run as hexagrams.json invariants
    object_targets.append((DATA / "codon-rings.json", SCHEMAS / "codon-rings.schema.json", []))
    results = [validate_array(d, s, inv) for d, s, inv in array_targets]
    results += [validate_object(d, s, inv) for d, s, inv in object_targets]
    sys.exit(0 if all(results) else 1)


if __name__ == "__main__":
    main()
