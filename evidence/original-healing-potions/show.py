import json,glob,os,sys
f=max(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)),'potion-*/native.json')),key=os.path.getmtime)
d=json.load(open(f))
if __name__=='__main__':
    print(f)
    for s in d['scenarios']:
        print('##',s['name'])
        for st in s['steps']:
            p=st['snapshot']['player'];print(' ',st['op'],st.get('result'),(st.get('error') or '')[:200],json.dumps(st['events'])[:400],'life',p['statLife'],'mana',p['statMana'],'pd',p['potionDelay'],[(a,b) for a,b in zip(p['buffType'],p['buffTime']) if a],'idx',st['snapshot']['random']['index'],'smp',st['snapshot']['samples'])
