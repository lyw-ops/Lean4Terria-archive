import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hostio import *
host, osx, work, mode = sys.argv[1:5]
F = [("player","position","vec2"),("player","velocity","vec2"),("player","direction","i32"),("player","jump","i32"),
     ("player","releaseJump","bool"),("player","justJumped","bool"),("player","controlLeft","bool"),("player","controlRight","bool"),
     ("player","controlJump","bool"),("player","maxRunSpeed","f32"),("player","runAcceleration","f32"),("player","runSlowdown","f32"),
     ("player","accRunSpeed","f32"),("player","gravity","f32"),("player","maxFallSpeed","f32"),("player","gravDir","f32"),
     ("player","jumpHeight","i32"),("player","jumpSpeed","f32"),("player","originalRunSpeed","f32"),("player","moveSpeed","f32"),
     ("player","sliding","bool"),("player","autoJump","bool"),("player","rocketRelease","bool"),("player","active","bool"),
     ("player","dead","bool"),("player","statLife","i32"),("player","wet","bool"),("player","dashDelay","i32"),("player","onWrongGround","bool")]
s = Stream(); s.info(); s.init(); s.fill(60,60,140,140)
for d in range(-20, 21): s.tile({"x":100+d,"y":100,"type":1})
s.new_player(); s.defsnap(F); s.snap("fresh")
s.setf("player","position","vec2",(1602.0,1558.0))
if mode == "h":
    s.setf("player","controlRight","bool",True)
    for i in range(3): s.call0("HorizontalMovement"); s.snap("H%d"%i)
elif mode == "j":
    s.setf("player","controlJump","bool",True); s.setf("player","releaseJump","bool",True)
    for i in range(3): s.call0("JumpMovement"); s.snap("J%d"%i)
elif mode == "u":
    s.setf("Main","dedServ","bool",True)
    for tm in sys.argv[5:]:
        if tm == "NEWMAIN": s.new_main()
        elif tm.startswith("Main::"): s.callmain(tm[6:])
        else:
            t, mm = tm.rsplit("::", 1); s.callstatic(t, mm)
    s.register(1); s.setf("player","active","bool",True); s.setf("player","controlRight","bool",True)
    for i in range(3): s.calli("Update", 1); s.snap("U%d"%i)
data, log, ok = run_host(host, osx, work, "smoke_"+mode, s.end(), check=False)
print("ok", ok); print(log[:3500])
if ok:
    for tag, v in s.decode(data):
        if isinstance(v, dict): print(tag, {k:(round(x,5) if isinstance(x,float) else x) for k,x in v.items() if not k.endswith("_bits")})
        else: print(tag, v)
