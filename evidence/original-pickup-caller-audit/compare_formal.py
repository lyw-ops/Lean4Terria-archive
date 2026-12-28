import json,os,subprocess,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parent;repo=ROOT.parent.parent
run=ROOT/'run-audio-on-cbsejg1_';data=json.loads((run/'cases.json').read_text());events=[json.loads(l) for l in (run/'events.ndjson').open()]
private=ROOT/'formal';(private/'src/Lean4Terria').mkdir(parents=True,exist_ok=True);(private/'lib/Lean4Terria').mkdir(parents=True,exist_ok=True)
# Lean resolves a package directory as a unit; copy the existing dependency
# closure into the private package, never build or write shared oleans.
import re,shutil
seen=set()
def dependency(mod):
 if mod in seen:return
 seen.add(mod)
 sourcefile=repo/(mod.replace('.','/')+'.lean')
 if not sourcefile.exists():return
 for imported in re.findall(r'^import\s+(Lean4Terria\.[A-Za-z0-9_.]+)',sourcefile.read_text(),re.M):dependency(imported)
 if mod=='Lean4Terria.OriginalItems':return
 original=repo/'.lake/build/lib/lean'/mod.replace('.','/')
 for f in original.parent.glob(original.name+'.olean*'):
  target=private/'lib'/f.relative_to(repo/'.lake/build/lib/lean');target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(f,target)
dependency('Lean4Terria.OriginalItems')
source=repo/'Lean4Terria/OriginalItems.lean';before=hashlib.sha256(source.read_bytes()).hexdigest();(private/'src/Lean4Terria/OriginalItems.lean').write_bytes(source.read_bytes())
def slots(rows,n,world=False):
 out=['none']*n
 for r in rows:
  i,item,count,*optional=r
  if not item:continue
  space=optional[0] if optional else None
  count=f'(OriginalItemStats.maxStack {item} - {space})' if space is not None else str(count)
  stack=f'{{ item := {item}, count := {count} }}'
  if world:
   delay=optional[1] if len(optional)>1 else 0
   stack='{ stack := '+stack+', position := ⟨5000,5000⟩, velocity := ⟨0,0⟩, delays := {grabDelay := '+str(delay)+'} }'
  out[i]='some ('+stack+')'
 return '#['+','.join(out)+']'
code='''import Lean4Terria.OriginalItems
open Lean4Terria Lean4Terria.OriginalItems
private def event : PickupEffect → String
 | .sound n => "sound:" ++ toString n
 | .healText => "healText"
 | .manaText => "manaText"
private def runCase (name : String) (initial vault0 : Inventory) (items0 : WorldItems) (blocked vaultEnabled prevent : Bool) : IO Unit := do
 let body : OriginalPlayerCollision.Body := { position := ⟨5000,5000⟩, velocity := ⟨0,0⟩ }
 let mut carried := initial
 let mut vault := vault0
 let mut items := items0
 for t in [1:4] do
  let result := grabInto body blocked vaultEnabled carried vault items 200 prevent
  IO.println (name ++ "|" ++ toString t ++ "|" ++ String.intercalate "," (result.effects.toList.map event))
  carried := result.carried
  vault := result.vault
  items := result.items
def main : IO Unit := do
'''
for c in data['cases']:
 code+=f' runCase "{c["name"]}" ({slots(c["inventory"],59)}) ({slots(c["vault"],40)}) ({slots(c["items"],400,True)}) '+str(c.get('animation',0)>0 and not any(r[0]==0 and r[1] for r in c['inventory'])).lower()+' '+str(c.get('vaultEnabled',False)).lower()+' '+str(c.get('prevent',False)).lower()+'\n'
(private/'Replay.lean').write_text(code)
lean=Path.home()/'.elan/toolchains/leanprover--lean4---v4.35.0/bin/lean';env=dict(os.environ,LEAN_PATH=str(private/'lib')+':'+str(repo/'.lake/build/lib/lean')+':'+str(lean.parent.parent/'lib/lean'))
compile=subprocess.run([str(lean),'-R',str(private/'src'),'-o',str(private/'lib/Lean4Terria/OriginalItems.olean'),str(private/'src/Lean4Terria/OriginalItems.lean')],cwd=repo,env=env,capture_output=True,text=True);(private/'compile.log').write_text(compile.stdout+compile.stderr);assert compile.returncode==0,compile.stdout+compile.stderr
result=subprocess.run([str(lean),'--run',str(private/'Replay.lean')],cwd=repo,env=env,capture_output=True,text=True);(private/'replay.log').write_text(result.stdout+result.stderr);assert result.returncode==0,(result.stdout+result.stderr)[-3500:]
after=hashlib.sha256(source.read_bytes()).hexdigest();assert before==after
predicted={}
for line in result.stdout.splitlines():
 name,t,encoded=line.split('|');predicted[(name,int(t))]=encoded.split(',') if encoded else []
rows=[]
for c in data['cases']:
 for t in range(1,4):
  expected=[]
  for e in events:
   if e.get('pickupCase')!=c['name'] or e.get('tick')!=t:continue
   if e['kind']=='soundRequest':expected.append('sound:'+str(e['type']))
   if e['kind']=='callEnter' and e['frame']['method'] in ('Player.HealEffect','Player.ManaEffect'):expected.append('healText' if 'Heal' in e['frame']['method'] else 'manaText')
  got=predicted[c['name'],t];rows.append(dict(case=c['name'],step=t,native=expected,formal=got,match=expected==got,declaredBoundary=c.get('prevent',False)))
summary=dict(sourceSha256=before,compiled=True,checks=len(rows),matched=sum(r['match'] for r in rows),rows=rows)
(ROOT/'formal-comparison.json').write_text(json.dumps(summary,indent=2)+'\n');print(json.dumps({k:v for k,v in summary.items() if k!='rows'}));print(json.dumps([r for r in rows if not r['match']]))
assert all(r['match'] for r in rows)
