"""Call the original client animation methods and compare their state to Renderer.update."""
import os
import subprocess
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
repo = here.parents[3]
probe = here.parent / "probe"
sys.path.insert(0, str(probe))
os.chdir(probe)
from wflib import CStream, setup_native, run_named, frames, stash, new_manager, SL_WM, TS, staticsetslot

s = CStream()
setup_native(s, [], 2040, 296)
new_manager(s)
# DoUpdate_AnimateWaterfalls uses Main.instance.waterfallManager.
# The private host constructor's existing manager is sufficient for color clocks.
for f, k, v in (("mouseTextColor", "u8", 0), ("mouseTextColorChange", "i32", 1),
                ("DiscoR", "i32", 255), ("DiscoG", "i32", 0), ("DiscoB", "i32", 0)):
    s.setf("Main", f, k, v)
fields = (("mouseTextColor", "u8"), ("mouseTextColorChange", "i32"),
          ("DiscoR", "i32"), ("DiscoG", "i32"), ("DiscoB", "i32"))
count = 520
for i in range(count):
    s.callm2(f"{i}.cursor", "static", "DoUpdate_AnimateCursorColors", [], static_type="Terraria.Main")
    s.callm2(f"{i}.disco", "maininst", "DoUpdate_AnimateDiscoRGB", [])
    for f, k in fields:
        s.getf(f"{i}.{f}", "Main", f, k)
got, log = run_named("wf_production_color_clock", s)
got = dict(got)
expected = [" ".join(str(got[f"{i}.{f}"]) for f, _ in fields) for i in range(count)]
source = here / "ColorClock.lean"
source.write_text(f"""import Lean4Terria.OriginalDesktopWaterfall

open Lean4Terria.OriginalDesktopWaterfall

def main : IO Unit := do
  let mut renderer : Renderer := {{}}
  for _ in [:{count}] do
    renderer := renderer.update
    IO.println s!"{{renderer.mouseTextColor}} {{renderer.mouseTextStep}} {{renderer.disco[0]!}} {{renderer.disco[1]!}} {{renderer.disco[2]!}}"
""")
actual = subprocess.check_output(["lake", "env", "lean", "--run", str(source)], cwd=repo, text=True).splitlines()
for i, (a,e) in enumerate(zip(actual,expected,strict=True)):
    assert a == e, (i, a, e)
print(f"{count * len(fields)}/{count * len(fields)} original disco and cursor clock fields across {count} updates")
