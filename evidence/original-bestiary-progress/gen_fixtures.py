"""Fixtures: bestiary sections of real world files (read-only parse) and synthetic sections. Expected values come only from the native capture."""
import sys,json,base64,random,struct,glob,os,hashlib
sys.dont_write_bytecode=True
sys.path.insert(0,'~/Documents/ChatGPT/Lean4Terria/.lake/original-item-sorting/1.4.5.8/harness/tools')
import wld_probe as w
HARNESS='~/Documents/ChatGPT/Lean4Terria/.lake/original-item-sorting/1.4.5.8/harness/source/seed42_small.wld'
db=json.load(open(sys.argv[2]))['database']
ids=set()
def collect(p):
    k=p['kind']
    if 'CommonEnemy' in k or 'Critter' in k and 'Gold' not in k or 'TownNPC' in k or 'Salamander' in k:ids.add(p['_persistentIdentifierToCheck'])
    if 'Gold' in k:ids.add(p['_goldCritterPersistentId']);ids.update(p['_normalCritterPersistentId'])
    for q in p.get('_providers',[]):collect(q)
for e in db['entries']:collect(e)
ids=sorted(ids)
kinds={}
for e in db['entries']:
    k=e['kind']
    def tag(p):
        kk=p['kind']
        if 'CommonEnemy' in kk:kinds.setdefault('kill',set()).add(p['_persistentIdentifierToCheck'])
        elif 'TownNPC' in kk:kinds.setdefault('town',set()).add(p['_persistentIdentifierToCheck'])
        elif kk.startswith('Critter'):kinds.setdefault('sight',set()).add(p['_persistentIdentifierToCheck'])
        elif 'Gold' in kk:kinds.setdefault('sight',set()).update([p['_goldCritterPersistentId']]+p['_normalCritterPersistentId'])
        elif 'Salamander' in kk:kinds.setdefault('kill',set()).add(p['_persistentIdentifierToCheck'])
        for q in p.get('_providers',[]):tag(q)
    tag(e)
kill=sorted(kinds['kill']);town=sorted(kinds['town']);sight=sorted(kinds['sight'])
need={}
for e in db['entries']:
    def nd(p):
        if 'CommonEnemy' in p['kind'] or 'Salamander' in p['kind']:need[p['_persistentIdentifierToCheck']]=(p['_killCountNeededToFullyUnlock'],p.get('_quickUnlock',False))
        for q in p.get('_providers',[]):nd(q)
    nd(e)
def s7(n):
    out=bytearray()
    while True:
        b=n&0x7f;n>>=7
        if n:out.append(b|0x80)
        else:out.append(b);break
    return bytes(out)
def wstr(x):b=x.encode();return s7(len(b))+b
def section(kills,sights,chats):
    d=struct.pack('<i',len(kills))
    for n,k in kills:d+=wstr(n)+struct.pack('<i',k)
    d+=struct.pack('<i',len(sights))+b''.join(wstr(x) for x in sights)
    d+=struct.pack('<i',len(chats))+b''.join(wstr(x) for x in chats)
    return d
F=[]
def add(name,world_id,data,source=None,version=326):F.append({'name':name,'worldId':world_id,'version':version,'section':base64.b64encode(data).decode(),**({'source':source} if source else {})})
# real worlds (read-only): section 8 = bestiary
paths=sorted(glob.glob(os.path.expanduser('~/Library/Application Support/Terraria/Worlds/*.wld*')))+[HARNESS]
for p in paths:
    try:
        raw=open(p,'rb').read();r=w.R(raw);h=w.parse_file_header(r)
        r.p=h['section_offsets_raw'][0];r.str();r.str();r.u64();r.raw(16);wid=r.i32()
        if h['version']==326:
            r.p=h['section_offsets_raw'][0];assert w.parse_world_header(r)[0]['worldId']==wid
        o=h['section_offsets_raw'];sec=raw[o[8]:o[9]]
        add('real-v%d-%s'%(h['version'],hashlib.sha256(raw).hexdigest()[:12]),wid,sec,{'sha256':hashlib.sha256(raw).hexdigest(),'bytes':len(raw),'sectionCount':h['section_count']},h['version'])
    except Exception as e:
        print('skip',os.path.basename(p),e)
rng=random.Random(20261119)
add('empty',1,section([],[],[]));add('empty-world0',0,section([],[],[]))
# threshold boundaries for every kill-unlocked id kind of need
for needed in sorted({v[0] for v in need.values()}):
    for kills in sorted({0,1,needed//5-1,needed//5,needed//2-1,needed//2,needed-1,needed,needed+1,2**31-1,-1}):
        some=[n for n in kill if need[n][0]==needed][:40]
        add(f'kills-{needed}-{kills}',rng.randint(1,10**8),section([(n,kills) for n in some],[],[]))
# quick unlock: one kill of every id
add('one-kill-each',7,section([(n,1) for n in kill],[],[]))
# random trackers (duplicates, unknown names, many worlds)
for k in range(150):
    kills=[(n,rng.choice([0,1,2,5,9,10,11,24,25,26,49,50,51,1000])) for n in rng.sample(kill,rng.randint(0,len(kill)))]
    if rng.random()<.3:kills+=[(n,rng.randint(0,60)) for n in rng.sample(kill,5)]
    kills+=[(f'Unknown{rng.randint(0,9)}',rng.randint(0,100)) for _ in range(rng.randint(0,3))]
    sights=rng.sample(sight,rng.randint(0,len(sight)))+(rng.sample(sight,3) if rng.random()<.2 else [])
    chats=rng.sample(town,rng.randint(0,len(town)))
    add(f'random-{k}',rng.choice([rng.randint(0,2**31-1),rng.randint(0,100),-rng.randint(1,1000)]),section(kills,sights,chats))
# gold critters: with/without any gold critter sighted; salamander family for many world ids
gold=[x for x in sight if x.startswith('Gold') or x=='SquirrelGold']
for k,g in enumerate(gold):
    add(f'gold-{g}',5,section([],[g],[]));add(f'gold-normal-only-{k}',5,section([],[x for x in sight if not x.startswith('Gold') and x!='SquirrelGold'][:5],[]))
add('gold-all',5,section([],gold,[]))
for wid in list(range(0,60))+[rng.randint(1,2**31-1) for _ in range(60)]:
    fam=['Crawdad','GiantShelly','Salamander','Salamander2','Salamander3','Salamander4','Salamander5','Salamander6','Salamander7','Salamander8','Salamander9','Crawdad2','GiantShelly2']
    present=[n for n in fam if n in need]
    kills=[(n,rng.choice([0,3,10,25,49,50])) for n in present if rng.random()<.8]
    add(f'cavern-{wid}',wid,section(kills,[],[]))
# malformed: truncated / negative counts / huge string length
good=section([('Zombie',50)],['Bunny'],['Guide'])
for cut in (0,3,4,8,12,len(good)-1):add(f'truncated-{cut}',3,good[:cut])
for L in (126,127,128,129,300,16384):
    nm='L'*L
    add(f'long-name-{L}',3,section([('Zombie',1),(nm,5),('Bunny',2)],['Bunny',nm],['Guide']))
    add(f'long-sight-name-{L}',3,section([],[nm,'Bunny','Squirrel'],['Guide',nm]))
add('negative-counts',3,struct.pack('<iii',-1,-5,-3))
add('trailing-bytes',3,good+b'\x01\x02\x03')
json.dump({'fixtures':F},open(sys.argv[1],'w'))
print(len(F),'fixtures')
