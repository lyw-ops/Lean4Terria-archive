#!/usr/bin/env python3
"""coverage.json (compare.py) -> COVERAGE.md: one row per captured scenario with the vanilla values it exercised."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
cov = json.load(open(os.path.join(HERE, "coverage.json")))
L = ["| scenario | frames | vanilla waterStyle | vanilla bgStyle | ActiveFountainColor | Lean |", "|---|---|---|---|---|---|"]
for c in cov:
    L.append("| `%s` | %d | %s | %s | %s | %s |" % (c["scenario"], c["frames"], ", ".join(map(str, c["water"])),
             ", ".join(map(str, c["bgStyles"])), ", ".join(map(str, c["fountain"])), "equal" if c["ok"] else "**differs**"))
L.append("")
L.append("%d scenarios, %d frames." % (len(cov), sum(c["frames"] for c in cov)))
open(os.path.join(HERE, "COVERAGE.md"), "w").write("\n".join(L) + "\n")
print("wrote COVERAGE.md")
