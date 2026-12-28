#!/bin/bash
# usage: gui.sh ROOT command...   commands: front | cap NAME | inj <inject args...> | wait MS
R="$1"; shift
# Never inject anything unless the private session directory and the test window both exist.
[ -n "$R" ] && [ -d "$R/captures" ] || { echo "gui.sh: no session directory" >&2; exit 3; }
osascript -e 'tell application "System Events" to (exists process "lean4terria")' 2>/dev/null | grep -q true || { echo "gui.sh: test window is not running" >&2; exit 4; }
S="$(cd "$(dirname "$0")" && pwd)"
case "$1" in
  front) osascript -e 'tell application "System Events" to get name of first process whose frontmost is true' > "$R/captures/.previous" 2>/dev/null
         osascript -e 'tell application "System Events" to set frontmost of process "lean4terria" to true' >/dev/null; /bin/sleep 0.4;;
  cap)
    before=$(ls "$R/captures" | grep -c '^capture-')
    touch "$R/captures/request"
    for i in $(seq 1 50); do [ -e "$R/captures/request" ] || break; /bin/sleep 0.1; done
    latest=$(ls "$R/captures" | grep '^capture-' | tail -1)
    after=$(ls "$R/captures" | grep -c '^capture-')
    if [ "$after" -gt "$before" ]; then cp "$R/captures/$latest" "$R/captures/$2.png"; echo "$R/captures/$2.png"; else echo "no capture"; rm -f "$R/captures/request"; fi;;
  inj) shift
       front=$(osascript -e 'tell application "System Events" to get name of first process whose frontmost is true' 2>/dev/null)
       [ "$front" = "lean4terria" ] || { echo "gui.sh: test window is not frontmost ($front)" >&2; exit 5; }
       "$S/inject" "$@";;
  back) prev=$(cat "$R/captures/.previous" 2>/dev/null); [ -n "$prev" ] && [ "$prev" != "lean4terria" ] && osascript -e "tell application \"System Events\" to set frontmost of process \"$prev\" to true" >/dev/null; true;;
  wait) /bin/sleep "$(echo "scale=3; $2/1000" | bc)";;
esac
