"""Declared native fixtures for the potion leaf. Only inputs/operations are declared here; every expected value is captured from the real desktop methods."""
import json,random,sys
HEAL={5:15,28:50,126:30,188:100,226:90,227:90,499:150,1134:80,1912:80,2314:120,3001:70,3544:200,5496:180}
MANA={110:50,189:100,500:200,2209:400}
FILL=[2,3,8,9,40,71,72,73,74]
S=[]
def T(n,tail=True):
    return [{'op':'tick','skip':True}]*(n-1)+[{'op':'tick'}] if n>0 else []
def sc(name,spec,steps):S.append({'name':name,'spec':spec,'steps':[{'op':o} if isinstance(o,str) else o for o in steps]})
H=lambda:[ 'getHeal','heal','getHeal','tick','heal']
# A. one potion type at boundary missing-life values
for t,h in HEAL.items():
    for k,m in enumerate([1,h-1,h,h+1,400]):
        if m<1 or m>499:continue
        sc(f'single-heal-{t}-missing{m}',{'seed':100+t+k,'life':500-m,'lifeMax':500,'inv':[[5,t,2]]},H()+['heal'])
# B. restoration potion (227) special diff handling beside others
for m in [20,30,31,59,60,61,89,90,91,119,120,121,200,300]:
    sc(f'restoration-vs-others-missing{m}',{'seed':900+m,'life':500-m,'lifeMax':500,'inv':[[0,28,3],[1,227,2],[2,188,1],[3,226,1],[4,499,1]]},['getHeal','heal','getHeal','heal'])
    sc(f'restoration-only-missing{m}',{'seed':950+m,'life':500-m,'lifeMax':500,'inv':[[7,227,1]]},['getHeal','heal'])
# C. random inventories
rng=random.Random(20261119)
for i in range(140):
    n=rng.randint(1,7);slots=rng.sample(range(58),n+3);inv=[];used=slots[:n]
    for s in used:
        inv.append([s,rng.choice(list(HEAL)),rng.choice([0,1,1,2,3,9])])
    for s in slots[n:]:inv.append([s,rng.choice(FILL+list(MANA)),rng.randint(1,20)])
    void=rng.random()<0.4;bank=[]
    if void:
        inv=[e for e in inv if e[0]!=30]+[[30,4131,1]]
    if rng.random()<0.6:
        for s in rng.sample(range(40),rng.randint(1,4)):bank.append([s,rng.choice(list(HEAL)+list(MANA)),rng.choice([0,1,2,5])])
    life=rng.randint(1,499);lm=rng.choice([500,400,300,100,40])
    life=min(life,lm-1)
    steps=['getHeal','heal',{'op':'set','field':'statLife','value':max(1,life-rng.randint(0,50))},'heal','tick','getHeal','heal','getMana','mana']
    sc(f'random-heal-{i}{"-void" if void else ""}',{'seed':rng.randint(1,10**6),'life':life,'lifeMax':lm,'mana':rng.randint(0,200),'manaMax':rng.choice([20,100,200]),'inv':inv,'bank':bank},steps)
# D. gates
base={'seed':7,'life':100,'lifeMax':500,'mana':10,'manaMax':200,'inv':[[2,188,3],[3,189,3],[4,28,2],[5,110,2]]}
def gate(name,**kw):
    s=dict(base);s.update(kw);sc('gate-'+name,s,['getHeal','heal','getMana','mana','tick','heal','mana'])
gate('none');gate('full-life',life=500);gate('full-mana',mana=200);gate('full-both',life=500,mana=200)
gate('cursed',cursed=True);gate('frozen',frozen=True);gate('webbed',webbed=True);gate('stoned',stoned=True);gate('dead',dead=True);gate('noItems',noItems=True);gate('pending',pending=True)
gate('potion-sick',potionDelay=50,buffs=[[21,50]]);gate('sick-expiring',potionDelay=2,buffs=[[21,2]]);gate('sick-expiring1',potionDelay=1,buffs=[[21,1]])
gate('delay-field-only',potionDelay=5);gate('buff-only-no-field',buffs=[[21,5]])
gate('no-potions',inv=[[2,2,10],[3,3,5]]);gate('pool-full',busy=100);gate('pool-99',busy=99);gate('pool-1',busy=1)
gate('life-1-below',life=499);gate('mana-1-below',mana=199)
sc('gate-pending-set-midway',dict(base),['heal','set:pending'.replace('set:pending','tick'),{'op':'set','field':'pending','value':True},'heal','mana',{'op':'set','field':'pending','value':False},'mana'])
# E. void bag
for i,(inv_extra,bank,label) in enumerate([
    ([[30,4131,1]],[[0,28,2]],'void-bank-only'),([[30,4131,1]],[[0,188,2],[1,499,2]],'void-bank-best'),
    ([[30,4131,1],[1,28,1]],[[0,499,2]],'void-bank-bigger-than-inventory'),([[1,188,1]],[[0,499,2]],'no-void-bank-ignored'),
    ([[30,4131,0]],[[0,188,2]],'void-bag-stack0-ignored'),([[30,4131,1],[1,188,1]],[[0,188,2]],'void-tie-prefers-inventory'),
    ([[30,4131,1]],[[0,110,2],[1,189,1]],'void-mana-bank-first'),([[30,4131,1],[2,189,1]],[[0,110,2]],'void-mana-inventory-first')]):
    sc('void-'+label,{'seed':300+i,'life':300,'lifeMax':500,'mana':3,'manaMax':200,'inv':inv_extra,'bank':bank},['getHeal','heal','getMana','mana','getHeal','heal'])
# F. mana selection order and effect
for i,order in enumerate([[110,189],[189,110],[500,189,110],[2209,500],[189,189],[110]]):
    inv=[[10+3*k,t,2] for k,t in enumerate(order)]
    for mana in (0,150,199,200):
        sc(f'mana-order-{i}-mana{mana}',{'seed':400+i,'life':400,'lifeMax':500,'mana':mana,'manaMax':200,'inv':inv},['getMana','mana','getMana','mana','tick','mana'])
sc('mana-over-cap',{'seed':5,'life':400,'lifeMax':500,'mana':190,'manaMax':200,'inv':[[3,2209,1]]},['mana','mana'])
sc('mana-sick-carry',{'seed':6,'life':400,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,189,5]]},['mana','tick','mana','tick','tick','mana'])
sc('mana-while-potion-sick',{'seed':8,'life':300,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,28,3],[4,189,3]]},['heal','mana','heal','mana','tick','mana'])
sc('mana-with-existing-manasick',{'seed':9,'life':300,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[4,189,3]],'buffs':[[94,100]]},['mana','tick','mana'])
# G. mana heat operation and QuickMana non-use of heat
for t in [189,500,2209,110,28,0,3544]:
    for pre in (0,1):
        sc(f'heat-{t}-pre{pre}',{'seed':500+t,'life':400,'lifeMax':500,'mana':50,'manaMax':200,'inv':[[3,189,3]],'buffs':[[396,40]] if pre else []},[{'op':'heat','type':t},'tick',{'op':'heat','type':t}])
sc('heat-then-quickmana',{'seed':1,'life':400,'lifeMax':500,'mana':50,'manaMax':200,'inv':[[3,189,3],[4,500,3]]},[{'op':'heat','type':189},'mana','tick','mana',{'op':'heat','type':500}])
# H. direct ApplyPotionDelay / ApplyLifeAndOrMana
for t in [5,227,126,1912,3001,28,3544,0]:
    for ps in (False,True):
        for buffs,name in (([],'empty'),([[21,900]],'sick'),([[21,5000]],'sicklong')):
            sc(f'delay-{t}-pstone{int(ps)}-{name}',{'seed':600+t,'life':200,'lifeMax':500,'pStone':ps,'buffs':buffs},[{'op':'delay','type':t},'tick'])
for t in list(HEAL)+list(MANA):
    for busy in (0,100):
        sc(f'life-{t}-pool{busy}',{'seed':700+t,'life':200,'lifeMax':500,'mana':20,'manaMax':200,'busy':busy},[{'op':'life','type':t},{'op':'life','type':t}])
for seed in range(40):
    sc(f'strange-brew-{seed}',{'seed':8000+seed,'life':200,'lifeMax':500,'inv':[[3,3001,3]]},['heal','tick','tick',{'op':'set','field':'statLife','value':150},'heal'])
sc('strange-brew-immune-carry',{'seed':77,'life':100,'lifeMax':500,'inv':[[3,3001,3]],'immune':True,'immuneTime':30,'hurt':[10,20,30,40,50,60]},['heal']+T(5))
# N. full buff table and debuff ordering
# buffs whose UpdateBuffs effects leave every compared field unchanged (found natively: safe-probe.json / safe-buffs.json)
nondebuff=[b for b in json.load(open('safe-buffs.json')) if b>=200 and b!=383][:44]
sc('buff-table-full-nondebuff',{'seed':11,'life':200,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,3],[4,189,3]],'buffs':[[b,5000] for b in nondebuff[:44]]},['heal','mana','tick','mana'])
sc('buff-table-full-with-debuffs',{'seed':12,'life':200,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,3],[4,189,3]],'buffs':[[20,5000],[22,5000]]+[[b,5000] for b in nondebuff[:42]]},['heal','mana','tick'])
sc('buff-table-debuff-first',{'seed':13,'life':200,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,3],[4,189,3]],'buffs':[[20,5000],[1,5000],[22,5000],[2,5000]]},['heal','mana','tick','mana'])
sc('buff-honey-item',{'seed':14,'life':200,'lifeMax':500,'inv':[[3,1134,3]]},['heal','tick','heal'])
sc('buff-honey-existing-longer',{'seed':15,'life':200,'lifeMax':500,'inv':[[3,1134,3]],'buffs':[[48,5000]]},['heal'])
sc('buff-honey-existing-shorter',{'seed':16,'life':200,'lifeMax':500,'inv':[[3,1134,3]],'buffs':[[48,100]]},['heal'])
# P. achievement for bottled honey with breath 0
sc('achievement-126-breath0',{'seed':17,'life':200,'lifeMax':500,'inv':[[3,126,2]]},[{'op':'set','field':'breath','value':0},'heal'])
sc('achievement-126-breath200',{'seed':18,'life':200,'lifeMax':500,'inv':[[3,126,2]]},['heal'])
# Q. stack deletion at edge slots
for slot in (0,1,9,10,56,57,58):
    sc(f'stack-delete-slot{slot}',{'seed':19,'life':200,'lifeMax':500,'inv':[[slot,188,1]]},['heal'])
# K. full cooldown timelines (ticks are compact snapshots)
def timeline(name,item,pst,probe_ticks,mana=False):
    steps=[]
    prev=0
    steps.append('heal')
    for tk in probe_ticks:
        steps += T(tk-prev);prev=tk
        steps += [{'op':'set','field':'statLife','value':100},'heal']
    sc(name,{'seed':2000+item,'life':100,'lifeMax':500,'pStone':pst,'inv':[[3,item,9]],'bank':[]},steps)
for item,cd in [(188,3600),(227,2700),(5,1800),(1912,2400)]:
    for pst in (False,True):
        end=int(cd*(0.75 if pst else 1))
        timeline(f'cooldown-{item}-pstone{int(pst)}',item,pst,[1,end-2,end-1,end,end+1,end+2])
timeline('cooldown-3001-a',3001,False,[1,2400,3000,4200,4201])
sc('cooldown-both-interleaved',{'seed':2100,'life':100,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,9],[4,189,9]]},['heal','mana']+T(30)+[{'op':'set','field':'statLife','value':50},'heal','mana']+T(3600)+[{'op':'set','field':'statLife','value':50},'heal','mana'])
# missing real font: NewText fails after sound/buff/life changes; the stack stays
for t in (188,189,3001,5):
    for press in ('heal','mana'):
        if (t in (188,3001,5))!=(press=='heal'):continue
        sc(f'missing-font-{press}-{t}',{'seed':3000+t,'life':200,'lifeMax':500,'mana':0,'manaMax':200,'missingFont':True,'inv':[[3,t,2]]},[press,press,'tick',press])
sc('missing-font-life-op',{'seed':3100,'life':200,'lifeMax':500,'mana':0,'manaMax':200,'missingFont':True},[{'op':'life','type':189},{'op':'life','type':188}])
# crowd-control buffs set the flags in UpdateBuffs (and stop the quick keys only after the next tick)
for cc in (47,149,156):
    sc(f'cc-buff-{cc}',{'seed':3200+cc,'life':100,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,3],[4,189,3]],'buffs':[[cc,3]]},['heal','mana','tick','heal','mana','tick','tick','tick','heal','mana'])
sc('cursed-buff-23',{'seed':3300,'life':100,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,188,3],[4,189,3]],'buffs':[[23,4]]},['heal','mana','tick','heal','mana','tick','tick','tick','heal','mana'])
sc('hunger-buffs-mushroom',{'seed':3400,'life':100,'lifeMax':500,'inv':[[3,5,3]],'buffs':[[332,5000],[1,500],[333,100]]},['heal','tick'])
sc('hunger-buffs-eggnog',{'seed':3401,'life':100,'lifeMax':500,'inv':[[3,1912,3]],'buffs':[[334,5000],[1,500]]},['heal','tick'])
# manaPotionDelay is only ever set by a debug option in the shipped game; declared directly here to exercise the gate and its countdown
sc('mana-potion-delay-gate',{'seed':3500,'life':300,'lifeMax':500,'mana':0,'manaMax':200,'inv':[[3,189,5],[4,28,2]]},[{'op':'set','field':'manaPotionDelay','value':3},'mana','getMana','heal']+T(2)+['mana']+T(1)+['mana','mana'])
json.dump({'scenarios':S},open(sys.argv[1] if len(sys.argv)>1 else 'scenarios.json','w'))
print(len(S),'scenarios')
