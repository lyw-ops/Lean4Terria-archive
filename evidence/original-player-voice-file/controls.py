"""Negative controls of the voice record: one text edit of Lean4Terria/OriginalPlayerFile.lean per
case; elaborated, compiled to C, to an object and linked into VoiceReplay inside controls/<name>/, then
run against the native records. A build failure is listed and never counted as a detection. The mutant
executables are kept.   usage: controls.py [name ...]"""
from pathlib import Path
import hashlib, json, subprocess, sys
sys.dont_write_bytecode = True
import build_replay

ROOT = Path(__file__).resolve().parent
BASE = ROOT.parent.parent
F = "Lean4Terria.OriginalPlayerFile"
VOICE = ROOT / "voice-6detrz2l/native.json"
READBACK = sorted(ROOT.glob("readback-*/native.json"))[0]
CASES = [
 ("voice-one-byte-later", "private def voiceOffset (loadoutOffset : Nat) : Nat := loadoutOffset + 4 + 3 * loadoutSize", "private def voiceOffset (loadoutOffset : Nat) : Nat := loadoutOffset + 5 + 3 * loadoutSize"),
 ("voice-after-two-loadouts", "private def voiceOffset (loadoutOffset : Nat) : Nat := loadoutOffset + 4 + 3 * loadoutSize", "private def voiceOffset (loadoutOffset : Nat) : Nat := loadoutOffset + 4 + 2 * loadoutSize"),
 ("pitch-one-byte-later", "pitchOffset := Float32.ofBits (getU32 bytes (offset + 1)) }", "pitchOffset := Float32.ofBits (getU32 bytes (offset + 2)) }"),
 ("pitch-read-as-integer-value", "pitchOffset := Float32.ofBits (getU32 bytes (offset + 1)) }", "pitchOffset := (getU32 bytes (offset + 1)).toFloat32 }"),
 ("variant-from-skin", "  { variant := bytes[offset]!, pitchOffset", "  { variant := bytes[offset - 1]!, pitchOffset"),
 ("clamp-upper-three", "max 1 (min 4 voice.variant.toNat)", "max 1 (min 3 voice.variant.toNat)"),
 ("clamp-lower-zero", "max 1 (min 4 voice.variant.toNat)", "max 0 (min 4 voice.variant.toNat)"),
 ("no-clamp", "max 1 (min 4 voice.variant.toNat)", "voice.variant.toNat"),
 ("write-variant-dropped", "putU32 (bytes.set! offset updated.variant) (offset + 1) updated.pitchOffset.toBits", "putU32 bytes (offset + 1) updated.pitchOffset.toBits"),
 ("write-pitch-dropped", "putU32 (bytes.set! offset updated.variant) (offset + 1) updated.pitchOffset.toBits", "bytes.set! offset updated.variant"),
 ("write-pitch-compared-by-value", "original.pitchOffset.toBits == updated.pitchOffset.toBits then bytes", "original.pitchOffset == updated.pitchOffset then bytes"),
 ("write-only-when-variant-changes", "if original.variant == updated.variant && original.pitchOffset.toBits == updated.pitchOffset.toBits then bytes", "if original.variant == updated.variant then bytes"),
 ("write-voice-ignored", "  bytes := writeVoice bytes archive.loadoutOffset archive.voice voice\n", ""),
 ("write-pitch-rounded-to-double-text", "updated.pitchOffset.toBits\n", "(updated.pitchOffset * 1).toBits\n"),
]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def one(name, old, new):
    d = ROOT / "controls" / name
    d.mkdir(parents=True, exist_ok=True)
    source = (BASE / (F.replace(".", "/") + ".lean")).read_text()
    assert source.count(old) == 1, (name, source.count(old))
    mutated = d / "src" / (F.replace(".", "/") + ".lean")
    mutated.parent.mkdir(parents=True, exist_ok=True)
    mutated.write_text(source.replace(old, new))
    record = dict(name=name, old=old, new=new, sourceSha256=sha(mutated), runs=[])
    ok, what = build_replay.build(d / "voicereplay", ROOT / "VoiceReplay.lean", {F: mutated}, share=ROOT / "build/voice")
    if not ok:
        record["runs"].append(dict(built=False, stage=what))
    else:
        for step, args in (("decode", [what, "decode", VOICE, d / "lean-written.json"]), ("verify", [what, "verify", VOICE, READBACK])):
            r = subprocess.run(list(map(str, args)), capture_output=True, text=True, timeout=900)
            text = r.stdout + r.stderr
            (d / f"{step}.log").write_text(text)
            first = next((l for l in text.splitlines() if l.startswith("uncaught exception")), "")
            record["runs"].append(dict(step=step, built=True, binarySha256=sha(what), exit=r.returncode, first=first[:300]))
    record["allBuilt"] = all(r["built"] for r in record["runs"])
    record["detected"] = record["allBuilt"] and any(r["exit"] != 0 for r in record["runs"])
    return record


if __name__ == "__main__":
    wanted = set(sys.argv[1:])
    results = []
    for case in CASES:
        if wanted and case[0] not in wanted:
            continue
        r = one(*case)
        results.append(r)
        print(r["name"], "BUILT" if r["allBuilt"] else "BUILD-FAILED", "DETECTED" if r["detected"] else "not detected",
              "|", "; ".join(x.get("first", x.get("stage", ""))[:110] for x in r["runs"] if x.get("first") or x.get("stage")), flush=True)
    if not wanted:
        (ROOT / "controls" / "results.json").write_text(json.dumps(results, indent=1) + "\n")
        print(sum(r["detected"] for r in results), "/", len(results), "detected;", sum(not r["allBuilt"] for r in results), "build failures")
