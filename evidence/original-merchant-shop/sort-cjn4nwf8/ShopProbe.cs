using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
static class ShopProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 const BindingFlags I=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
 static Assembly game;static Type main;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static string Cut(string s,int n)=>s.Length<=n?s:s.Substring(0,n);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 // every primitive instance field of an object, floats as IEEE bits
 static object Prim(object v){switch(v){case bool b:return b;case int i:return i;case byte i:return (int)i;case sbyte i:return (int)i;case short i:return (int)i;case ushort i:return (int)i;case uint i:return (long)i;case long i:return i;case float x:return "f32:"+U(x);case double x:return "f64:"+BitConverter.DoubleToInt64Bits(x);default:return null;}}
 static SortedDictionary<string,object> Dump(object o){var d=new SortedDictionary<string,object>(StringComparer.Ordinal);for(var c=o.GetType();c!=null&&c!=typeof(object);c=c.BaseType)foreach(var f in c.GetFields(I|BindingFlags.DeclaredOnly)){var v=f.GetValue(o);var p=Prim(v);if(p!=null){d[f.Name]=p;continue;}
   if(v is Array a&&a.Rank==1&&a.Length<=80&&a.Length>0&&Prim(a.GetValue(0))!=null)d[f.Name]=a.Cast<object>().Select(Prim).ToArray();
   else if(v!=null&&v.GetType().IsEnum)d[f.Name]=v.ToString();
   else if(v is Vector2 q)d[f.Name]=new object[]{"f32:"+U(q.X),"f32:"+U(q.Y)};}
  return d;}
 static object NewItem(int type){var it=N(T("Terraria.Item"));Call(it,"SetDefaults",type);return it;}
 static float F32(JsonElement e)=>BitConverter.UInt32BitsToSingle(e.GetUInt32());
 static void SetStatic(Type t,string n,object v){var f=Field(t,n);f.SetValue(null,Convert.ChangeType(v,f.FieldType));}
 static void SetZone(object p,string n,bool v){p.GetType().GetProperty(n,F).SetValue(p,v);}
 static object ItemRow(object it){return new object[]{(int)G(it,"type"),(int)G(it,"stack"),(bool)G(it,"isAShopItem"),(bool)G(it,"buyOnce"),(int)G(it,"value"),Convert.ToInt32(G(it,"prefix")),(bool)G(it,"favorited")};}
 static JsonElement Input(string[] args)=>JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));
 static object P;
 static object NewPlayer(){var p=N(T("Terraria.Player"));S(p,"whoAmI",0);S(p,"active",true);S(p,"name","Probe");((Array)G(main,"player")).SetValue(p,0);P=p;return p;}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  string mode=args[2];
  if(mode=="survey"){
   int count=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count"));var items=new List<object>();var failures=new List<object>();
   for(int id=1;id<count;id++){try{var it=NewItem(id);var sc=Field(it.GetType(),"shopCustomPrice").GetValue(it);items.Add(new object[]{id,(int)G(it,"type"),(int)G(it,"value"),(int)G(it,"maxStack"),(int)G(it,"shopSpecialCurrency"),(bool)G(it,"buyOnce"),(bool)G(it,"isAShopItem"),sc!=null?1:0});}catch(Exception e){failures.Add(new{id,e=(e.InnerException??e).GetType().Name});}}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],items,failures});Console.WriteLine("survey: "+items.Count+" items, "+failures.Count+" failures");return;
  }
  if(mode=="stock"){
   // SetupShop(1) under declared worlds/zones/inventories
   var input=Input(args);var rows=new List<object>();var P=NewPlayer();var other=N(T("Terraria.Player"));S(other,"whoAmI",1);((Array)G(main,"player")).SetValue(other,1);
   var npcT=T("Terraria.NPC");var nets=T("Terraria.GameContent.Events.BirthdayParty");
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var w=c.GetProperty("world");
    S(main,"hardMode",w.GetProperty("hardMode").GetBoolean());S(main,"bloodMoon",w.GetProperty("bloodMoon").GetBoolean());S(main,"dayTime",w.GetProperty("dayTime").GetBoolean());
    S(main,"notTheBeesWorld",w.GetProperty("notTheBeesWorld").GetBoolean());S(main,"remixWorld",w.GetProperty("remixWorld").GetBoolean());S(main,"tenthAnniversaryWorld",w.GetProperty("tenth").GetBoolean());
    S(main,"_shouldUseWindyDayMusic",w.GetProperty("windy").GetBoolean());S(nets,"GenuineParty",w.GetProperty("party").GetBoolean());S(nets,"ManualParty",false);
    S(npcT,"downedBoss2",w.GetProperty("downedBoss2").GetBoolean());S(npcT,"downedBoss3",w.GetProperty("downedBoss3").GetBoolean());
    SetStatic(main,"worldSurface",w.GetProperty("worldSurface").GetDouble());SetStatic(main,"rockLayer",w.GetProperty("rockLayer").GetDouble());SetStatic(main,"maxTilesX",w.GetProperty("maxTilesX").GetInt32());SetStatic(main,"maxTilesY",w.GetProperty("maxTilesY").GetInt32());
    P=NewPlayer();var inv=(Array)G(P,"inventory");foreach(var e in c.GetProperty("inventory").EnumerateArray())inv.SetValue(NewItem(e[1].GetInt32()),e[0].GetInt32());
    foreach(var z in c.GetProperty("zones").EnumerateObject())SetZone(P,z.Name,z.Value.GetBoolean());
    S(P,"width",20);S(P,"height",42);var pos=(Microsoft.Xna.Framework.Vector2)G(P,"position");pos.X=F32(c.GetProperty("x"));pos.Y=F32(c.GetProperty("y"));S(P,"position",pos);
    // town NPCs for the pylon check
    var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(npcT);S(n,"active",false);npcs.SetValue(n,k);}
    int enough=c.GetProperty("npcs").GetInt32();for(int k=0;k<enough;k++){var n=N(npcT);Call(n,"SetDefaults",k==0?17:18);S(n,"active",true);S(n,"homeless",false);S(n,"homeTileX",c.GetProperty("homeX").GetInt32());S(n,"homeTileY",c.GetProperty("homeY").GetInt32());var npos=(Microsoft.Xna.Framework.Vector2)G(n,"position");npos.X=F32(c.GetProperty("x"));npos.Y=F32(c.GetProperty("y"));S(n,"position",npos);npcs.SetValue(n,k);}
    var chest=N(T("Terraria.Chest"),0,0,0,false,40);string failure=null;try{C(chest.GetType(),chest,"SetupShop",1);}catch(Exception e){failure=(e.InnerException??e).ToString();}
    rows.Add(new{failure,items=((Array)G(chest,"item")).Cast<object>().Where(it=>it!=null&&(int)G(it,"type")!=0).Select(ItemRow).ToArray()});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("stock: "+rows.Count+" cases");return;
  }
  if(mode=="add"){
   var input=Input(args);var rows=new List<object>();S(main,"shopSellbackHelper",N(T("Terraria.GameContent.ItemShopSellbackHelper")));
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var chest=N(T("Terraria.Chest"),0,0,0,false,40);var arr=(Array)G(chest,"item");for(int k=0;k<arr.Length;k++)arr.SetValue(N(T("Terraria.Item")),k);
    foreach(var e in c.GetProperty("initial").EnumerateArray()){var it=NewItem(e[1].GetInt32());S(it,"stack",e[2].GetInt32());S(it,"buyOnce",e[3].GetBoolean());S(it,"favorited",e[4].GetBoolean());arr.SetValue(it,e[0].GetInt32());}
    var log=new List<object>();
    foreach(var op in c.GetProperty("ops").EnumerateArray()){var it=NewItem(op[0].GetInt32());S(it,"stack",op[1].GetInt32());S(it,"favorited",op[2].GetBoolean());C(chest.GetType(),chest,"AddItemToShop",it);log.Add(((Array)G(chest,"item")).Cast<object>().Select(x=>x==null?new object[]{0,0,false,false,0,0,false}:ItemRow(x)).ToArray());}
    rows.Add(new{log});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("add: "+rows.Count+" cases");return;
  }
  if(mode=="buy"){
   var input=Input(args);var rows=new List<object>();
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var p=NewPlayer();var inv=(Array)G(p,"inventory");for(int k=0;k<inv.Length;k++)inv.SetValue(N(T("Terraria.Item")),k);
    var lists=new List<Array>{inv};string[] bn={"bank","bank2","bank3","bank4"};
    foreach(var b in bn){var ch=N(T("Terraria.Chest"),0,0,0,true,40);var ia=(Array)G(ch,"item");for(int k=0;k<ia.Length;k++)ia.SetValue(N(T("Terraria.Item")),k);S(p,b,ch);lists.Add(ia);}
    foreach(var e in c.GetProperty("slots").EnumerateArray()){var it=NewItem(e[2].GetInt32());S(it,"stack",e[3].GetInt32());S(it,"prefix",(byte)e[4].GetInt32());S(it,"favorited",e[5].GetBoolean());lists[e[0].GetInt32()].SetValue(it,e[1].GetInt32());}
    bool ok=false;string failure=null;try{ok=(bool)T("Terraria.Player").GetMethod("BuyItem",F).Invoke(p,new object[]{c.GetProperty("price").GetInt64(),-1});}catch(Exception e){failure=(e.InnerException??e).ToString();}
    var after=new List<object>();for(int bi=0;bi<lists.Count;bi++)for(int k=0;k<lists[bi].Length;k++){var it=lists[bi].GetValue(k);if((int)G(it,"type")!=0||(int)G(it,"stack")!=0)after.Add(new object[]{bi,k,(int)G(it,"type"),(int)G(it,"stack"),Convert.ToInt32(G(it,"prefix")),(bool)G(it,"favorited")});}
    rows.Add(new{ok,failure,after,invLen=inv.Length});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("buy: "+rows.Count+" cases");return;
  }
  if(mode=="air"){
   var fresh=N(T("Terraria.Item"));var z=NewItem(0);var c=NewItem(72);Call(c,"TurnToAir");var same=NewItem(5);var sm=Call(same,"IsConsideredSameItemAsType",5);
   var r=new{newItem=new[]{(int)G(fresh,"type"),(int)G(fresh,"stack"),(int)G(fresh,"maxStack")},setDefaults0=new[]{(int)G(z,"type"),(int)G(z,"stack"),(int)G(z,"maxStack")},turnToAir=new[]{(int)G(c,"type"),(int)G(c,"stack"),(int)G(c,"maxStack")},same=sm};
   Console.WriteLine(JsonSerializer.Serialize(r));using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,r);return;
  }
  if(mode=="sell"){
   var input=Input(args);var rows=new List<object>();
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    S(main,"shopSellbackHelper",N(T("Terraria.GameContent.ItemShopSellbackHelper")));var helper=G(main,"shopSellbackHelper");
    var p=NewPlayer();var inv=(Array)G(p,"inventory");bool air9999=c.GetProperty("airMax").GetInt32()==9999;for(int k=0;k<inv.Length;k++){var e=N(T("Terraria.Item"));if(air9999)Call(e,"SetDefaults",0);inv.SetValue(e,k);}
    foreach(var e in c.GetProperty("slots").EnumerateArray()){var it=NewItem(e[1].GetInt32());S(it,"stack",e[2].GetInt32());S(it,"prefix",(byte)e[3].GetInt32());S(it,"favorited",e[4].GetBoolean());inv.SetValue(it,e[0].GetInt32());}
    foreach(var m in c.GetProperty("memos").EnumerateArray()){var it=NewItem(m[0].GetInt32());S(it,"stack",m[2].GetInt32());S(it,"prefix",(byte)m[1].GetInt32());Call(helper,"Add",it);}
    var sold=NewItem(c.GetProperty("item")[0].GetInt32());S(sold,"stack",c.GetProperty("item")[1].GetInt32());S(sold,"prefix",(byte)c.GetProperty("item")[2].GetInt32());S(sold,"value",c.GetProperty("item")[3].GetInt32());
    S(p,"discountAvailable",c.GetProperty("discount").GetBoolean());var st=G(p,"currentShoppingSettings");Field(st.GetType(),"PriceAdjustment").SetValue(st,F32(c.GetProperty("adj")));S(p,"currentShoppingSettings",st);
    bool ok=false;string failure=null;try{ok=(bool)T("Terraria.Player").GetMethod("SellItem",F).Invoke(p,new object[]{sold,c.GetProperty("stack").GetInt32()});}catch(Exception e){failure=(e.InnerException??e).ToString();}
    var after=new List<object>();for(int k=0;k<inv.Length;k++){var it=inv.GetValue(k);if((int)G(it,"type")!=0||(int)G(it,"stack")!=0)after.Add(new object[]{k,(int)G(it,"type"),(int)G(it,"stack"),Convert.ToInt32(G(it,"prefix")),(bool)G(it,"favorited")});}
    rows.Add(new{ok,failure,after});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("sell: "+rows.Count+" cases");return;
  }
  if(mode=="moodsurvey"){
   var log=new List<string>();object helper=null;
   try{helper=G(main,"ShopHelper");log.Add("Main.ShopHelper "+(helper==null?"null":helper.GetType().Name));}catch(Exception e){log.Add("ShopHelper: "+e.GetType().Name);}
   if(helper==null){try{helper=N(T("Terraria.GameContent.ShopHelper"));S(main,"ShopHelper",helper);log.Add("created ShopHelper");}catch(Exception e){log.Add("create: "+(e.InnerException??e).Message);}}
   try{var db=G(helper,"_database");log.Add("db "+(db==null?"null":"ok"));
    var prof=Call(db,"GetByNPCID",17);var mods=(IEnumerable)G(prof,"ShopModifiers");
    foreach(var m in mods){var t=m.GetType();var d=new List<string>{t.Name};
     if(t.Name=="BiomePreferenceListTrait"){foreach(var pr in (IEnumerable)G(m,"_preferences"))d.Add(G(pr,"Biome").GetType().GetProperty("NameKey",F).GetValue(G(pr,"Biome"))+":"+G(pr,"Affection"));}
     else if(t.Name=="NPCPreferenceTrait"){d.Add("npc "+G(m,"NpcId")+" level "+G(m,"Level"));}
     log.Add(string.Join(" ",d));}
    foreach(var b in (Array)G(helper,"_dangerousBiomes"))log.Add("dangerous "+b.GetType().GetProperty("NameKey",F).GetValue(b)+" "+b.GetType().Name);
   }catch(Exception e){log.Add("profile: "+Cut((e.InnerException??e).ToString(),600));}
   Console.WriteLine(string.Join("\n",log));using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,log);return;
  }
  if(mode=="mood"){
   var input=Input(args);var rows=new List<object>();var npcT=T("Terraria.NPC");
   {var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);var lang=T("Terraria.Lang");try{C(lang,null,"InitializeLegacyLocalization");}catch(Exception e){Console.WriteLine("legacy: "+(e.InnerException??e).GetType().Name);}try{var nn=Field(lang,"_npcNameCache").GetValue(null);Console.WriteLine("npcNameCache "+(nn==null?"null":((Array)nn).Length.ToString()));}catch(Exception e){Console.WriteLine("cache: "+e.Message);}}
   var helper=N(T("Terraria.GameContent.ShopHelper"));S(main,"ShopHelper",helper);
   var wg=T("Terraria.WorldGen");try{if(G(wg,"TownManager")==null)S(wg,"TownManager",N(T("Terraria.GameContent.TownRoomManager")));}catch(Exception e){Console.WriteLine("TownManager: "+e.Message);}
   {var cs=T("Terraria.ID.ContentSamples");var f=Field(cs,"NpcsByNetId");var d=f.GetValue(null);if(d==null){d=Activator.CreateInstance(f.FieldType);f.SetValue(null,d);}
    // the headless host does not run ContentSamples.Initialize: add the sample NPC of every type the cases use (as it would)
    foreach(var t in input.GetProperty("types").EnumerateArray()){var smp=N(npcT);Call(smp,"SetDefaults",t.GetInt32());f.FieldType.GetMethod("set_Item").Invoke(d,new object[]{t.GetInt32(),smp});}
    Console.WriteLine("NpcsByNetId "+((ICollection)d).Count);}
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var w=c.GetProperty("world");S(main,"remixWorld",w.GetProperty("remix").GetBoolean());SetStatic(main,"worldSurface",w.GetProperty("worldSurface").GetDouble());
    var P=NewPlayer();foreach(var z in c.GetProperty("zones").EnumerateObject())SetZone(P,z.Name,z.Value.GetBoolean());
    S(P,"width",20);S(P,"height",42);var pos=(Microsoft.Xna.Framework.Vector2)G(P,"position");pos.X=F32(c.GetProperty("px"));pos.Y=F32(c.GetProperty("py"));S(P,"position",pos);
    var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(npcT);S(n,"active",false);S(n,"whoAmI",k);npcs.SetValue(n,k);}
    int idx=0;object keeper=null;
    foreach(var e in c.GetProperty("npcs").EnumerateArray()){ // [type, active, homeless, homeX, homeY, cx, cy, loveStruck]
     var n=N(npcT);Call(n,"SetDefaults",e[0].GetInt32());S(n,"whoAmI",idx);S(n,"active",e[1].GetBoolean());S(n,"homeless",e[2].GetBoolean());S(n,"homeTileX",e[3].GetInt32());S(n,"homeTileY",e[4].GetInt32());
     var np=(Microsoft.Xna.Framework.Vector2)G(n,"position");S(n,"width",20);S(n,"height",42);np.X=F32(e[5])-10;np.Y=F32(e[6])-21;S(n,"position",np);S(n,"loveStruck",e[7].GetBoolean());
     npcs.SetValue(n,idx);if(idx==0)keeper=n;idx++;}
    string failure=null;float adj=0;string report=null;float lastHelperAdj=-1;try{var st=C(helper.GetType(),helper,"GetShoppingSettings",P,keeper);adj=(float)Field(st.GetType(),"PriceAdjustment").GetValue(st);report=(string)Field(st.GetType(),"HappinessReport").GetValue(st);try{lastHelperAdj=(float)G(helper,"_currentPriceAdjustment");}catch(Exception){}}catch(Exception e){failure=Cut((e.InnerException??e).ToString(),500);}
    rows.Add(new{failure,adj=U(adj),report,helperAdj=U(lastHelperAdj)});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("mood: "+rows.Count+" cases");return;
  }
  if(mode=="npcinfo"){
   var input=Input(args);var rows=new List<object>();var npcT=T("Terraria.NPC");
   foreach(var t in input.GetProperty("types").EnumerateArray()){var n=N(npcT);Call(n,"SetDefaults",t.GetInt32());rows.Add(new object[]{t.GetInt32(),(bool)G(n,"townNPC"),Convert.ToInt32(G(n,"housingCategory")),(int)G(n,"netID")});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("npcinfo: "+rows.Count);return;
  }
  if(mode=="coins"){
   var input=Input(args);var rows=new List<object>();var utils=T("Terraria.Utils");
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var arr=Array.CreateInstance(T("Terraria.Item"),c.GetProperty("slots").GetArrayLength());for(int k=0;k<arr.Length;k++)arr.SetValue(N(T("Terraria.Item")),k);
    int idx=0;foreach(var e in c.GetProperty("slots").EnumerateArray()){var it=NewItem(e[0].GetInt32());S(it,"stack",e[1].GetInt32());arr.SetValue(it,idx++);}
    var skip=c.GetProperty("skip").EnumerateArray().Select(x=>x.GetInt32()).ToArray();
    var a=new object[]{false,arr,skip};var count=(long)utils.GetMethod("CoinsCount",F).Invoke(null,a);
    var counts=c.GetProperty("counts").EnumerateArray().Select(x=>x.GetInt64()).ToArray();var b=new object[]{false,counts};var comb=(long)utils.GetMethod("CoinsCombineStacks",F).Invoke(null,b);
    rows.Add(new object[]{count,(bool)a[0],comb,(bool)b[0]});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("coins: "+rows.Count);return;
  }
  if(mode=="sort"){
   var input=Input(args);var rows=new List<object>();var ptT=typeof(Microsoft.Xna.Framework.Point);
   var cmp=Delegate.CreateDelegate(typeof(Comparison<Microsoft.Xna.Framework.Point>),T("Terraria.DelegateMethods").GetMethod("CompareYReverse",F));
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var list=new List<Microsoft.Xna.Framework.Point>();foreach(var e in c.EnumerateArray())list.Add(new Microsoft.Xna.Framework.Point(e[0].GetInt32(),e[1].GetInt32()));
    list.Sort((Comparison<Microsoft.Xna.Framework.Point>)cmp);rows.Add(list.Select(q=>new[]{q.X,q.Y}).ToArray());}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("sort: "+rows.Count);return;
  }
  if(mode=="price"){
   var input=Input(args);var p=NewPlayer();var rows=new List<long[]>();
   foreach(var c in input.GetProperty("cases").EnumerateArray()){ // [type, value, buyOnce, isAShopItem, customPrice(-1 none), discount, adjustmentBits]
    var it=NewItem(c[0].GetInt32());S(it,"value",c[1].GetInt32());S(it,"buyOnce",c[2].GetBoolean());S(it,"isAShopItem",c[3].GetBoolean());
    S(p,"discountAvailable",c[5].GetBoolean());var st=G(p,"currentShoppingSettings");Field(st.GetType(),"PriceAdjustment").SetValue(st,F32(c[6]));S(p,"currentShoppingSettings",st);
    if(c[4].GetInt32()>=0){var ft=Field(it.GetType(),"shopCustomPrice").FieldType;Field(it.GetType(),"shopCustomPrice").SetValue(it,Activator.CreateInstance(ft,c[4].GetInt32()));}
    var a=new object[]{it,0L,0L};T("Terraria.Player").GetMethod("GetItemExpectedPrice",F).Invoke(p,a);rows.Add(new[]{(long)a[1],(long)a[2]});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("price: "+rows.Count+" cases");return;
  }
  throw new Exception("unknown mode "+mode);
 }
}
