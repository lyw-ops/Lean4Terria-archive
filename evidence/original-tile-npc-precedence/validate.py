"""Validate retained native outputs; never feed observations into gameplay inputs."""
import collections
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_text())
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    entries = read(ROOT / "batch-results.json")
    assert len(entries) == 12
    totals = collections.Counter()
    cases = {}
    index = []
    for entry in entries:
        assert entry["exitCode"] == 0
        run = Path(entry["run"])
        native = read(run / "native.json")
        events = [json.loads(line) for line in (run / "events.ndjson").open()]
        guard = read(run / "input-integrity.json")
        assert guard["before"] == guard["after"]
        assert events[-1]["kind"] == "finish"
        assert not any(e["kind"] == "legacyException" for e in events)
        assert native["sourceSha256"] == "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0"
        assert native["audioSupported"] is False
        rows = native["rows"]
        for row in rows:
            state = row.get("state", row.get("initial"))
            assert len(state["random"]["table"]) == 56
            assert len(state["buffType"]) == len(state["buffTime"]) == 44
            assert set(row["streams"]) == {"UpdatePlayers", "SpawnNPC", "UpdateNPCs", "UpdateDust", "UpdateTime"}
            assert all(len(rng["table"]) == 56 for rng in row["streams"].values())
        checks = [e for e in events if e["kind"] == "checkpoint"]
        updates = [r["state"] for r in rows if r["kind"] == "afterUpdate"]
        draws = [r["state"] for r in rows if r["kind"] == "afterDraw"]
        scenario = native["scenario"]
        assert len(updates) == sum(f["updates"] for f in scenario["frames"])
        assert len(draws) == len(scenario["frames"])
        assert len(checks) == 6 * len(updates) + 4 * len(draws)
        assert all(s["npcChatRelease"] == (not s["mouseRight"]) for s in draws)
        assert all(e["state"]["bubble"] == -1 for e in checks if e["stage"] == "afterBubbleReset")
        for e in checks:
            if e["stage"] == "afterHover" and e["state"]["mouseText"]:
                assert not e["state"]["cursorItemIconEnabled"]
        totals.update(cases=1, updates=len(updates), draws=len(draws), checkpoints=len(checks))
        totals.update(events= len(events))
        cases[entry["case"]] = dict(updates=updates, draws=draws, checks=checks)
        fields = ["updateNumber", "drawNumber", "frameX", "tileInteractionHappened", "tileInteractAttempted",
                  "releaseUseTile", "npcChatRelease", "bubble", "talkNPC", "cursorItemIconEnabled",
                  "cursorItemIconID", "noThrow", "mouseText"]
        index.append(dict(case=entry["case"], run=run.name, native="native.json", events="events.ndjson",
                          hashes={n: sha(run / n) for n in ["native.json", "events.ndjson", "scenario.json", "input-integrity.json"]},
                          scenario=scenario,
                          observations=[dict(kind=r["kind"], **{f:r.get("state",r.get("initial"))[f] for f in fields},
                                             outerCursor=r.get("state",r.get("initial"))["random"]["index"])
                                        for r in rows]))

    first = cases["first_overlap"]
    u, d = first["updates"], first["draws"]
    assert (u[0]["frameX"], u[0]["tileInteractionHappened"], u[0]["cursorItemIconEnabled"]) == (18, True, True)
    assert (d[1]["talkNPC"], d[1]["bubble"], d[1]["npcChatRelease"], d[1]["cursorItemIconEnabled"]) == (-1, 0, False, False)
    assert [s["tileInteractionHappened"] for s in u[:4]] == [True, True, True, False]
    assert d[-1]["talkNPC"] == 0 and d[-1]["random"]["index"] == 1
    prev = cases["previous_bubble"]["draws"]
    assert prev[0]["bubble"] == 0 and prev[1]["frameX"] == 0 and prev[1]["talkNPC"] == 0
    move = cases["held_move_into_npc"]["draws"]
    assert (move[1]["bubble"],move[1]["npcChatRelease"],move[2]["talkNPC"],move[2]["random"]["index"]) == (-1,False,-1,0)
    assert move[-1]["talkNPC"] == 0 and move[-1]["random"]["index"] == 1
    multi = cases["multiple_updates_one_draw"]
    assert [s["tileInteractionHappened"] for s in multi["updates"][:3]] == [True,True,False]
    assert multi["draws"][1]["tileInteractionHappened"] is False
    exit_case = cases["zero_update_hover_exit"]["draws"]
    assert all((s["updateNumber"],s["cursorItemIconEnabled"],s["cursorItemIconID"],s["tileInteractionHappened"]) == (1,False,148,True)
               for s in exit_case[1:4])
    talking = cases["already_talking"]["draws"]
    assert talking[0]["talkNPC"] == 0 and talking[0]["bubble"] == 0 and talking[0]["npcChatRelease"]
    assert talking[1]["frameX"] == 18 and talking[1]["tileInteractionHappened"]

    result = dict(status="pass", totals=dict(totals), sourceSha256=entries and read(Path(entries[0]["run"])/"native.json")["sourceSha256"],
                  scope="native observation consistency and semantic assertions; no production Lean parity claim",
                  cases=index)
    (ROOT / "results.json").write_text(json.dumps(result,indent=2)+"\n")
    (ROOT / "replay-inputs.json").write_text(json.dumps(dict(
        schema="tile-npc-precedence-phase-v1", sourceAssembly="Terraria.exe", sourceSha256=result["sourceSha256"],
        sourceWorld=".lake/forest-desktop-integration/mechanic-hurt/post-skeletron.wld",
        worldSha256="9e1c29f84ccee169f0d9830ea08216901150548384b710f468b41ba4478eb2b4",
        declaration=dict(playerIndex=1, playerPosition=[51934,9014], velocity=[0,0], camera=[50984,8495],
                         viewport=[1920,1080], outerRandomSeed=42, namedRandomSeed=42,
                         audioSupported=False, bestiaryPlaceholder=True, fullWorldPhases=True,
                         mouseInterface=False, ordinaryMouse=True, guideFrame=[0,0,40,56],
                         guideSlot="first active type22 from world; observed0", arena="timeline.py ARENA_TILES",
                         heldInputs="per frame plus optional updateRights in scenarios; no per-update oracle injection"),
        cases=[{k:e[k] for k in ["case","run","scenario","hashes"]} for e in index]),indent=2)+"\n")
    print(json.dumps(dict(status="pass",totals=dict(totals))))


if __name__ == "__main__":
    main()
