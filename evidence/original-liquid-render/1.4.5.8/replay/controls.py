#!/usr/bin/env python3
"""Negative controls derived from RenderReplay.lean:
NegControl.lean   - every liquid write removed (the terrain alone must not reproduce the caches);
FreshControl.lean - the second PrepareDraw of w_two_frames starts from empty caches instead of the previous call's."""
import os, re
HERE = os.path.dirname(os.path.abspath(__file__))
s = open(os.path.join(HERE, "RenderReplay.lean")).read()
neg = re.sub(r"(liquids|second) := #\[[^\]]*\]", r"\1 := #[]", s)
open(os.path.join(HERE, "NegControl.lean"), "w").write(neg)
assert " (previous := p)" in s
open(os.path.join(HERE, "FreshControl.lean"), "w").write(s.replace(" (previous := p)", ""))
print("NegControl.lean FreshControl.lean")
