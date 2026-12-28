"""Run real DrawGore and GetAlpha, with original client textures and recording FNA."""
import json, os, sys
from pathlib import Path
from capture_update import GORE, gore, setup, sf2reg, callreg, callstatic_aq, regsetf, newobj, stash, unstash, reg2sf, regval, sbdump, run_named, steam_check
from gg_capture import reset_spritebatch

def rgba(s, tag):
    stash(s, 55)
    for channel in 'RGBA':
        unstash(s,55); callreg(s,tag+channel,'get_'+channel,ret='reg'); regval(s,tag+channel,'u8')

def main():
    before=steam_check();s,world=setup('cpgored')
    # CaptureManager's screenshot camera needs a GPU in client startup. Its
    # dedicated startup branch leaves that camera absent; lighting is real.
    s.setf('Main','dedServ','bool',True)
    s.callstatic('Terraria.Lighting','Initialize')
    s.setf('Main','dedServ','bool',False)
    cases=[];alphas=[]
    for slot in range(600): gore(s,slot);regsetf(s,'active','bool',False)
    # Native NewGore establishes the 1x1 frame and reset defaults.
    newobj(s,'Microsoft.Xna.Framework.Vector2, FNA',[('f32',48000),('f32',9440)]);stash(s,50)
    newobj(s,'Microsoft.Xna.Framework.Vector2, FNA',[('f32',0),('f32',0)]);stash(s,51)
    callstatic_aq(s,'spawn','Terraria.Gore, TerrariaServer','NewGore',[('slot',50),('slot',51),('i32',151),('f32',1)],ret='i32')
    for typ in (151,152,153):
        for alpha in (0,1,127,254):
            for scale in (.5,1,1.2):
                for camera in ((0,0),(47900.5,9400.25)):
                    tag='d'+str(len(cases));rotation=len(cases)*.13
                    for field,kind,value in [('type','i32',typ),('alpha','i32',alpha),('scale','f32',scale),('rotation','f32',rotation)]:
                        gore(s);regsetf(s,field,kind,value)
                    newobj(s,'Microsoft.Xna.Framework.Vector2, FNA',[('f32',camera[0]),('f32',camera[1])]);reg2sf(s,'Terraria.Main','screenPosition')
                    reset_spritebatch(s,10)
                    sf2reg(s,'Terraria.Main','instance');callreg(s,tag+'draw','DrawGore')
                    unstash(s,10);sbdump(s,tag+'.sprites')
                    w,h={151:(22,24),152:(10,18),153:(10,16)}[typ]
                    # This reflection host selects overloads by arity. Its
                    # two-argument GetColor is the Point/Color overload.
                    newobj(s,'Microsoft.Xna.Framework.Point, FNA',[('i32',int(48000+w*.5)//16),('i32',int((9440+h*.5)/16))]);stash(s,53)
                    newobj(s,'Microsoft.Xna.Framework.Color, FNA',[('i32',255)]*4);stash(s,54)
                    callstatic_aq(s,tag+'light','Terraria.Lighting, TerrariaServer','GetColor',[('slot',53),('slot',54)],ret='reg');rgba(s,tag+'.light')
                    cases.append(dict(tag=tag,type=typ,alpha=alpha,scale=scale,rotation=rotation,camera=camera,position=[48000,9440]))
        for alpha in (0,1,127,254,255):
            gore(s);regsetf(s,'type','i32',typ);gore(s);regsetf(s,'alpha','i32',alpha)
            for color in ((255,255,255,255),(2,121,201,37),(0,0,0,0)):
                tag='a'+str(len(alphas))
                newobj(s,'Microsoft.Xna.Framework.Color, FNA',[('i32',v) for v in color]);stash(s,54)
                gore(s);callreg(s,tag,'GetAlpha',[('slot',54)],ret='reg');rgba(s,tag+'.result')
                alphas.append(dict(tag=tag,type=typ,alpha=alpha,light=color))
    try:result,log=run_named('cpgored',s)
    finally:
        import shutil
        if os.path.exists(world):os.remove(world)
        for f in ('cpgored.cmd.bin','cpgored.res.bin'):
            if os.path.exists(f):os.remove(f)
        shutil.rmtree('cpgored.save',ignore_errors=True)
        assert steam_check()==before
    flat={k:(v['ret'] if isinstance(v,dict) and 'ret' in v else v) for k,v in result}
    for c in cases:
        c['sprites']=flat[c['tag']+'.sprites'];c['light']=[flat[c['tag']+'.light'+k] for k in 'RGBA']
    for c in alphas:c['result']=[flat[c['tag']+'.result'+k] for k in 'RGBA']
    (GORE/'work/draw.json').write_text(json.dumps(dict(cases=cases,alphas=alphas,steam=before),separators=(',',':')))
    print('PASS',len(cases),'real DrawGore calls;',len(alphas),'real GetAlpha calls')

if __name__=='__main__':main()
