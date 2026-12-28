"""Negative controls for the PRIVATE reference contract, never shared production source."""
from pathlib import Path
import json,os,shutil,subprocess,sys
r=Path(__file__).resolve().parent;repo=r.parent.parent;source=(r/'Reference.lean').read_text();native=Path(sys.argv[1]).resolve(strict=True)
changes=[
 ('repeat-on-held-button',' || !state.releaseUseTile then',' then'),
 ('hover-needs-click','  state := hover state tile (point == input.tileTarget)','  if input.controlUseTile then state := hover state tile (point == input.tileTarget)'),
 ('smart-hover-without-pointer','hover state tile (point == input.tileTarget)','hover state tile true'),
 ('zero-frame-decreases','if frameX > 0 then -18 else 18','if frameX ≥ 0 then -18 else 18'),
 ('snap-to-zero-or-eighteen','(Int16.ofInt (frameX + if frameX > 0 then -18 else 18)).toInt','if frameX > 0 then 0 else 18'),
 ('exclude-left-range-edge','left ≤ point.x','left < point.x'),
 ('ignore-projectile651',' || input.ownedProjectile651 > 0',''),
 ('wires-skip-hover','  let point := if input.smartInteractShowingGenuine','  if input.wiresUIOpen then return { state }\n  let point := if input.smartInteractShowingGenuine'),
 ('ui-rearms-release',' && !mouseInterface',''),
 ('map-clears-old-attempt','    return { state }\n  let point','    return { state := { state with tileInteractAttempted := false } }\n  let point'),
 ('consume-release-in-leaf','state with tileInteractionHappened := true, quickGrappleCooldown := 3','state with releaseUseTile := false, tileInteractionHappened := true, quickGrappleCooldown := 3'),
 ('no-grapple-cooldown','quickGrappleCooldown := 3','quickGrappleCooldown := state.quickGrappleCooldown'),
 ('ignore-lock-timer','!(state.lockTileInteractionsTimer > 0 && !state.releaseUseTile)','true'),
 ('show-empty-gamepad-icon','if point == input.tileTarget && input.usingGamepad && state.cursorItemIconText.isEmpty then','if false then'),
 ('one-tick-noThrow','state with noThrow := 2','state with noThrow := 1'),
 ('wrong-water-icon','| 49 => some 148','| 49 => some 149'),
]
results=[]
for name,old,new in changes:
 assert source.count(old)==1,(name,source.count(old))
 d=r/'mutations'/name;d.mkdir(parents=True,exist_ok=True);(d/'Reference.lean').write_text(source.replace(old,new))
 env=dict(os.environ,LEAN_PATH=str(d)+':'+str(repo/'.lake/build/lib/lean'))
 exe=shutil.which('lean')
 p=subprocess.run([exe,'-o',str(d/'Reference.olean'),str(d/'Reference.lean')],cwd=repo,env=env,text=True,capture_output=True,timeout=60)
 (d/'compile.log').write_text(p.stdout+p.stderr)
 if p.returncode:raise RuntimeError(name+' compile failed: '+p.stdout+p.stderr)
 p=subprocess.run([exe,'--run',str(r/'DirectReplay.lean'),str(native)],cwd=repo,env=env,text=True,capture_output=True,timeout=60)
 out=p.stdout+p.stderr;(d/'replay.log').write_text(out)
 if p.returncode==0 or 'uncaught exception:' not in out or ': error:' in out:raise RuntimeError(name+' did not reach runtime mismatch: '+out)
 results.append(dict(name=name,compiled=True,detected=True,firstFailure=next(line for line in out.splitlines() if 'uncaught exception:' in line)))
 print(name,'COMPILED / DETECTED',flush=True)
(r/'mutation-results.json').write_text(json.dumps(results,indent=2)+'\n')
