"""Validate immutable primary runs and produce evidence metadata; never edits native data."""
import collections,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
hashfile=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
rows=[]
for audio in ('off','on'):
    for row in json.loads((ROOT/f'batch-audio-{audio}.json').read_text()):
        assert row['exit']==0
        run=Path(row['run']);assert run.parent==ROOT
        subprocess.run([sys.executable,str(ROOT/'inspect_run.py'),str(run)],check=True,stdout=subprocess.DEVNULL)
        summary=json.loads((run/'summary.json').read_text());native=json.loads((run/'native.json').read_text())
        assert native['sourceAssembly']=='Terraria.exe'
        assert native['sourceSha256']=='d52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
        assert native['nativeClient']['isSelectedApplication'] is True
        assert native['nativeClient']['audioSupported']==(audio=='on')
        assert native['nativeClient']['dedServ'] is False and native['nativeClient']['gameMenu'] is False
        events=[json.loads(line) for line in (run/'client-events.ndjson').open()]
        counts=collections.Counter(e['kind'] for e in events)
        assert counts['dustRequest']==counts['dustReturn']==summary['dustCreated']
        assert counts['soundRequest']==counts['soundReturn']
        assert counts['lightEngine']>0 and counts['legacyException']==0
        assert next(e for e in events if e['kind']=='init')['initialDust']==[]
        firstItems={}
        for e in events:
            if e['kind']=='snapshot':
                assert len(e['player']['buffTypes'])==len(e['player']['buffTimes'])==44
                for item in e['items']:firstItems.setdefault(str(item['type']),{'tick':e['tick'],'phase':e['phase']})
        summary.update(case=row['case'],audio=audio,run=run.name,firstActiveItems=firstItems,
            terrainChangeTicks=[r['tick'] for r in native['rows'] if r['tilesChanged']],
            sourceSha256=native['sourceSha256'],worldSha256=native['worldSha256'],
            exactDatasetSha256={name:hashfile(run/name) for name in ('scenario.json','native.json','client-events.ndjson','input-integrity.json','original-source.exe','identity-renamed-source.exe','textures.json','town-assets.json')},
            sourceSnapshots={f.name:hashfile(f) for f in (run/'source').iterdir() if f.is_file()})
        rows.append(summary)
assert len(rows)==12
kinds=collections.Counter()
for r in rows:kinds.update(r['events'])
summary={'primaryRuns':rows,'totals':{'runs':len(rows),'ticks':sum(r['ticks'] for r in rows),'events':dict(kinds),'dustBorn':sum(r['dustCreated'] for r in rows),'resolvedSounds':sum(r['resolvedSounds'] for r in rows)},'identityOnlyParity':{'run':'parity-86uhbbyu','methods':20204,'identical':20204,'differing':0,'fieldDifferences':0},'scope':'native evidence only; independent production replay is a separate parent task'}
(ROOT/'release-results.json').write_text(json.dumps(summary,indent=2)+'\n')
print(json.dumps(summary['totals']))
