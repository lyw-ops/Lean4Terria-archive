using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
public class NullProxy : System.Reflection.DispatchProxy { protected override object Invoke(System.Reflection.MethodInfo m, object[] a) => (m.ReturnType.IsValueType && m.ReturnType != typeof(void)) ? Activator.CreateInstance(m.ReturnType) : null; }
static class HomelessProbe {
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
 static JsonElement Input(string[] args)=>JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));
 static string RngHash(){var r=G(main,"rand");ulong h=14695981039346656037UL;void Mix(int v){for(int k=0;k<4;k++){h^=(byte)(v>>(8*k));h*=1099511628211UL;}}foreach(var v in (int[])G(r,"SeedArray"))Mix(v);Mix(Convert.ToInt32(G(r,"inext")));return h.ToString();}
 static readonly string[] RoomN={"canSpawn","roomX1","roomX2","roomY1","roomY2","numRoomTiles","hiScore","bestX","bestY","sharedRoomX","roomCheckFailureReason","roomChair","roomDoor","roomTable","roomTorch","roomOccupied","roomHasStandingSpace","roomEvil","roomHasStinkbug","roomHasEchoStinkbug"};
 static object RoomVal(object v){return v is bool?v:v is Enum?(object)Convert.ToInt32(v):(object)Convert.ToInt32(v);}
 static int DrawsFromSeed(int seed){var rt=T("Terraria.Utilities.UnifiedRandom");var h=RngHash();var r=N(rt,seed);for(int d=0;d<=40;d++){if(HashOf(r)==h)return d;Call(r,"Next",1);}return -1;}
 static string HashOf(object r){ulong h=14695981039346656037UL;void Mix(int v){for(int k=0;k<4;k++){h^=(byte)(v>>(8*k));h*=1099511628211UL;}}foreach(var v in (int[])G(r,"SeedArray"))Mix(v);Mix(Convert.ToInt32(G(r,"inext")));return h.ToString();}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  string mode=args[2];var chestT=T("Terraria.Chest");var npcT=T("Terraria.NPC");
  if(mode=="survey"){
   // AddToShop bundles for every item id, and the initial rarity blob of SetupTravelShop
   int count=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count"));var rows=new List<object>();
   var add=chestT.GetMethod("SetupTravelShop_AddToShop",F);
   for(int id=1;id<count;id++){var ts=(int[])G(main,"travelShop");Array.Clear(ts,0,ts.Length);var a=new object[]{id,0,0};add.Invoke(null,a);int n=Array.FindLastIndex(ts,x=>x!=0)+1;if(n!=1||ts[0]!=id||(int)a[1]!=1||(int)a[2]!=1)rows.Add(new object[]{id,(int)a[1],(int)a[2],ts.Take(n).ToArray()});}
   int[] blob=null;try{var pid=game.GetTypes().First(t=>t.Name=="<PrivateImplementationDetails>");var fld=pid.GetField("BAFC2C9E86079E0B3D03BFC669D3617EAB78FABB",F);blob=new int[6];RuntimeHelpers.InitializeArray(blob,fld.FieldHandle);}catch(Exception e){Console.WriteLine("blob: "+e.Message);}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],shopLength=((int[])G(main,"travelShop")).Length,bundles=rows,blob});Console.WriteLine("survey: "+rows.Count+" non-trivial adds, blob "+(blob==null?"null":string.Join(",",blob)));return;
  }
  if(mode=="shop"){
   var input=Input(args);var rows=new List<object>();var gm=main.GetProperty("GameMode",F);
   string[] mainFlags={"hardMode","dontStarveWorld","tenthAnniversaryWorld","getGoodWorld"};
   string[] npcFlags={"peddlersSatchelWasUsed","downedBoss1","downedBoss2","downedBoss3","downedSlimeKing","downedQueenBee","downedMechBoss1","downedMechBoss2","downedMechBoss3","downedMechBossAny","downedDeerclops","downedFrost","downedMartians","downedMoonlord"};
   var players=(Array)G(main,"player");for(int k=0;k<players.Length;k++)if(players.GetValue(k)==null)players.SetValue(N(T("Terraria.Player")),k);
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var f=c.GetProperty("flags");foreach(var n in mainFlags)S(main,n,f.GetProperty(n).GetBoolean());foreach(var n in npcFlags)S(npcT,n,f.GetProperty(n).GetBoolean());S(T("Terraria.WorldGen"),"shadowOrbSmashed",f.GetProperty("shadowOrbSmashed").GetBoolean());
    gm.SetValue(null,c.GetProperty("expert").GetBoolean()?1:0);
    for(int k=0;k<players.Length;k++){var p=players.GetValue(k);if(p!=null){S(p,"active",false);S(p,"luck",0f);}}
    int pk=0;foreach(var e in c.GetProperty("players").EnumerateArray()){var p=players.GetValue(e[0].GetInt32());S(p,"active",true);S(p,"luck",F32(e[1]));pk++;}
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),c.GetProperty("seed").GetInt32()));
    var ts=(int[])G(main,"travelShop");for(int k=0;k<ts.Length;k++)ts[k]=-7;   // sentinel: the method must clear it
    string failure=null;try{C(chestT,null,"SetupTravelShop");}catch(Exception e){failure=Cut((e.InnerException??e).ToString(),400);}
    rows.Add(new{failure,shop=((int[])G(main,"travelShop")).ToArray(),rng=RngHash()});}
   gm.SetValue(null,0);
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("shop: "+rows.Count+" cases");return;
  }
  if(mode=="add3637"){
   var rows=new List<object>();var add=chestT.GetMethod("SetupTravelShop_AddToShop",F);
   for(int seed=1;seed<=300;seed++){var rt=T("Terraria.Utilities.UnifiedRandom");S(main,"rand",N(rt,seed));var probe=N(rt,seed);int r=(int)C(rt,probe,"Next",6);
    var ts=(int[])G(main,"travelShop");Array.Clear(ts,0,ts.Length);var a=new object[]{3637,0,0};add.Invoke(null,a);int n=Array.FindLastIndex(ts,x=>x!=0)+1;
    rows.Add(new object[]{seed,r,(int)a[1],(int)a[2],ts.Take(n).ToArray(),RngHash()});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine("add3637: "+rows.Count);return;
  }
  if(mode=="tileinfo"){
   var log=new List<string>();var tm=Field(main,"tile").FieldType;log.Add("Tilemap ctors: "+string.Join(" | ",tm.GetConstructors(F).Select(c=>string.Join(",",c.GetParameters().Select(p=>p.ParameterType.Name+" "+p.Name)))));
   log.Add("Main.tile type "+Field(main,"tile").FieldType.Name);
   foreach(var m in tm.GetMethods(F).Where(m=>m.DeclaringType==tm).Take(30))log.Add("  "+m.Name+"("+string.Join(",",m.GetParameters().Select(p=>p.ParameterType.Name))+") -> "+m.ReturnType.Name);
   var tl=T("Terraria.Tile");log.Add("Tile is "+(tl.IsValueType?"struct":"class")+" fields: "+string.Join(",",tl.GetFields(I).Select(f=>f.Name+":"+f.FieldType.Name)));
   var npc=T("Terraria.NPC");foreach(var n in new[]{"sWidth","sHeight","safeRangeX","safeRangeY"}){try{var pr=npc.GetProperty(n,F);var fi=npc.GetField(n,F);log.Add(n+" = "+(pr!=null?pr.GetValue(null):fi.GetValue(null)));}catch(Exception e){log.Add(n+": "+e.GetType().Name);}}
   Console.WriteLine(string.Join("\n",log));using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,log);return;
  }
  if(mode=="tiletables"){
   var solid=(bool[])G(main,"tileSolid");var top=(bool[])G(main,"tileSolidTop");var trm=T("Terraria.GameContent.TownRoomManager");
   var log=new List<string>();foreach(var f in trm.GetFields(I))log.Add("TownRoomManager."+f.Name+":"+f.FieldType.Name);foreach(var m in trm.GetMethods(F).Where(m=>m.DeclaringType==trm))log.Add("  "+m.Name+"("+string.Join(",",m.GetParameters().Select(p=>p.ParameterType.Name+(p.ParameterType.IsByRef?"&":"")))+")");
   // NPC.NewNPC(368): slot, fields and Main.rand use
   S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),11));var before=RngHash();
   var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(T("Terraria.NPC"));S(n,"active",false);npcs.SetValue(n,k);}
   {var pl=(Array)G(main,"player");for(int k=0;k<pl.Length;k++)if(pl.GetValue(k)==null)pl.SetValue(N(T("Terraria.Player")),k);var pj=(Array)G(main,"projectile");for(int k=0;k<pj.Length;k++)if(pj.GetValue(k)==null)pj.SetValue(N(T("Terraria.Projectile")),k);}
   var nn=T("Terraria.NPC").GetMethods(F).Where(m=>m.Name=="NewNPC").Select(m=>string.Join(",",m.GetParameters().Select(p=>p.ParameterType.Name))).ToArray();log.AddRange(nn);
   int slot=-2;string fail=null;try{var src=C(T("Terraria.NPC"),null,"GetSpawnSourceForTownSpawn");slot=(int)C(T("Terraria.NPC"),null,"NewNPC",src,1600,3200,368,1,0f,0f,0f,0f,255);}catch(Exception e){fail=Cut((e.InnerException??e).ToString(),900);}
   var got=slot>=0?npcs.GetValue(slot):null;
   Console.WriteLine(string.Join("\n",log));Console.WriteLine("newnpc slot "+slot+" fail "+fail+" rngMoved "+(before!=RngHash()));
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{solid=Enumerable.Range(0,solid.Length).Where(k=>solid[k]).ToArray(),solidTop=Enumerable.Range(0,top.Length).Where(k=>top[k]).ToArray(),tileCount=solid.Length,log,newNpc=new{slot,fail,rngMoved=before!=RngHash(),given=got==null?null:(string)Field(got.GetType(),"_givenName").GetValue(got)}});return;
  }
  if(mode=="names"){
   var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);var rt=T("Terraria.Utilities.UnifiedRandom");var lang=T("Terraria.Localization.Language");
   var rows=new List<object>();
   foreach(var cat in new[]{"TravelingMerchantNames","MerchantNames"}){
    for(int seed=1;seed<=40;seed++){var r=N(rt,seed);string name=null;try{name=(string)C(lang,null,"RandomFromCategory",cat,r).GetType().GetProperty("Value",F).GetValue(C(lang,null,"RandomFromCategory",cat,N(rt,seed)));}catch(Exception e){name="ERR "+e.GetType().Name;}
     var r2=N(rt,seed);C(lang,null,"RandomFromCategory",cat,r2);string h2=HashOf(r2);int match=-1;for(int k=1;k<=400&&match<0;k++){var r3=N(rt,seed);Call(r3,"Next",k);if(HashOf(r3)==h2)match=k;}
     rows.Add(new{cat,seed,name,drawRange=match});}}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,rows);Console.WriteLine("names: "+rows.Count);return;
  }
  if(mode=="spawn"||mode=="unspawn"||mode=="hspawn"||mode=="hunspawn"||mode=="hdbg"){
   var input=Input(args);var rows=new List<object>();var wg=T("Terraria.WorldGen");var tileT=T("Terraria.Tile");
   {var pj=(Array)G(main,"projectile");for(int k=0;k<pj.Length;k++)if(pj.GetValue(k)==null)pj.SetValue(N(T("Terraria.Projectile")),k);}
   var players=(Array)G(main,"player");for(int k=0;k<players.Length;k++)if(players.GetValue(k)==null)players.SetValue(N(T("Terraria.Player")),k);
   var gm=main.GetProperty("GameMode",F);gm.SetValue(null,0);
   try{var cm=Field(main,"chatMonitor");S(main,"chatMonitor",System.Reflection.DispatchProxy.Create(cm.FieldType,typeof(NullProxy)));}catch(Exception e){Console.WriteLine("chatMonitor: "+e.Message);}
   // Main.Assets: a proxy answering every request with null, enough for TownNPCProfiles' static constructor to complete
   try{var repoT=Field(main,"Assets").FieldType;S(main,"Assets",System.Reflection.DispatchProxy.Create(repoT,typeof(NullProxy)));Console.WriteLine("Assets proxy installed");}catch(Exception e){Console.WriteLine("Assets: "+(e.InnerException??e).GetType().Name+" "+(e.InnerException??e).Message);}
   if(mode.StartsWith("h")){try{C(T("Terraria.ID.ContentSamples"),null,"Initialize");Console.WriteLine("ContentSamples initialised");}catch(Exception e){Console.WriteLine("ContentSamples: "+(e.InnerException??e).GetType().Name+" "+(e.InnerException??e).Message);}}
   {var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);try{C(T("Terraria.Lang"),null,"InitializeLegacyLocalization");}catch(Exception){}}
   foreach(var c in input.GetProperty("cases").EnumerateArray()){
    var w=c.GetProperty("world");
    S(main,"eclipse",w.GetProperty("eclipse").GetBoolean());S(main,"dayTime",w.GetProperty("dayTime").GetBoolean());S(main,"invasionType",w.GetProperty("invasionType").GetInt32());S(main,"invasionDelay",w.GetProperty("invasionDelay").GetInt32());S(main,"invasionSize",w.GetProperty("invasionSize").GetInt32());
    SetStatic(main,"worldSurface",w.GetProperty("worldSurface").GetDouble());SetStatic(main,"maxTilesX",w.GetProperty("maxTilesX").GetInt32());SetStatic(main,"maxTilesY",w.GetProperty("maxTilesY").GetInt32());
    foreach(var n in new[]{"hardMode","dontStarveWorld","tenthAnniversaryWorld","getGoodWorld"})S(main,n,w.GetProperty(n).GetBoolean());
    if(mode.StartsWith("h")){SetStatic(wg,"lastMaxTilesY",w.GetProperty("maxTilesY").GetInt32());SetStatic(main,"rockLayer",w.GetProperty("worldSurface").GetDouble()+100);SetStatic(wg,"prioritizedTownNPCType",w.GetProperty("prioritized").GetInt32());SetStatic(wg,"homelessSpawnTimeout",w.GetProperty("timeout").GetInt32());var lfh=Field(wg,"LastFoundHouse");var pt=Activator.CreateInstance(lfh.FieldType,w.GetProperty("houseX").GetInt32(),w.GetProperty("houseY").GetInt32());lfh.SetValue(null,pt);}
    foreach(var n in new[]{"peddlersSatchelWasUsed","downedBoss1","downedBoss2","downedBoss3","downedSlimeKing","downedQueenBee","downedMechBoss1","downedMechBoss2","downedMechBoss3","downedMechBossAny","downedDeerclops","downedFrost","downedMartians","downedMoonlord"})S(npcT,n,w.GetProperty(n).GetBoolean());S(wg,"shadowOrbSmashed",w.GetProperty("shadowOrbSmashed").GetBoolean());
    for(int k=0;k<players.Length;k++){var p=players.GetValue(k);S(p,"active",false);S(p,"luck",0f);}
    foreach(var e in c.GetProperty("players").EnumerateArray()){var p=players.GetValue(e[0].GetInt32());S(p,"active",true);S(p,"luck",F32(e[5]));S(p,"width",e[3].GetInt32());S(p,"height",e[4].GetInt32());var pos=(Microsoft.Xna.Framework.Vector2)G(p,"position");pos.X=F32(e[1]);pos.Y=F32(e[2]);S(p,"position",pos);}
    var tm=N(T("Terraria.GameContent.TownRoomManager"));S(wg,"TownManager",tm);
    var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(npcT);S(n,"active",false);S(n,"whoAmI",k);npcs.SetValue(n,k);}
    int idx=0;foreach(var e in c.GetProperty("npcs").EnumerateArray()){ // [type, active, homeless, homeX, homeY, cx, cy, hasRoomX(-1 none), hasRoomY]
     var n=N(npcT);Call(n,"SetDefaults",e[0].GetInt32());S(n,"whoAmI",idx);S(n,"active",e[1].GetBoolean());S(n,"homeless",e[2].GetBoolean());S(n,"homeTileX",e[3].GetInt32());S(n,"homeTileY",e[4].GetInt32());S(n,"townNPC",e[9].GetBoolean());if(e.GetArrayLength()>10)S(n,"homelessDespawn",e[10].GetBoolean());
     var np=(Microsoft.Xna.Framework.Vector2)G(n,"position");np.X=F32(e[5])-(int)G(n,"width")/2f;np.Y=F32(e[6])-(int)G(n,"height")/2f;S(n,"position",np);npcs.SetValue(n,idx);
     if(e[7].GetInt32()>=0)tm.GetType().GetMethod("SetRoom",new[]{typeof(int),typeof(int),typeof(int)}).Invoke(tm,new object[]{e[0].GetInt32(),e[7].GetInt32(),e[8].GetInt32()});
     idx++;}
    // tiles: a window [x0,x1]x[y0,y1] of Tile objects (air); null elsewhere; sparse overrides [x,y,type,active,inactive,liquid,halfBrick,slope]
    int W=w.GetProperty("maxTilesX").GetInt32(),H=w.GetProperty("maxTilesY").GetInt32();var tiles=Array.CreateInstance(tileT,W,H);Field(main,"tile").SetValue(null,tiles);
    var win=c.GetProperty("window");int x0=win[0].GetInt32(),x1=win[1].GetInt32(),y0=win[2].GetInt32(),y1=win[3].GetInt32();
    for(int x=Math.Max(0,x0);x<=Math.Min(W-1,x1);x++)for(int y=Math.Max(0,y0);y<=Math.Min(H-1,y1);y++)tiles.SetValue(N(tileT),x,y);
    int thick=c.TryGetProperty("thick",out var thk)?thk.GetInt32():12;{var gr=c.GetProperty("ground");for(int x=0;x<gr.GetArrayLength();x++){int g=gr[x].GetInt32();if(g<0)continue;for(int y=g;y<g+thick&&y<H;y++){var tl=tiles.GetValue(x,y);S(tl,"type",(ushort)0);Call(tl,"active",true);}}}
    foreach(var t in c.GetProperty("tiles").EnumerateArray()){if(t[2].GetInt32()<0){tiles.SetValue(null,t[0].GetInt32(),t[1].GetInt32());continue;}var tl=tiles.GetValue(t[0].GetInt32(),t[1].GetInt32());S(tl,"type",(ushort)t[2].GetInt32());Call(tl,"active",t[3].GetBoolean());Call(tl,"inActive",t[4].GetBoolean());S(tl,"liquid",(byte)t[5].GetInt32());Call(tl,"halfBrick",t[6].GetBoolean());Call(tl,"slope",(byte)t[7].GetInt32());}
    if(c.TryGetProperty("house",out var hs))foreach(var t in hs.EnumerateArray()){var tl=tiles.GetValue(t[0].GetInt32(),t[1].GetInt32());int ty=t[2].GetInt32();if(ty<0){Call(tl,"active",false);S(tl,"type",(ushort)0);}else{S(tl,"type",(ushort)ty);Call(tl,"active",true);}S(tl,"frameX",(short)t[3].GetInt32());S(tl,"frameY",(short)t[4].GetInt32());S(tl,"wall",(ushort)t[5].GetInt32());Call(tl,"inActive",t[6].GetBoolean());}
    if(mode.StartsWith("h")){var cs=(bool[])G(main,"townNPCCanSpawn");Array.Clear(cs,0,cs.Length);if(c.TryGetProperty("canSpawn",out var cn))foreach(var e in cn.EnumerateArray())cs[e.GetInt32()]=true;}
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),c.GetProperty("seed").GetInt32()));
    var ts=(int[])G(main,"travelShop");for(int k=0;k<ts.Length;k++)ts[k]=-7;if(mode.StartsWith("h")){foreach(var rn in RoomN){var rf=Field(wg,rn);rf.SetValue(null,rf.FieldType==typeof(bool)?(object)false:rf.FieldType.IsEnum?Enum.ToObject(rf.FieldType,0):Convert.ChangeType(0,rf.FieldType));}S(wg,"roomTiles",N(T("Terraria.Utilities.BitSet2D")));S(wg,"houseTile",new bool[((bool[])G(wg,"houseTile")).Length]);S(wg,"currentlyTryingToUseAlternateHousingSpot",false);}SetStatic(wg,"bestX",0);SetStatic(wg,"bestY",0);
    {var sp=(int[])Field(T("Terraria.NPC"),"spawnSlotProtected").GetValue(null);Array.Clear(sp,0,sp.Length);}
    var preActive=Enumerable.Range(0,npcs.Length).Select(k=>(bool)G(npcs.GetValue(k),"active")).ToArray();string failure=null;object dbgRet=null;try{if(mode=="hdbg")dbgRet=C(wg,null,"SpawnTownNPC",w.GetProperty("houseX").GetInt32(),w.GetProperty("houseY").GetInt32(),true);else C(wg,null,mode=="spawn"?"SpawnTravelNPC":mode=="unspawn"?"UnspawnTravelNPC":mode=="hspawn"?"SpawnHomelessNPC":"UnspawnHomelessNPC");}catch(Exception e){failure=Cut((e.InnerException??e).GetType().Name+" "+((e.InnerException??e).StackTrace??"").Split('\n').Take(3).Aggregate((a,b)=>a+"|"+b),300);}
    object birth=null;for(int k=0;k<npcs.Length;k++){var n=npcs.GetValue(k);if((bool)G(n,"active")&&!preActive[k]){var pp=(Microsoft.Xna.Framework.Vector2)G(n,"position");birth=new{slot=k,x=U(pp.X+(int)G(n,"width")/2f),y=U(pp.Y+(int)G(n,"height")),homeX=(int)G(n,"homeTileX"),homeY=(int)G(n,"homeTileY"),type=(int)G(n,"type"),homelessDespawn=(bool)G(n,"homelessDespawn"),homeless=(bool)G(n,"homeless"),direction=(int)G(n,"direction"),netUpdate=(bool)G(n,"netUpdate"),life=(int)G(n,"life")};}}
    var after=new List<object>();for(int k=0;k<idx;k++){var n=npcs.GetValue(k);after.Add(new object[]{(bool)G(n,"active"),(int)G(n,"life")});}
    var room=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var rn in RoomN)room[rn]=RoomVal(G(wg,rn));
    rows.Add(new{failure,ret=dbgRet?.ToString(),birth,room,drawsFromSeed=DrawsFromSeed(c.GetProperty("seed").GetInt32()),timeout=(int)G(wg,"homelessSpawnTimeout"),solid379=((bool[])G(main,"tileSolid"))[379],postFull=Enumerable.Range(0,npcs.Length).Where(k=>(bool)G(npcs.GetValue(k),"active")).Select(k=>{var n=npcs.GetValue(k);return new object[]{k,(int)G(n,"type"),(int)G(n,"homeTileX"),(int)G(n,"homeTileY"),(bool)G(n,"homeless"),(bool)G(n,"homelessDespawn"),(int)G(n,"direction"),(int)G(n,"life"),(int)G(n,"housingCategory")};}).ToArray(),post=Enumerable.Range(0,npcs.Length).Where(k=>(bool)G(npcs.GetValue(k),"active")).Select(k=>new[]{k,(int)G(npcs.GetValue(k),"type")}).ToArray(),shopTouched=((int[])G(main,"travelShop"))[0]!=-7,shop=((int[])G(main,"travelShop")).ToArray(),bestX=(int)G(wg,"bestX"),bestY=(int)G(wg,"bestY"),rng=RngHash(),after});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],rows});Console.WriteLine(mode+": "+rows.Count+" cases");return;
  }
  if(mode=="newnpc"){
   {var pj=(Array)G(main,"projectile");for(int k=0;k<pj.Length;k++)if(pj.GetValue(k)==null)pj.SetValue(N(T("Terraria.Projectile")),k);}
   var pl=(Array)G(main,"player");for(int k=0;k<pl.Length;k++)if(pl.GetValue(k)==null)pl.SetValue(N(T("Terraria.Player")),k);
   {var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);try{C(T("Terraria.Lang"),null,"InitializeLegacyLocalization");}catch(Exception){}}
   S(main,"Assets",System.Reflection.DispatchProxy.Create(Field(main,"Assets").FieldType,typeof(NullProxy)));
   var rows=new List<object>();var rt=T("Terraria.Utilities.UnifiedRandom");
   foreach(var present in new[]{new int[0]}){
    foreach(var type in new[]{368}){
    for(int seed=1;seed<=400;seed++){
     var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(npcT);S(n,"active",false);npcs.SetValue(n,k);}
     for(int k=0;k<present.Length;k++){var n=N(npcT);Call(n,"SetDefaults",present[k]);S(n,"active",true);npcs.SetValue(n,k);}
     S(main,"rand",N(rt,seed));string fail=null;int slot=-2;try{var src=C(npcT,null,"GetSpawnSourceForTownSpawn");slot=(int)C(npcT,null,"NewNPC",src,1600,3200,type,1,0f,0f,0f,0f,255);}catch(Exception e){fail=Cut((e.InnerException??e).GetType().Name,80);}
     string h=RngHash();int draws=-1;for(int d=0;d<=6&&draws<0;d++){var r3=N(rt,seed);for(int q=0;q<d;q++)Call(r3,"Next",1);if(HashOf(r3)==h)draws=d;}
     rows.Add(new{present=string.Join(",",present),type,seed,slot,fail,draws});}}}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,rows);Console.WriteLine("newnpc: "+rows.Count);return;
  }
  if(mode=="statics"){
   {var pj=(Array)G(main,"projectile");for(int k=0;k<pj.Length;k++)if(pj.GetValue(k)==null)pj.SetValue(N(T("Terraria.Projectile")),k);}
   var pl=(Array)G(main,"player");for(int k=0;k<pl.Length;k++)if(pl.GetValue(k)==null)pl.SetValue(N(T("Terraria.Player")),k);
   {var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);try{C(T("Terraria.Lang"),null,"InitializeLegacyLocalization");}catch(Exception){}}
   S(main,"Assets",System.Reflection.DispatchProxy.Create(Field(main,"Assets").FieldType,typeof(NullProxy)));
   var rt=T("Terraria.Utilities.UnifiedRandom");
   string Snap(){var sb=new System.Text.StringBuilder();foreach(var f in npcT.GetFields(BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic)){try{var v=f.GetValue(null);if(v is int i)sb.Append(f.Name+"="+i+";");else if(v is int[] a)sb.Append(f.Name+"=["+string.Join(",",a.Take(12))+"];");else if(v is long l)sb.Append(f.Name+"="+l+";");else if(v is byte[] b)sb.Append(f.Name+"=b["+string.Join(",",b.Take(12))+"];");}catch(Exception){}}return sb.ToString();}
   var before=Snap();var log=new List<string>();
   for(int rep=0;rep<3;rep++){var npcs=(Array)G(main,"npc");for(int k=0;k<npcs.Length;k++){var n=N(npcT);S(n,"active",false);npcs.SetValue(n,k);}S(main,"rand",N(rt,5));var src=C(npcT,null,"GetSpawnSourceForTownSpawn");int slot=(int)C(npcT,null,"NewNPC",src,1600,3200,368,1,0f,0f,0f,0f,255);log.Add("rep "+rep+" slot "+slot);}
   var after=Snap();var b1=before.Split(';');var a1=after.Split(';');for(int k=0;k<Math.Min(b1.Length,a1.Length);k++)if(b1[k]!=a1[k])log.Add("changed: "+b1[k]+" -> "+a1[k]);
   Console.WriteLine(string.Join("\n",log));using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,log);return;
  }
  if(mode=="canadd"){
   var input=Input(args);var rows=new List<object>();var cm=chestT.GetMethod("SetupTravelShop_CanAddItemToShop",F);var adj=chestT.GetMethod("SetupTravelShop_AdjustSlotRarities",F);
   foreach(var c in input.GetProperty("canAdd").EnumerateArray()){var ts=(int[])G(main,"travelShop");for(int k=0;k<ts.Length;k++)ts[k]=0;int i=0;foreach(var e in c[0].EnumerateArray())ts[i++]=e.GetInt32();rows.Add((bool)cm.Invoke(null,new object[]{c[1].GetInt32()}));}
   var adjRows=new List<object>();foreach(var c in input.GetProperty("adjust").EnumerateArray()){var arr=c[1].EnumerateArray().Select(e=>e.GetInt32()).ToArray();var a=new object[]{c[0].GetInt32(),arr};adj.Invoke(null,a);adjRows.Add(((int[])a[1]).ToArray());}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],canAdd=rows,adjust=adjRows});Console.WriteLine("canadd: "+rows.Count+" "+adjRows.Count);return;
  }
  throw new Exception("unknown mode "+mode);
 }
}
