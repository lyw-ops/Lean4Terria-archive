"""Declared NewGore allocation/gating fixtures and short continuous Update edges."""
import json, os
from capture_update import *
from gg_capture import ASSET_TEX, uninitreg, arrsetslot, regsetfslot

def main():
    before=steam_check();s,world=setup('cpgoree')
    s.fill(2800,560,3500,605)
    for x in range(2800,3501):
        for y in range(600,605):s.tile(dict(x=x,y=y,type=1))
    cases=[]
    definitions=[]
    for typ in (151,152,153):
        definitions += [dict(type=typ,sticky=False,timeLeft=0,alpha=253),
                        dict(type=typ,timeLeft=1,alpha=254),
                        dict(type=typ,loaded=False,position=[48000,9568],velocity=[0,6]),
                        dict(type=typ,velocity=[.01,0],position=[48000,9591])]
    for flag in ('server','paused','generating'):definitions.append(dict(type=151,blocked=flag))
    for hole in (-1,0,599):definitions.append(dict(type=151,hole=hole))
    for position in ([-17,9440],[67216,9440],[48000,-17],[48000,19216]):
        definitions.append(dict(type=151,position=position))
    for k,d in enumerate(definitions):
        typ=d['type'];tag='e'+str(k);seed=14100+k;d=dict(d,tag=tag,seed=seed,frames=4)
        for slot in range(600):
            gore(s,slot);regsetf(s,'active','bool','hole' in d and slot!=d['hole'])
        s.setf('Main','netMode','i32',2 if d.get('blocked')=='server' else 0)
        s.setf('Main','gamePaused','bool',d.get('blocked')=='paused')
        sets(s,'Terraria.WorldGen','isGeneratingOrLoadingWorld','bool',d.get('blocked')=='generating')
        sf2reg(s,'Terraria.Main','instance');callreg(s,'loadGore','LoadGore',[('i32',typ)])
        if not d.get('loaded',True):
            sf2reg(s,'Terraria.GameContent.TextureAssets','Gore');regidx(s,typ);stash(s,52)
            uninitreg(s,ASSET_TEX);stash(s,53)
            sf2reg(s,'Terraria.GameContent.TextureAssets','Gore');arrsetslot(s,typ,53)
        s.seed(seed)
        pos=d.get('position',[48000,9440]);vel=d.get('velocity',[0,0])
        newobj(s,'Microsoft.Xna.Framework.Vector2, FNA',[('f32',v) for v in pos]);stash(s,50)
        newobj(s,'Microsoft.Xna.Framework.Vector2, FNA',[('f32',v) for v in vel]);stash(s,51)
        callstatic_aq(s,tag+'.slot','Terraria.Gore, TerrariaServer','NewGore',[('slot',50),('slot',51),('i32',typ),('f32',1)],ret='i32')
        # Only set declared fields on an actually available and in-bounds slot.
        slot=d.get('hole',0)
        can=not d.get('blocked') and slot>=0 and 0<=pos[0]<67200 and 0<=pos[1]<19200
        if can:
            for field in ('sticky','timeLeft','alpha'):
                if field in d:
                    gore(s,slot);regsetf(s,field,'bool' if field=='sticky' else 'i32',d[field])
        # Snap uses slot0, so allocation-only cases get their own RNG/slot records.
        if 'hole' not in d and not d.get('blocked') and can:
            snap(s,tag+'.initial')
            for tick in range(d['frames']):
                gore(s);callreg(s,tag+'.u'+str(tick),'Update');snap(s,tag+'.t'+str(tick))
        for i in range(56):s.getf_idx(tag+'.rng'+str(i),'rng','SeedArray',i)
        sf2reg(s,'Terraria.Main','rand');regf(s,'inext');toint(s,tag+'.index')
        d['position']=pos;d['velocity']=vel;d['updates']=can and 'hole' not in d
        cases.append(d)
        if not d.get('loaded',True):
            sf2reg(s,'Terraria.GameContent.TextureAssets','Gore');arrsetslot(s,typ,52)
    try:result,log=run_named('cpgoree',s)
    finally:
        import shutil
        if os.path.exists(world):os.remove(world)
        for f in ('cpgoree.cmd.bin','cpgoree.res.bin'):
            if os.path.exists(f):os.remove(f)
        shutil.rmtree('cpgoree.save',ignore_errors=True)
        assert steam_check()==before
    flat={k:(v['ret'] if isinstance(v,dict) and 'ret' in v else v) for k,v in result}
    def state(tag):
        r={n:flat[tag+'.'+n] for n in FIELDS}
        r['random']=[flat[tag+'.rng'+str(i)] for i in range(56)];r['index']=flat[tag+'.index'];return r
    for c in cases:
        tag=c['tag'];c['slot']=flat[tag+'.slot'];c['random']=[flat[tag+'.rng'+str(i)] for i in range(56)];c['index']=flat[tag+'.index']
        if c['updates']:
            c['initial']=state(tag+'.initial');c['rows']=[state(tag+'.t'+str(i)) for i in range(c['frames'])]
    (GORE/'work/edges.json').write_text(json.dumps(dict(cases=cases,steam=before),separators=(',',':')))
    print('PASS captured',len(cases),'allocation/gating/update edge cases')

if __name__=='__main__':main()
