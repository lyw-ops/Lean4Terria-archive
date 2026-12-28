"""Generate Lean4Terria/OriginalBestiaryProgress/Database.lean from a real native capture's database dump."""
import json,sys
from pathlib import Path
d=json.load(open(sys.argv[1]))['database']
def q(s):return json.dumps(s)
def prov(p):
    k=p['kind']
    if k=='CommonEnemyUICollectionInfoProvider':return f'.common {q(p["_persistentIdentifierToCheck"])} {str(p["_quickUnlock"]).lower()} {p["_killCountNeededToFullyUnlock"]}'
    if k=='CritterUICollectionInfoProvider':return f'.critter {q(p["_persistentIdentifierToCheck"])}'
    if k=='TownNPCUICollectionInfoProvider':return f'.town {q(p["_persistentIdentifierToCheck"])}'
    if k=='GoldCritterUICollectionInfoProvider':return f'.gold {q(p["_goldCritterPersistentId"])} #[{", ".join(q(x) for x in p["_normalCritterPersistentId"])}]'
    if k=='HighestOfMultipleUICollectionInfoProvider':return f'.highest {p["_mainProviderIndex"]} #[{", ".join("("+prov(x)+")" for x in p["_providers"])}]'
    if k=='SalamanderShellyDadUICollectionInfoProvider':return f'.salamander {q(p["_persistentIdentifierToCheck"])} {p["_killCountNeededToFullyUnlock"]}'
    raise Exception(k)
credit={c['netId']:c['id'] for c in d['credit']}
out=['import Lean4Terria.OriginalBestiaryProgress.Provider','','/-! GENERATED from the real Main.BestiaryDB of desktop Terraria 1.4.5.8 (546 entries) by','`.lake/original-bestiary-progress/gen_db.py`; do not edit by hand. -/','namespace Lean4Terria.OriginalBestiaryProgress.Database','',
 'def entries : Array Provider := #[']
out+=['  '+prov(p)+(',' if i<len(d['entries'])-1 else '') for i,p in enumerate(d['entries'])]
out+=[']','','/-- `NPCID.Sets.GoldCrittersCollection` resolved through `ContentSamples.NpcBestiaryCreditIdsByNpcNetIds`. -/',
 'def goldCreditIds : Array String := #['+', '.join(q(x) for x in d['goldCredits'])+']','',
 '/-- `ContentSamples.NpcBestiaryCreditIdsByNpcNetIds` for every net id `NPC.cavernMonsterType` can hold (494..506). -/',
 'def cavernCreditIds : Array (Nat × String) := #['+', '.join(f'({n}, {q(credit[n])})' for n in range(494,507))+']','','end Lean4Terria.OriginalBestiaryProgress.Database','']
Path(sys.argv[2]).write_text('\n'.join(out))
print(len(d['entries']),'entries')
