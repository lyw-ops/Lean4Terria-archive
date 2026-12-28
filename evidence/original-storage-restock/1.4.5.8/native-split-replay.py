from pathlib import Path
import json,sys
from uilib import *
out=Path(sys.argv[1])

def snap_cursor(s, tag):
    s.mouseitem(tag)
    sf2reg(s,'Terraria.Main','mouseItem')
    regf(s,'favorited')
    s.callm2(tag+'.fav','reg','ToString',[],ret='str')

def snap_slot(s, holder, tag):
    for field in ('stack','favorited'):
        if isinstance(holder,int): chest_item_reg(s,holder,0)
        else: player_reg(s); regf(s,holder); regf(s,'item'); regidx(s,0)
        regf(s,field)
        s.callm2(tag+'.'+field,'reg','ToString',[],ret='str')

def case(name, opener, n, src_count, src_fav, cursor, cursor_fav, mask):
    f,h=opener([],[(0,8,src_count,0,src_fav)],'root_split_'+name)
    s=f.s
    if cursor[0]:
        s.setmouse(*cursor)
        sf2reg(s,'Terraria.Main','mouseItem')
        regsetf(s,'favorited','bool',cursor_fav)
    s.setf('player','itemAnimation','i32',0)
    s.getf('chest','player','chest','i32')
    count=src_count
    cursor_count=cursor[1]
    cooldown=0; pace=7; draws=0; advances=0; extra=0; previous_down=False
    rows=[]
    for t in range(n):
        held,over=mask(t)
        # Main.DoDraw IL_01d0..029d. Font and graphics are absent in the headless host;
        # only the draw clock is transcribed here. Slot operations execute in Terraria.
        if cooldown==0:
            pace=7; draws=0; advances=0; extra=0
        else:
            draws+=1
            threshold={7:30,6:25,5:20,4:15,3:10,2:5}[pace]
            if draws>=threshold:
                pace-=1
                if pace<2: pace=2; extra+=1
                if advances<10: extra=0
                advances+=1; draws=0
        s.setf('Main','mouseRight','bool',held)
        s.setf('Main','mouseRightRelease','bool',not previous_down)
        for k,v in [('stackSplit',cooldown),('stackDelay',pace),('superFastStack',extra)]:
            s.setf('Main',k,'i32',v)
        if over:
            if isinstance(h,int): chest_reg(s,h); context=3
            else: player_reg(s); regf(s,h); context=32
            regf(s,'item')
            s.callm2('move','static','RightClick',[('reg',None),('i32',context),('i32',0)],
                static_type='Terraria.UI.ItemSlot')
        tag=f'f{t}'
        s.gets(tag+'.cool','Terraria.Main','stackSplit','i32')
        snap_slot(s,h,tag)
        snap_cursor(s,tag)
        row=dict(held=held,over=over)
        if held and over and cooldown<=1 and count and cursor[0] in (0,8):
            amount=min(extra+1,count,9999-cursor_count)
            if amount:
                count-=amount
                cursor_count+=amount
                cooldown=30 if cooldown==0 and amount==1 else pace
        cooldown=max(0,cooldown-1) if held else 0
        previous_down=held
        rows.append(row)
    f.run()
    r=dict(f.res)
    assert r['chest']==(h if isinstance(h,int) else -5),r['chest']
    for t,row in enumerate(rows):
        tag=f'f{t}'
        row.update(clock=r[tag+'.cool'],slot=int(r[tag+'.stack']['ret']),
                   slotFavorite=r[tag+'.favorited']['ret']=='True',
                   mouse=list(r[tag]),mouseFavorite=r[tag+'.fav']['ret']=='True')
    return dict(source=src_count,sourceFavorite=src_fav,cursor=cursor,cursorFavorite=cursor_fav,frames=rows)

cases={
    'accelerate_and_release':case('accelerate',open_dresser21,230,999,False,(0,0),False,
        lambda t:(t<190 or t>=197,True)),
    'pause_over_same_slot':case('leave_hover',open_dresser21,90,100,False,(0,0),False,
        lambda t:(t<80,t<5 or t>=49)),
    'void_favorite_last':case('favorite',open_void_vault,17,1,True,(0,0),False,
        lambda t:(True,True)),
    'cursor_full':case('full',open_dresser21,70,50,False,(8,9998),True,
        lambda t:(True,True)),
    'cursor_incompatible':case('incompatible',open_dresser21,35,50,False,(2,1),False,
        lambda t:(True,True)),
}
(out/'native-split-replay.json').write_text(json.dumps(cases,indent=2)+'\n')
for name,c in cases.items():
    print(name,len(c['frames']),c['frames'][-1]['mouse'])
