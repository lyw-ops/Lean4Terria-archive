"""Check native world fixtures and the duplicated dusk capture."""
from pathlib import Path
import argparse
import json
import sys

sys.dont_write_bytecode = True
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))
from capture_opening import PHASES, parse_world  # adds the private probe helpers
from placelib import draws_between

REST = ((3519, 201), (2102, 307))


def timing_rows(doc):
    table = doc["timeInitial"]
    cursor = 0
    for row in doc["frames"]:
        draws, cursor = draws_between(cursor, table, row["timeRng"])
        assert draws is not None, row["tick"]
        yield draws
        table = row["timeRng"]


def standing(row, slot):
    npc = row["residents"][slot]
    return (not row["clockBefore"]["dayTime"] and npc["ai"][0] == 0
            and not npc["sitting"] and npc["velocity"] == [0, 0]
            and any(tuple(check["here"]) == REST[slot] == tuple(check["rest"])
                    for check in row["restingSpotChecks"].get(str(slot), [])))


def verify(directory, phase):
    native = json.loads((directory / "native.json").read_bytes())
    rows = native["frames"]
    start, day, count = PHASES[phase]
    assert len(rows) == count
    fmt, wld, offsets = parse_world((directory / "seed42.wld").read_bytes())
    assert (wld["seedText"], wld["time"], wld["dayTime"], wld["moonPhase"]) == ("42", start, day, 0)
    assert native["fixture"]["offsets"] == {k: offsets[k] for k in ("time", "dayTime")}
    assert [row["tick"] for row in rows if row["clockBefore"]["dayTime"] != row["clockAfter"]["dayTime"]] == [33]
    edge = rows[32]
    assert (edge["clockBefore"]["time"], edge["clockBefore"]["dayTime"]) == (start + 32, day)
    assert (edge["clockAfter"]["time"], edge["clockAfter"]["dayTime"], edge["clockAfter"]["moonPhase"]) == (
        0, not day, 0 if day else 1)
    assert rows[33]["clockBefore"] == edge["clockAfter"]
    assert all(not any(row["activeBeyondTracked"].values()) for row in rows)
    assert all(row["npc"]["draws"] == sum(map(len, row["draws"].values())) for row in rows)
    assert all(not npc["sitting"] for row in rows for npc in row["residents"])
    assert list(timing_rows(native))[32] == (13 if day else 2)
    expected = ((36, 380), (366, 380)) if day else ((2, 33), (18, 33))
    for slot, (first, last) in enumerate(expected):
        assert [r["tick"] for r in rows if standing(r, slot)] == list(range(first, last + 1))
    digest = json.loads((directory / "input-integrity.json").read_bytes())
    assert digest["before"] == digest["after"]
    print(f"{phase}: {count} native frames, clock changes on frame 33; "
          f"{sum(row['npc']['draws'] for row in rows)} NPC-phase samples, rest windows {expected}")
    return wld, fmt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("dusk", "dawn", "dusk_repeat"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    sunset, sunset_fmt = verify(args.dusk, "dusk")
    sunrise, sunrise_fmt = verify(args.dawn, "dawn")
    assert sunset_fmt == sunrise_fmt
    assert dict(sunset, time=sunrise["time"], dayTime=sunrise["dayTime"]) == sunrise
    _, _, offsets = parse_world((args.dusk / "seed42.wld").read_bytes())
    start, end = offsets["time"], offsets["dayTime"] + 1
    dusk, dawn = ((path / "seed42.wld").read_bytes() for path in (args.dusk, args.dawn))
    assert (dusk[:start], dusk[end:]) == (dawn[:start], dawn[end:])
    for filename in ("seed42.wld", "native.json", "result.bin"):
        assert (args.dusk / filename).read_bytes() == (args.dusk_repeat / filename).read_bytes(), filename
    print("Independent dusk capture matched in the fixture world, decoded JSON and binary results.")


if __name__ == "__main__":
    main()
