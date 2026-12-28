"""Validate the positive Session test by dropping persistence in a private copy."""
from pathlib import Path
import os,subprocess,json,sys
root=Path(__file__).resolve().parent;repo=root.parents[2]
home=root/'mutants'/'omit-session-writeback';modules=home/'Lean4Terria'
modules.mkdir(parents=True,exist_ok=True)
for artifact in (root/'lean-build/Lean4Terria').rglob('*.olean'):
    rel=artifact.relative_to(root/'lean-build/Lean4Terria')
    if rel==Path('OriginalSession.olean'):continue
    target=modules/rel;target.parent.mkdir(parents=True,exist_ok=True)
    if not target.exists():target.symlink_to(artifact.resolve())
source=(repo/'Lean4Terria/OriginalSession.lean').read_text()
old='OriginalDoor.applyTerrain state.trackTerrain combat.npcTileEdits'
assert source.count(old)==1
(modules/'OriginalSession.lean').write_text(source.replace(old,'OriginalDoor.applyTerrain state.trackTerrain #[]'))
env=dict(os.environ,LEAN_PATH=str(home))
build=subprocess.run(['lean','-o',str(modules/'OriginalSession.olean'),str(modules/'OriginalSession.lean')],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
(home/'compile.log').write_text(build.stdout+build.stderr)
assert build.returncode==0,(build.stdout,build.stderr)
run=subprocess.run(['lean','--run',str(root/'SessionWriteback.lean'),str(Path(sys.argv[1]).resolve())],cwd=repo,env=env,capture_output=True,text=True,timeout=180)
(home/'replay.log').write_text(run.stdout+run.stderr)
failure=next((s for s in (run.stdout+run.stderr).splitlines()if s.startswith('uncaught exception:')),None)
assert run.returncode!=0 and failure,(run.returncode,run.stdout,run.stderr)
result=dict(name='omit-session-writeback',compiled=True,detected=True,firstDifference=failure)
(root/'session-mutation-results.json').write_text(json.dumps(result,indent=2)+'\n')
print('PASS compiled Session writeback negative control:',failure,flush=True)
