import json, sys
d=json.load(open(sys.argv[1]))
for r in d['results']:
    if 'setupFailure' in r: print(r['name'], r['setupFailure'][:3000]); continue
    s=r['start']; print(r['name'], s['item'], s['tileRangeX'], s['tileRangeY'], s['camera'], s['underworldLayer'], s['width'], s['height'], s['pickSpeed'])
    for f in r['frames']:
        p=f['after']['player']; ev=[e['kind'] for e in f['events']]
        print(' ', f['t'], f['phase'], 'anim',p['itemAnimation'],'it',p['itemTime'],'itmax',p['itemTimeMax'],'tt',p['toolTime'],'ru',p['releaseUseItem'],'pr',p['poundRelease'],'icon',p['cursorItemIconEnabled'], ' '.join(ev[:60]), (f['failure'] or '')[:2000])
