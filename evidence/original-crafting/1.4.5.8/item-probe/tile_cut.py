from plrlib import *
s=PlrStream();host_base(s)
s.dump_arr('cut','Terraria.Main','tileCut','bool')
r,_=run_named('cut_flags',s)
d=dict(r)['cut']
print(d)
