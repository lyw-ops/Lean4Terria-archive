"""Physical private build copies; compiled/linked/running faults, never compile failures."""
from pathlib import Path
import concurrent.futures,hashlib,json,os,shutil,subprocess,sys
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
base=HERE/'build-release';outroot=HERE/'negatives';outroot.mkdir(exist_ok=True)
prefix=Path(subprocess.check_output(['lean','--print-prefix'],cwd=ROOT,text=True).strip());lean=prefix/'bin/lean';leanc=prefix/'bin/leanc'
RAIN='OriginalRainAtmosphere';FRAME='OriginalRainWeatherFrame'
def cap(name):return Path((HERE/(name+'.log')).read_text().splitlines()[0])/'native.json'
mutants=[
 ('music-low-threshold',RAIN,'state.cloudAlpha','',None),
]
mutants=[
 ('windy-early-threshold',RAIN,'c.windTarget.abs ≥ c.maxWind','c.windTarget.abs ≥ c.minWind','music-capture'),
 ('storm-hysteresis-lost',RAIN,'return {state with windy := false}\n\n/-- FocusHelper','return {state with windy := false,storm := false}\n\n/-- FocusHelper','music-capture'),
 ('focus-ignored',RAIN,'selectedApplication && !gamePaused','!gamePaused','draw-pattern-capture'),
 ('ordinary-quality-single',RAIN,'else quality.toFloat < 0.9','else quality < 0.9','create-capture'),
 ('forced-alpha-cap',RAIN,'if forced then (pool.maxRain : Int) else','if forced then (f32 pool.maxRain * c.cloudAlpha).toInt32.toInt else','create-capture'),
 ('allocation-last-slot-lost',RAIN,'let limit := allocationLimit pool c forced','let limit := min ((pool.maxRain : Int)-1) (allocationLimit pool c forced)','create-capture'),
 ('drop-alpha-reset',RAIN,'let drop := {old with active := true,position,velocity,scale,rotation,type :=','let drop := {old with active := true,position,velocity,scale,rotation,alpha := 0,type :=','create-capture'),
 ('water-style-dropped',RAIN,'i32 (c.waterStyle * 3)','i32 0','create-capture'),
 ('make-budget-shortened',RAIN,'* 25\n  budget :=','* 24\n  budget :=','make-capture-second'),
 ('make-roof-ignored',RAIN,'let blocked := !c.remixWorld','let blocked := false && !c.remixWorld','make-capture-second'),
 ('upward-margin-lost',RAIN,'if c.playerVelocity.y < 0 then','if false then','make-capture-second'),
 ('rain-movement-lost',RAIN,'let drop := {drop with position := drop.position + drop.velocity}','let drop := {drop with position := drop.position}','update-geometry-capture'),
 ('rain-pause-ignored',RAIN,'if c.gamePaused then return {drop,random,wetFlags}','if false then return {drop,random,wetFlags}','update-geometry-capture'),
 ('wet-honey-lost',RAIN,'honey := kind == some .honey','honey := false','update-geometry-capture'),
 ('water-style12-wrong',RAIN,'| 10 => 123 | 12 => 288','| 10 => 123 | 12 => 33','update-handoff-second'),
 ('splash-post-scale',RAIN,'scale : Float32 := 0.6','scale : Float32 := 0.5','update-handoff-second'),
 ('splash-post-velocity',RAIN,'(-request.rainVelocity.y) * 0.025','(-request.rainVelocity.y) * 0.05','draw-handoff-capture'),
 ('draw-color-scale',RAIN,'multiplyColor (lightAt tx ty) 0.85','multiplyColor (lightAt tx ty) 1','draw-pattern-capture'),
 ('draw-shimmer-lost',RAIN,'if c.shimmerAlpha > 0 then multiplyColor','if false then multiplyColor','draw-pattern-capture'),
 ('draw-negative-coordinate',RAIN,'(drop.position.x + 4).toInt32.toInt / 16','(drop.position.x + 4).toInt32.toInt.tdiv 16','draw-pattern-capture'),
 ('draw-first-position-lost',RAIN,'position := ⟨drop.position.x - c.screenPosition.x,drop.position.y - c.screenPosition.y⟩','position := ⟨drop.position.x + drop.velocity.x - c.screenPosition.x,drop.position.y + drop.velocity.y - c.screenPosition.y⟩','draw-pattern-capture'),
 ('draw-alpha-zero-rate',RAIN,'f32 (max 1 dayRate)','f32 dayRate','alpha-slices-capture'),
 ('clear-sentinel-mutated',RAIN,'if i < pool.maxRain then {d with active := false}','if i ≤ pool.maxRain then {d with active := false}','sentinel-capture'),
 ('frame-client-cloud-layer',FRAME,'if c.outer.netMode != 1 then','if true then','protocol-capture'),
 ('frame-extra-rate-loop',FRAME,'[start:c.outer.dayRate.toNat]','[start:c.outer.dayRate.toNat+1]','protocol-capture'),
 ('frame-server-music-order',FRAME,'{c.music with cloudAlpha := state.cloudAlpha,windTarget :=','{c.music with cloudAlpha := (if c.outer.netMode == 2 then c.outer.rainStrength else state.cloudAlpha),windTarget :=','protocol-capture'),
 ('frame-pause-ignored',FRAME,'if c.canPauseGame then return','if false then return','protocol-capture'),
 ('frame-focus-ignored',FRAME,'allowRain c.selectedApplication state.gamePaused','allowRain true state.gamePaused','protocol-capture'),
]
def h(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(spec):
 name,module,old,new,dataset=spec;out=outroot/name
 out.mkdir(exist_ok=False);shutil.copytree(base/'lib',out/'lib');shutil.copytree(base/'ir',out/'ir');srcdir=out/'src/Lean4Terria';srcdir.mkdir(parents=True)
 source=ROOT/'Lean4Terria'/(module+'.lean');s=source.read_text();assert old in s,name;s=s.replace(old,new)
 mutant=srcdir/(module+'.lean');mutant.write_text(s)
 env=dict(os.environ,LEAN_PATH=str(out/'lib'),LEAN_CC='/usr/bin/clang');commands=[]
 def command(args,log):
  commands.append(list(map(str,args)));log.write('$ '+' '.join(map(str,args))+'\n');log.flush();subprocess.run(list(map(str,args)),cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
 result=dict(name=name,module=module,dataset=str(cap(dataset)),sourceOriginalSha256=h(source),sourceMutantSha256=h(mutant),old=old,new=new)
 try:
  with (out/'build.log').open('w') as log:
   names=[module]+([FRAME] if module==RAIN else [])
   for item in names:
    src=mutant if item==module else ROOT/'Lean4Terria'/(item+'.lean');root=out/'src' if item==module else ROOT
    command([lean,'--root='+str(root),'-o',out/'lib/Lean4Terria'/(item+'.olean'),'-c',out/'ir'/(item+'.c'),src],log);command([leanc,'-O3','-c',out/'ir'/(item+'.c'),'-o',out/'ir'/(item+'.o'),'-mmacosx-version-min=15.0'],log)
   command([lean,'--root='+str(ROOT),'-o',out/'lib/Replay.olean','-c',out/'ir/Replay.c',HERE/'Replay.lean'],log);command([leanc,'-O3','-c',out/'ir/Replay.c','-o',out/'ir/Replay.o','-mmacosx-version-min=15.0'],log)
   command([leanc,'-o',out/'Replay',*sorted((out/'ir').glob('*.o')),'-L',prefix/'lib','-mmacosx-version-min=15.0'],log)
  result['compiled']=result['linked']=True;result['executableSha256']=h(out/'Replay')
  p=subprocess.run([str(out/'Replay'),str(cap(dataset))],cwd=ROOT,capture_output=True,text=True,timeout=120);(out/'runtime.log').write_text(p.stdout+p.stderr)
  result.update(runtimeExit=p.returncode,status='DETECTED' if p.returncode else 'SURVIVED',diagnostic=(p.stdout+p.stderr)[:2000])
 except Exception as e:result.update(status='INVALID_BUILD_OR_HARNESS',exception=repr(e))
 result['commands']=commands;(out/'receipt.json').write_text(json.dumps(result,indent=2)+'\n');print(name,result['status'],result.get('diagnostic','')[:150],flush=True);return result
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(2) as pool:results=list(pool.map(run,mutants))
 (outroot/'results.json').write_text(json.dumps(results,indent=2)+'\n')
 if any(r['status']!='DETECTED' for r in results):sys.exit(1)
 print('PASS',len(results),'compiled-linked runtime faults detected')
