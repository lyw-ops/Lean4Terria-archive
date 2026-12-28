#!/usr/bin/env bash
# Negative controls for the icon paths: mutated copies of OriginalItemIcon.lean / the layout's itemIcon, each built
# privately and replayed with replay/Icons.lean; every one must report differences. -> negative-control-icons.txt
set -uo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
repo="$(cd "$here/../../../.." && pwd)"
APP="${TERRARIA_APP:-$HOME/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app}"
mkdir -p "$here/mutant-icons"; : > "$here/negative-control-icons.txt"
run() {
  name=$1; var=$2; file=$3; from=$4; to=$5
  d="$here/mutant-icons/$name"; mkdir -p "$d"
  python3 -I - "$repo/$file" "$d/src.lean" "$from" "$to" <<'PY'
import sys
s = open(sys.argv[1]).read(); a, b = sys.argv[3], sys.argv[4]
assert s.count(a) == 1, a
open(sys.argv[2], "w").write(s.replace(a, b))
PY
  diff -u "$repo/$file" "$d/src.lean" > "$d/mutation.diff"
  env "$var=$d/src.lean" "$here/build.sh" "$d/build" > "$d/build.log" 2>&1 || { echo "$name: build failed" >> "$here/negative-control-icons.txt"; return; }
  ( cd "$repo"; LEAN_PATH="$d/build/lib:$(lake env printenv LEAN_PATH)" lean --run "$here/replay/Icons.lean" \
      "$APP/Contents/Resources/Terraria.exe" "$here/cases" "$here/cases/grid/fonts" > "$d/results.txt" 2>&1 )
  rm -rf "$d/build"
  echo "$name: $(grep -c 'first difference' "$d/results.txt") difference reports; $(grep '^DrawItemIcon draws\|^icon clocks' "$d/results.txt" | tr '\n' ' ')" >> "$here/negative-control-icons.txt"
}
I=Lean4Terria/OriginalItemIcon.lean
G=Lean4Terria/OriginalForestGuideCraftGridLayout.lean
run pulse-no-scale ICON_SRC $I 'if iconPulse then return (scale (pulse c rt.essScale) 1, rt.essScale)' 'if iconPulse then return (scale (pulse c rt.essScale) 1, 1)'
run soul-alpha-60 ICON_SRC $I '    rgba 255 255 255 50' '    rgba 255 255 255 60'
run gfade-ignored ICON_SRC $I 'then rgba c.r c.g c.b rt.gFade' 'then rgba c.r c.g c.b c.a'
run disco-light-swapped ICON_SRC $I 'Color.mk'"'"' (u8 rt.discoR) (u8 rt.discoG) (u8 rt.discoB) 255' 'Color.mk'"'"' (u8 rt.discoR) (u8 rt.discoB) (u8 rt.discoG) 255'
run trusty-pal-remap ICON_SRC $I 'let fadeIn := 0 + (1 - 0) * lerpValue 0.2 1 t' 'let fadeIn := 0 + (1 - 0) * lerpValue 0.25 1 t'
run phase-misc-299 ICON_SRC $I 'let c := multiLerp (single rt.miscCounter / 300) phaseColors' 'let c := multiLerp (single rt.miscCounter / 299) phaseColors'
run disco-step-6 ICON_SRC $I '  let k := 7' '  let k := 6'
run gfade-turn-151 ICON_SRC $I 'gFadeDir := if g > 150 then 0 else 1' 'gFadeDir := if g > 151 then 0 else 1'
run phase-second-pass-dropped LAYOUT_SRC $G '        out := out.push (drawScaled gtex gw gh cx cy (some gframe) (scaleColor gcolor 1) gox goy s s)
        gcolor := OriginalItemIcon.phaseColor rt it.shoot true' '        gcolor := OriginalItemIcon.phaseColor rt it.shoot true'
run wire-offset-down LAYOUT_SRC $G 'let dy := single frame.h * 0.45 * -1 * s * 1' 'let dy := single frame.h * 0.45 * 1 * s * 1'
run unsafe-inset-3 LAYOUT_SRC $G 'let dx := (single frame.w * 0.45 + -4) * 1 * s * 1' 'let dx := (single frame.w * 0.45 + -3) * 1 * s * 1'
run orb-no-override LAYOUT_SRC $G 'let frameOverride := it.type == 5644 && ctx != 31 && !rt.anyoneToSpectate' 'let frameOverride := false'
run glow-excluded-46-missing LAYOUT_SRC $G 'if !([3779, 46, 5462].contains it.type) then' 'if !([3779, 5462].contains it.type) then'
cat "$here/negative-control-icons.txt"
