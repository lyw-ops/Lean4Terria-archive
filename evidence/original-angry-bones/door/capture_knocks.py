"""Execute the actual client KillTile(fail=true), including sounds and dust.

dedServ is disabled only around KillTile. No GPU or desktop window is needed.
Both Main.rand and WorldGen.genRand are captured in full around each hit.
"""
import json
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).resolve().parent))
from capture import arena, geometries, mark, SMALL, X, Y
from base_probe import load_world, make_host, add_instrumentation
from safeio import WORLD, exclusive, private_run, native_process

def capture():
    with private_run('knocks') as (run,_):
        print(run,flush=True)
        world=run/'dungeon.wld';exclusive(world,WORLD.read_bytes())
        s=load_world(world)
        s.setf('Main','gameMenu','bool',False)
        s.setf('Main','mapEnabled','bool',False)
        s.setf('Main','screenPosition','vec2',(X*16-400,Y*16-400))
        s.setf('Main','screenWidth','i32',1120);s.setf('Main','screenHeight','i32',704)
        tests=[]
        for style in range(54):
            for row in range(3):
                i=len(tests);tests.append(dict(style=style,row=row))
                arena(s,style,1)
                s.dump2(f'{i}.before',*SMALL)
                mark(s,i)
                s.callm2('rng','static','ProbeDoorRandom',[('i32',2*i)],static_type='Terraria.Main')
                s.setf('Main','dedServ','bool',False)
                s.callm2('knock','static','KillTile',[('i32',X),('i32',Y-3+row),('bool',True),('bool',False),('bool',False)],static_type='Terraria.WorldGen')
                s.setf('Main','dedServ','bool',True)
                s.callm2('rng','static','ProbeDoorRandom',[('i32',2*i+1)],static_type='Terraria.Main')
                s.dump2(f'{i}.after',*SMALL)
        host=make_host(run);add_instrumentation(run,host)
        raw,log=native_process(host,run,s.end())
        flat={k:v['ret'] if isinstance(v,dict) and 'ret'in v else v for k,v in s.decode(raw)}
        lines=iter(log.splitlines());current=-1;random={};events={}
        lengths={-460010:3,-460011:1,-460020:5,-460030:6,-460040:1,-460041:1,
                 -460050:2,-460051:1,-460060:1,-460061:1,-140012:2,-140013:3}
        for line in lines:
            if line=='-460000':current=int(next(lines));events[current]=[]
            elif line=='-460070':
                index=int(next(lines));random[index]=[int(next(lines)) for _ in range(114)]
            elif line in tuple(map(str,lengths)):
                code=int(line);args=[int(next(lines))for _ in range(lengths[code])]
                if current>=0:events[current].append([code,*args])
        for i,test in enumerate(tests):
            before=geometries(flat,f'{i}.before',SMALL);after=geometries(flat,f'{i}.after',SMALL)
            def semantic(t):return t[:8]+(t[8:10]if t[10]and t[2]in[10,11]else[None,None])+t[10:]
            assert list(map(semantic,before))==list(map(semantic,after)),(i,'failed hit changed door or tile semantics')
            assert random[2*i]==random[2*i+1],(i,'failed hit changed either complete RNG')
            sounds=[e for e in events[i]if e[0]==-460030]
            locked=test['style']==11
            assert sounds==([]if locked else[[-460030,0,X*16,(Y-3+test['row'])*16,1,1065353216,0]]),(i,sounds)
            assert [e for e in events[i]if e[0]==-460041]==([]if locked else[[-460041,3]]),(i,events[i])
            assert [e for e in events[i]if e[0]==-460051]==([]if locked else[[-460051,6000]]*3),(i,events[i])
            assert not [e for e in events[i]if e[0]in [-460060,-140012,-140013]],(i,events[i])
            test.update(events=events[i],mainAndGenRngBefore=random[2*i],mainAndGenRngAfter=random[2*i+1],
                        tilesSemanticAndDoorFramesUnchanged=True,normalFrameChanges=[dict(before=a,after=b)for a,b in zip(before,after)if a!=b])
        exclusive(run/'native.json',json.dumps(dict(version='1.4.5.8',tests=tests),separators=(',',':')).encode())
        print('PASS',len(tests),'real client failed door hits: unlocked sound 0 / three no-dust attempts, locked silent, tile semantics and door frames unchanged, both full RNG states unchanged',flush=True)

if __name__=='__main__':capture()
