"""Replay Spawn and Update in the stock game after loading the complete WLD."""
import hashlib
import json
import sys
from pathlib import Path

from world_ref import sequences, build_stream, run_host

work, host, osx, world = map(Path, sys.argv[1:])
digest_before = hashlib.sha256(world.read_bytes()).hexdigest()
seqs = sequences()
s = build_stream(str(world.resolve()), [], seqs, False)
native, _, _ = run_host(str(host), str(osx), str(work), "trace_native", s.end())
repeat, _, _ = run_host(str(host), str(osx), str(work), "trace_native_repeat", s.end())
assert native == repeat
assert digest_before == hashlib.sha256(world.read_bytes()).hexdigest()
items = iter(s.decode(native))
tag, _ = next(items)
assert tag == "info"
tag, loaded = next(items)
assert tag == "world_after_load"
tag, before = next(items)
assert tag == "world_before_sequences"
out = []
count = 0
for seq in seqs:
    fresh, spawn = next(items), next(items)
    assert (fresh[0], spawn[0]) == ("fresh", "spawned")
    events = []
    for keys, ticks in seq["spec"]:
        for _ in range(ticks):
            tag, state = next(items)
            assert tag == "tick"
            events.append(dict(keys=keys, after=state))
            count += 1
    out.append(dict(id=seq["id"], spawned_state=spawn[1], events=events))
assert next(items, None) is None
work.joinpath("direct-reference.json").write_text(json.dumps({
    "evidence": "Native TerrariaServer program loaded the complete world in a scratch path.",
    "assembly_sha256": hashlib.sha256(
        host.joinpath("Probe.app/Contents/Resources/TerrariaServer.exe").read_bytes()).hexdigest(),
    "world_sha256": digest_before, "world_after_load": loaded, "world_before_sequences": before,
    "two_runs_byte_identical": True, "tick_count": count, "sequences": out
}, separators=(",", ":")) + "\n")
print(f"{len(out)} routes, {count} native ticks, two identical outputs")
