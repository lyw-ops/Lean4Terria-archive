"""Compile isolated caller mistakes, without changing shared production files."""
from pathlib import Path
import json, os, subprocess

repo = Path.cwd()
root = repo / '.lake/original-candle-buffs/root-mutations'
root.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, LEAN_CC='/usr/bin/clang')

def call(args, log):
    subprocess.run(args, env=env, check=True, stdout=log, stderr=subprocess.STDOUT)

def compile_object(source, name, destination, log, setup=None):
    args = ['lake', 'env', 'lean']
    if setup: args += ['--setup', str(setup)]
    call(args + ['-c', str(destination / (name+'.c')), '-o', str(destination / (name+'.olean')), str(source)], log)
    obj = destination / (name+'.o')
    call(['lake','env','leanc','-O3','-c',str(destination/(name+'.c')),'-o',str(obj),'-mmacosx-version-min=15.0'], log)
    return obj

def link(rsp, destination, log):
    (destination/'probe.rsp').write_text(rsp)
    exe = destination/'replay'
    call(['lake','env','leanc','-o',str(exe),'@'+str(destination/'probe.rsp'),'-mmacosx-version-min=15.0'],log)
    return exe

contact = root/'contact-positive'
contact.mkdir(exist_ok=True)
with (contact/'build.log').open('w') as log:
    obj = compile_object(repo/'.lake/original-mana-heat/ContactPool.lean','ContactPool',contact,log)
    rsp = (repo/'.lake/build/bin/lean4terria.rsp').read_text()
    original_main = str(repo/'.lake/build/ir/Main.c.o.export')
    assert original_main in rsp
    contact_rsp = rsp.replace(original_main,str(obj),1)
    positive = link(contact_rsp,contact,log)
    call([str(positive)],log)

cases = [
    ('omit-candle-refresh', 'OriginalSession',
     'let zones := (state.forest.map (·.candleZones)).getD {}',
     'let zones : OriginalCandleBuffs.Zones := {}',
     (repo/'.lake/forest-desktop-integration/mechanic-hurt/SessionReplay.rsp').read_text(),
     [str(repo/'.lake/forest-desktop-integration/mechanic-hurt/session-3246-566-hly2__j6/dungeon.wld'),
      str(repo/'.lake/forest-desktop-integration/mechanic-hurt/session-3246-566-hly2__j6/native.json')]),
    ('contact-ignores-mana-slots','OriginalCombat','let pool := state.dustPool view',
     'let pool := ({ viewport := view } : OriginalForestGuideArrow.DustPool).occupy state.guideDust',
     contact_rsp, [])
]
results=[]
for name,module,old,new,rsp,args in cases:
    source = (repo/('Lean4Terria/'+module+'.lean')).read_text()
    assert source.count(old)==1,(name,source.count(old))
    d=root/name;d.mkdir(exist_ok=True)
    lean=d/(module+'.lean');lean.write_text(source.replace(old,new))
    original_object=str(repo/('.lake/build/ir/Lean4Terria/'+module+'.c.o.export'))
    assert original_object in rsp
    with (d/'build.log').open('w') as log:
        obj=compile_object(lean,module,d,log,repo/('.lake/build/ir/Lean4Terria/'+module+'.setup.json'))
        exe=link(rsp.replace(original_object,str(obj),1),d,log)
    with (d/'replay.log').open('w') as log:
        run=subprocess.run([str(exe),*args],env=env,stdout=log,stderr=subprocess.STDOUT,timeout=120)
    output=(d/'replay.log').read_text()
    assert run.returncode!=0 and 'uncaught exception:' in output,(name,run.returncode,output)
    first=next(line for line in output.splitlines() if 'uncaught exception:' in line)
    results.append(dict(name=name,compiled=True,detected=True,firstDifference=first))
    print('DETECTED',name,first,flush=True)
(root/'results.json').write_text(json.dumps(results,indent=2)+'\n')
