"""Actual unmodified native TileLightScanner methods, on physical copies under a write jail."""
import json, sys
from pathlib import Path
sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from safeio import RESOURCES, csc, exclusive, jailed, physical_copy, private_run, sha

EXPECTED = 'd52c7ea7e4e312d8937fd20d1f2609f0d6bd26daddf5bfab2d106ca9077103e0'
with private_run('capture') as run:
    exe = physical_copy(RESOURCES / 'Terraria.exe', run / 'Terraria.exe')
    if sha(exe) != EXPECTED:
        raise RuntimeError('Original native binary identity changed')
    fna = physical_copy(RESOURCES / 'FNA.dll', run / 'FNA.dll')
    out = run / 'corpus.json'
    with (run / 'probe.log').open('wb') as log:
        csc(run, 'MaskProbe', [fna])
        jailed(run, run / 'MaskProbe.dll', out, stdout=log)
    doc = json.loads(out.read_text())
    if not doc['rows']:
        raise RuntimeError('Empty native corpus')
    exclusive(run / 'capture.json', json.dumps({
        'runtime': doc['runtime'], 'scope': 'integer/bool native methods; no floating point or full scanner claim',
        'terrariaExeSha256': sha(exe), 'fnaSha256': sha(fna),
        'probeSourceSha256': sha(run / 'MaskProbe.cs'), 'probeDllSha256': sha(run / 'MaskProbe.dll'),
        'corpusSha256': sha(out), 'rows': len(doc['rows']), 'methods': doc['methods']}, indent=2) + '\n')
    print(run)
    print(json.dumps({'rows':len(doc['rows']), 'runtime':doc['runtime'], 'methods':doc['methods']}))
