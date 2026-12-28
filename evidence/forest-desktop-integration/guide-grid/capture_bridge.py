"""Draw-time material exchange through the actual desktop NewCraftingUI.
Uses the existing checked private host; does not patch any binary or touch real saves.
"""
import sys, os, json, inspect
from pathlib import Path
ROOT=Path(__file__).resolve().parents[3]
PROBE=ROOT/'.lake/original-forest-guide-grid/1.4.5.8/probe'
sys.path.insert(0,str(PROBE)); os.chdir(PROBE)
from gg_capture import *
from gclib import guide_item, mouse_item, inv_item
from tools.private_binary import steam_check, guard
OUT=ROOT/'.lake/forest-desktop-integration/guide-grid'
steam_check()
for p in ['TerrariaServer.exe','FNA.dll']:
    guard(PROBE/'host/Probe.app/Contents/Resources'/p)
source=inspect.getsource(frame).replace('def frame(', 'def exchange_frame(')
source=source.replace('"mouseRight", "bool", False','"mouseRight", "bool", RIGHT')
exec(source, globals())
RIGHT=False
def inventory(s, tag):
    for k in range(58):
        inv_item(s, tag+str(k), k)
s,world=setup('ggrootbridge'); frames=[]; events=[]
steps=[('f',False,False,False) for _ in range(14)]
steps += [('mouse',9,28),('f',True,False,False),('f',False,False,False),
          ('f',True,False,False),('f',False,False,False),
          ('f',True,False,False),('f',False,False,False),
          ('mouse',23,5),('f',True,False,False),('f',False,False,False),('mouse',0,0)]
steps += [('f',False,True,False) for _ in range(48)]
steps += [('mouse',0,0),('f',True,False,True),('f',False,False,False),
          ('guide',9,1),('mouse',0,0),('f',False,True,False),('f',False,False,False),
          ('guide',9,10),('mouse',9,2),('f',True,False,False),('f',False,False,False)]
steps += [('guide',9,9999),('mouse',9,1),('f',True,False,False),('f',False,False,False),
          ('guide',9,9998),('mouse',9,2),('f',True,False,False),('f',False,False,False),
          ('guide',9,10),('mouse',3509,1),('f',True,False,False),('f',False,False,False),
          ('guide',0,0),('mouse',0,0),('f',True,False,False),('f',False,False,False)]
for vp in ['v1','v2','v3']:
    set_guide(s,0,0); tag='open%d'%len(events);open_grid(s,vp,tag)
    events.append(dict(kind='open',tag=tag,vp=vp,before=len(frames)))
    for step in steps:
        kind,*a=step
        if kind=='mouse':
            s.setmouse(*a);events.append(dict(kind='mouseitem',type=a[0],stack=a[1],before=len(frames)));continue
        if kind=='guide':
            set_guide(s,*a);tag='set%d'%len(events)
            sf2reg(s,'Terraria.Main','guideItem');callstatic_aq(s,tag+'.guideObject','System.Runtime.CompilerServices.RuntimeHelpers, mscorlib','GetHashCode',[('reg',None)],ret='i32')
            events.append(dict(kind='guide',tag=tag,type=a[0],stack=a[1],before=len(frames)));continue
        left,RIGHT,shift=a;tag='f%d'%len(frames)
        sets(s,'Terraria.UI.ItemSlot','ShiftForcedOn','bool',shift)
        guide_item(s,tag+'.pre.guide');mouse_item(s,tag+'.pre.mouse');inventory(s,tag+'.pre.inv')
        for f in ['stackSplit','stackDelay','focusRecipe','_preventCraftingBecauseClickWasUsedToChangeFocusedRecipe']:
            s.gets(tag+'.pre.'+f,'Terraria.Main',f,'bool' if f.startswith('_') else 'i32')
        s.b+=bytes([74]) # Main.DoDraw's stackSplit decrement, before the guide slot draw
        exchange_frame(s,tag,vp,(63,460),left,True,0)
        inventory(s,tag+'.post.inv')
        frames.append(dict(tag=tag,vp=vp,mouse=[63,460],left=left,release=True,right=RIGHT,shift=shift,wheel=0,kind='exchange',typed=[],held=[]))
    close_grid(s)
res,log=run_named('ggrootbridge',s);os.remove(world);steam_check()
flat={t:(v['ret'] if isinstance(v,dict) and 'ret' in v else v) for t,v in res}
json.dump(dict(viewports=VIEWPORTS,frames=frames,events=events,flat=flat),open(OUT/'bridge-native.json','w'))
print(len(frames),'native draw-time exchange frames')
