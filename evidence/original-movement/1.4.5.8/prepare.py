import json
import sys

source = json.load(open(sys.argv[1]))
float_names = ("position", "velocity", "runAcceleration", "runSlowdown", "maxRunSpeed",
               "accRunSpeed", "maxFallSpeed", "gravity", "gravDir", "jumpSpeed",
               "gfxOffY", "stepSpeed")
other_names = ("direction", "releaseJump", "justJumped", "rocketRelease", "sliding",
               "slideDir", "jumpHeight", "jump", "fallStart", "dashDelay", "onWrongGround")

def snapshot(data):
    converted = {}
    for name in float_names:
        bits = data[name + "_bits"]
        converted[name] = [int(v, 16) for v in bits] if isinstance(bits, list) else int(bits, 16)
    converted.update({name: data.get(name, 0 if name == "dashDelay" else False) for name in other_names})
    converted.update(up=data.get("Collision.up"), down=data.get("Collision.down"),
                     stairFall=data["stairFall"], sloping=data.get("sloping"))
    return converted

def inputs(data):
    return {key: data.get("control" + key.capitalize(), False) for key in ("left", "right", "jump")}

def trace(case):
    controls = inputs(case["initial_state"])
    events = []
    for event in case["events"]:
        for key, value in event["inputs_set_before_call"].items():
            controls[key.removeprefix("control").lower()] = value
        events.append(dict(method=event["call"], controls=controls.copy(), after=snapshot(event["after"])))
    return dict(name=case["id"], layout=case["layout"], initial=snapshot(case["initial_state"]), events=events)

def world_trace(seq):
    events = []
    for event in seq["events"]:
        after = event["after"]
        if after["wet"] or after["lavaWet"] or after["honeyWet"] or after["shimmerWet"]:
            break
        controls = dict(zip(("left", "right", "jump"), (k in event["keys"] for k in "LRJ")))
        events.append(dict(method="Update", controls=controls, after=snapshot(after)))
    return dict(name=seq["id"], layout="", initial=snapshot(seq["spawned_state"]), events=events)

if "sequences" in source:
    cases = [world_trace(seq) for seq in source["sequences"]]
    print(f"{sum(len(case['events']) for case in cases)}/{source['tick_count']} native ticks in dry prefixes", file=sys.stderr)
    suite = dict(cases=cases, layouts={})
else:
    suite = dict(cases=[trace(case) for case in source["cases"]], layouts=source["layouts"])
json.dump(suite, sys.stdout, separators=(",", ":"))
