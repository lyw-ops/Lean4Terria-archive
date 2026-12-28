"""Compiled negative controls: each mutant is a textual edit of the formal OriginalWorldGenPlan source, built with
build.py (--engine) into its own directory and replayed on the shipped-Mono arm64 corpus.
detected = replay exit 1; survived = exit 0; buildfailure = no executable. Every result (and log) kept.

    python3 -I negatives.py RUN_DIR CORPUS
"""
import json, subprocess, sys, time
from pathlib import Path
HERE = Path(__file__).resolve().parent
REPO = Path('~/Documents/ChatGPT/Lean4Terria')
SRC = (REPO / 'Lean4Terria/OriginalWorldGenPlan.lean').read_text()

M = {
 'addpasses-jungle-after-ice': ('    if lam == 16 && !deny then', '    if lam == 15 && !deny then'),
 'addpasses-sky-jungle-added': ('    if !deny then\n      ps := append ps { name := ← nameId "Jungle"', '    if true then\n      ps := append ps { name := ← nameId "Jungle"'),
 'addpasses-dither-ignores-dual': ('    if lam == 30 && !deny && flags.dualDungeons then', '    if lam == 30 && !deny then'),
 'addpasses-skyblock-pass-always': ('    if lam == 0 && !flags.skyblockWorldGen then continue\n', ''),
 'weight-default-zero': ('  | none => 1\n', '  | none => 0\n'),
 'weight-terrain-decimal': ('weight := 449.3721923828125, enabled := true, kind := .terrain', 'weight := 449.3722, enabled := true, kind := .terrain'),
 'weight-jungle-decimal': ('    if lam == 16 && !deny then\n      ps := append ps { name := ← nameId "Jungle", weight := 10154.65234375', '    if lam == 16 && !deny then\n      ps := append ps { name := ← nameId "Jungle", weight := 10154.65'),
 'disable-missing-shimmer': ('"CorruptionAndCrimson", "Shimmer"]', '"CorruptionAndCrimson"]'),
 'disable-ignores-flag': ('  if !flags.dualDungeons then return ps\n', ''),
 'runpass-no-reseed': ('  let mut s := { s with mainRand := UnifiedRandom.create seed, progress := s.progress.start pass.weight }', '  let mut s := { s with progress := s.progress.start pass.weight }'),
 'runpass-skipped-draws': ('  if !pass.enabled then return ({ name := pass.name, skipped := true, randNext := 0, hash := none }, s)', '  if !pass.enabled then return ({ name := pass.name, skipped := true, randNext := 0, hash := none }, { s with mainRand := (s.mainRand.next).2 })'),
 'runpass-randnext-before-apply': ('  let mut s := { s with mainRand := UnifiedRandom.create seed, progress := s.progress.start pass.weight }\n', '  let mut s := { s with mainRand := (UnifiedRandom.create seed).next.2, progress := s.progress.start pass.weight }\n'),
 'runpass-start-not-called': ('progress := s.progress.start pass.weight }', 'progress := s.progress }'),
 'runpass-end-not-called': ('  s := { s with progress := s.progress.«end» }\n', ''),
 'generate-total-includes-disabled': ('passes.foldl (fun acc p => if p.enabled then acc + p.weight else acc) 0', 'passes.foldl (fun acc p => acc + p.weight) 0'),
 'generate-abort-after-pass': ('    if ← c.queuedAbort then\n      aborted := true\n      break\n', ''),
 'generate-resume-from-zero': ('    let pass := passes[s.results.size]!', '    let pass := passes[s.results.size - (s.results.size - s.results.size)]!\n    let pass := if s.results.size > 0 && s.results[0]!.name == "Terrain" && s.results[0]!.randNext == 5 then passes[s.results.size - 2]! else pass'),
 'generate-exception-aborts': ('  if let .threw e := outcome then c.reportException ("Exception in Pass: " ++ pass.name) e', '  if let .threw e := outcome then throw (Fault.callee "pass" e)'),
 'generate-returns-aborted': ('  return (!aborted, s)', '  return (aborted, s)'),
 'generate-results-exceed-unchecked': ('    if s.results.size > passes.size then throw (Fault.argumentOutOfRange s!"index {s.results.size} of {passes.size}")\n', ''),
 'rand-inextp-20': ('  let j := if i + 21 > 55 then i + 21 - 55 else i + 21', '  let j := if i + 20 > 55 then i + 20 - 55 else i + 20'),
 'rand-minvalue-zero': ('if seed == -2147483648 then mbig else', 'if seed == -2147483648 then 0 else'),
 'rand-mix-rounds-3': ('  for _ in [1:5] do\n', '  for _ in [1:4] do\n'),
 'progress-unclamped': ('{ p with value := if compareDouble v 1 > 0 then 1 else if compareDouble v 0 < 0 then 0 else v }', '{ p with value := v }'),
 'progress-total-ignores-value': ('(p.value * p.currentPassWeight + p.totalWeightedProgress) / p.totalWeight', 'p.totalWeightedProgress / p.totalWeight'),
 'skipped-flag-false': ('return ({ name := pass.name, skipped := true, randNext := 0, hash := none }, s)', 'return ({ name := pass.name, skipped := false, randNext := 0, hash := none }, s)'),
}

run = Path(sys.argv[1]).resolve(); corpus = Path(sys.argv[2]).resolve()
run.mkdir(exist_ok=False)
results = []
for name, (old, new) in M.items():
    n = SRC.count(old)
    if n != 1:
        results.append({'name': name, 'status': 'invalid-mutation', 'occurrences': n}); print(name, 'invalid', n, flush=True); continue
    src = run / f'{name}.lean'
    src.write_text(SRC.replace(old, new))
    t = time.time()
    b = subprocess.run([sys.executable, '-I', str(HERE / 'build.py'), str(run / name), str(HERE / 'ReplayWorldGen.lean'), '--engine', str(src)], capture_output=True, text=True)
    exe = run / name / 'replay'
    if b.returncode or not exe.exists():
        status, tail = 'buildfailure', (b.stdout + b.stderr)[-400:]
    else:
        r = subprocess.run([str(exe), str(corpus)], capture_output=True, text=True)
        (run / f'{name}.replay.log').write_text(r.stdout + r.stderr)
        status = {0: 'SURVIVED', 1: 'detected'}.get(r.returncode, f'exit{r.returncode}')
        tail = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    rec = {'name': name, 'status': status, 'mutantSourceSha256': __import__('hashlib').sha256(src.read_bytes()).hexdigest(), 'seconds': round(time.time() - t, 1), 'summary': tail}
    results.append(rec); print(json.dumps(rec), flush=True)
(run / 'results.json').write_text(json.dumps(results, indent=2) + '\n')
print('detected', sum(r['status'] == 'detected' for r in results), 'of', len(results))
