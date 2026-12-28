from pathlib import Path
import json, struct, sys
probe,out = map(Path,sys.argv[1:])
suites=[]
tile_ids = {18,19,187}
def tile(atom):
 if atom == '.':return [0,-1,-1]
 t,fx=atom.split('@')
 return [int(t),*map(int,fx.split(','))]
def bits(nums):return [struct.unpack('<I',struct.pack('<f',x))[0] for x in nums]
for path in sorted((probe/'work').glob('*.json')):
 if not path.stem.startswith(('bench_','remove_','platform_')):continue
 d=json.load(path.open())
 if 'ticks' not in d:continue
 a,b,c,e=d['box']
 init=[[*map(int,k.split(',')),*tile(v)] for k,v in d['box_before'].items()]
 frames=[]
 for t in d['ticks']:
  updates=[[*map(int,k.split(',')),*tile(v[1])] for k,v in t['tiles_changed'].items()
      if any(tile(x)[0] in tile_ids for x in v)]
  only='platform_pass_through'==path.stem and t['t']>=103
  frames.append(dict(frame=t['t'],keys=t['keys'],pos=bits(t['pos']),vel=bits(t['vel']),
      selected=t['selectedItem'], target=t['mouse_tile'], animation=t['itemAnimation'], time=t['itemTime'],
      inventory=[[i,j,n] for i,j,n,p in t['inventory'] if i<50 and n>0], edits=updates,
      compareMotion=only))
 suites.append(dict(name=path.stem,box=d['box'],board=init,frames=frames))
station=json.load((probe/'work'/'station_sweep.json').open())
out.write_text(json.dumps(dict(suites=suites,station=[dict(pos=bits(t['position']),found=t['adjTile18'])
 for t in station['samples']],stationTiles=[2060,2061,295]),separators=(',',':')))
