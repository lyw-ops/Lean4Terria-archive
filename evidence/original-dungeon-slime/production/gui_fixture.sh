#!/usr/bin/env bash
# Build the GUI acceptance world and character from the original-saved fixture.
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
out="$here/gui"
[[ -e "$out" ]] && { echo "$out exists" >&2; exit 1; }
mkdir "$out"
build="$("$here/build.sh")"
trap 'rm -rf -- "$build"' EXIT
cd "$here/../../.."
LEAN_PATH="$build:$PWD/.lake/build/lib/lean" lean --run "$here/GuiFixture.lean" \
  "$here/gui-post-skeletron-spawn.wld" "$here/base-character.plain" \
  "$out/Dungeon-Slime-GUI.wld" "$out/Dungeon-Slime-GUI.plain" | tee "$out/fixture.log"
key="$(printf 'h3y_gUyZ' | iconv -f UTF-8 -t UTF-16LE | xxd -p)"
/usr/bin/openssl enc -aes-128-cbc -K "$key" -iv "$key" -in "$out/Dungeon-Slime-GUI.plain" -out "$out/Dungeon-Slime-GUI.plr"
/usr/bin/openssl enc -d -aes-128-cbc -K "$key" -iv "$key" -in "$out/Dungeon-Slime-GUI.plr" | cmp - "$out/Dungeon-Slime-GUI.plain"
shasum -a 256 "$out"/Dungeon-Slime-GUI.* | tee "$out/SHA256SUMS"
