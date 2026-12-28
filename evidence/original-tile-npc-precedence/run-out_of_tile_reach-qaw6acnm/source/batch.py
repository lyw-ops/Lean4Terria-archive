import subprocess,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
CASES=['first_overlap','previous_bubble','tile_air','npc_air_target','candle_without_overlap','held_move_into_npc','out_of_tile_reach','multiple_updates_one_draw','zero_update_draws','zero_update_hover_exit','already_talking','two_updates_held']
rows=[]
for case in CASES:
 log=ROOT/(case+'.log')
 with log.open('w') as out:r=subprocess.run([sys.executable,str(ROOT/'capture.py'),case],stdout=out,stderr=subprocess.STDOUT)
 lines=log.read_text().splitlines();run=next((l.removeprefix('capturing ') for l in lines if l.startswith('capturing ')),None)
 row=dict(case=case,exitCode=r.returncode,run=run,log=str(log));rows.append(row);(ROOT/'batch-results.json').write_text(json.dumps(rows,indent=2)+'\n');print(json.dumps(row),flush=True)
 if r.returncode:raise SystemExit(r.returncode)
