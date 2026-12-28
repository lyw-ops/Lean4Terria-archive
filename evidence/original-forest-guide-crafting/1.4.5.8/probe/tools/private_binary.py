#!/usr/bin/env python3
"""Guards for every binary or save this probe writes (guide-crafting round).

* guard(path): the target must not be a symbolic link (nor have one among its parents inside the probe), and its
  resolved path must lie inside this probe directory. Anything else -- in particular the Steam install, which the
  host's other files link to -- is refused before a single byte is written.
* steam_check(): the installed Terraria.exe / TerrariaServer.exe must still hash to the vanilla 1.4.5.8 values recorded
  independently in earlier workspaces (original-forest-spawn mac-client-spawn-il-check.txt, original-item-throw
  isolation.txt). Read-only.
usage: private_binary.py check [PATH ...]     (steam_check, then guard every PATH)"""
import os, sys, hashlib
PROBE = os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
APP = os.environ.get("TERRARIA_APP", os.path.expanduser(
    "~/Library/Application Support/Steam/steamapps/common/Terraria/Terraria.app"))
STEAM = {"Terraria.exe": "d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0",
         "TerrariaServer.exe": "513d8295dcfd79b509ce4775ca2c725ab676ce2ccb135154a08070539a1d1eaa"}

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()

def guard(path):
    a = os.path.abspath(path)
    assert not os.path.islink(a), "refusing: %s is a symbolic link" % a
    p = a
    while p.startswith(PROBE + os.sep):
        assert not os.path.islink(p), "refusing: %s has a symbolic link parent %s" % (a, p)
        p = os.path.dirname(p)
    r = os.path.realpath(a)
    assert r.startswith(PROBE + os.sep), "refusing: %s resolves to %s, outside the probe %s" % (a, r, PROBE)
    assert "steamapps" not in r, r
    return r

def steam_check():
    for name, want in STEAM.items():
        got = sha(os.path.join(APP, "Contents", "Resources", name))
        assert got == want, "Steam %s changed: %s (vanilla %s)" % (name, got, want)
    return dict(STEAM)

if __name__ == "__main__":
    assert sys.argv[1:2] == ["check"], __doc__
    for n, h in steam_check().items(): print("steam %s %s vanilla" % (n, h[:16]))
    for p in sys.argv[2:]: print("private", guard(p))
