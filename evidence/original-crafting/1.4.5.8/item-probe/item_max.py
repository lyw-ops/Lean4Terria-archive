from plrlib import *
s=PlrStream();host_base(s)
n=6196
s=PlrStream();host_base(s);s.new_player()
s.defsnap([('item0','type','i32'),('item0','maxStack','i32'),('item0','useStyle','i32')])
for i in range(1,n):
    s.callm('set','item0','SetDefaults',[('i32',i),('null',None)])
    s.snap(str(i))
r,_=run_named('defaults_all',s)
values=[(int(t),v['item0.type'],v['item0.maxStack'],v['item0.useStyle']) for t,v in r if t.isnumeric()]
json.dump(values,open(os.path.join(HERE,'item-max.json'),'w'))
print('count',n,'found',len(values))
