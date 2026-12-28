from pathlib import Path
import hashlib, json, os, shlex, subprocess, sys
sys.dont_write_bytecode = True
REPO = Path.cwd()
HERE = Path(__file__).resolve().parent
TASK = REPO / '.lake/forest-desktop-integration/pickup-dust-client'
BOUND = TASK / 'death-frozen-build'
sys.path.insert(0,str(TASK))
import frozen_verify
sha = lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
OUT = HERE / sys.argv[1]
OUT.mkdir(exist_ok=False)
count, bad = frozen_verify.verify(BOUND)
assert not bad, bad
source = OUT / 'FlatSave.lean'
source.write_bytes((HERE / 'FlatSave.lean').read_bytes())
prefix = Path(subprocess.check_output(['lean','--print-prefix'],text=True).strip())
env = {k:v for k,v in os.environ.items() if k not in ['LEAN_SRC_PATH','LAKE','LAKE_HOME','LEAN_PATH']}
env.update(LEAN_PATH=str(BOUND / 'frozen/build/lib/lean'),LEAN_CC='/usr/bin/clang')
with (OUT / 'build.log').open('w') as log:
    def call(args):
        log.write('$ '+shlex.join(map(str,args))+'\n');log.flush()
        subprocess.run(list(map(str,args)),cwd=REPO,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
    call([prefix/'bin/lean','--root='+str(OUT),'-o',OUT/'FlatSave.olean','-i',OUT/'FlatSave.ilean','-c',OUT/'FlatSave.c',source])
    call([prefix/'bin/leanc','-O3','-c',OUT/'FlatSave.c','-o',OUT/'FlatSave.o','-mmacosx-version-min=15.0'])
    arguments = shlex.split((BOUND/'replay/Replay.rsp').read_text())
    old = str(BOUND/'replay/Replay.o')
    assert arguments.count(old)==1
    arguments = [str(OUT/'FlatSave.o') if arg==old else arg for arg in arguments]
    (OUT/'FlatSave.rsp').write_text('\n'.join(shlex.quote(arg) for arg in arguments)+'\n')
    call([prefix/'bin/leanc','-o',OUT/'flat-save','@'+str(OUT/'FlatSave.rsp'),'-mmacosx-version-min=15.0'])
assert not frozen_verify.verify(BOUND)[1]
receipt = {'bound':str(BOUND),'frozenReceiptSha256':sha(BOUND/'receipt.json'),
    'frozenInputCount':count,'frozenBeforeAfterMismatches':[],
    'bindings':{str(p):sha(p) for p in [source,OUT/'FlatSave.olean',OUT/'FlatSave.ilean',OUT/'FlatSave.c',OUT/'FlatSave.o',OUT/'FlatSave.rsp',OUT/'flat-save',prefix/'bin/lean',prefix/'bin/leanc']},
    'scope':'new headless acceptance driver linked only to verified frozen game objects, not current shared workspace'}
(OUT/'binding.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(OUT/'flat-save')
