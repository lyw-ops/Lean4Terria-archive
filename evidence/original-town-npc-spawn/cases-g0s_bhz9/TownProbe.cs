using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// Native side of OriginalTownNpcSpawn. Loads the unmodified desktop Terraria.exe by reflection and runs, per declared scenario,
// Main.UpdateTime_SpawnTownNPCs, WorldGen.TrySpawningTownNPC and WorldGen.SpawnTownNPC on a declared world, recording every
// field the Lean module models after every operation. No IL is patched.
public class NullProxy : DispatchProxy { protected override object Invoke(MethodInfo m, object[] a) => (m.ReturnType.IsValueType && m.ReturnType != typeof(void)) ? Activator.CreateInstance(m.ReturnType) : null; }
static class TownProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 const BindingFlags I=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
 static Assembly game;static Type main,npcT,wg,tileT,rt;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v){var f=Field(t,n);f.SetValue(null,v==null||f.FieldType.IsInstanceOfType(v)?v:Convert.ChangeType(v,f.FieldType));}
 static void S(object o,string n,object v){var f=Field(o.GetType(),n);f.SetValue(o,v==null||f.FieldType.IsInstanceOfType(v)?v:Convert.ChangeType(v,f.FieldType));}
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static float F32(JsonElement e)=>BitConverter.UInt32BitsToSingle(e.GetUInt32());
 static string Cut(string s,int n)=>s.Length<=n?s:s.Substring(0,n);
 static string HashOf(object r){ulong h=14695981039346656037UL;void Mix(int v){for(int k=0;k<4;k++){h^=(byte)(v>>(8*k));h*=1099511628211UL;}}foreach(var v in (int[])G(r,"SeedArray"))Mix(v);Mix(Convert.ToInt32(G(r,"inext")));return h.ToString();}
 static string RngHash()=>HashOf(G(main,"rand"));
 static int Draws(int seed,string after){for(int d=0;d<=40;d++){var r=N(rt,seed);for(int q=0;q<d;q++)Call(r,"Next",1);if(HashOf(r)==after)return d;}return -1;}
 static string Err(Exception e){var x=e;while(x is TargetInvocationException&&x.InnerException!=null)x=x.InnerException;return Cut(x.GetType().Name+": "+x.Message+" @ "+(x.StackTrace??"").Split('\n').Take(4).Aggregate("",(a,b)=>a+"|"+b.Trim()),600);}
 static Array Npcs=>(Array)G(main,"npc");static Array Players=>(Array)G(main,"player");
 static void FreshNpcs(){var a=Npcs;for(int k=0;k<a.Length;k++){var n=N(npcT);S(n,"whoAmI",k);a.SetValue(n,k);}}

 static void Init(){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");npcT=T("Terraria.NPC");wg=T("Terraria.WorldGen");tileT=T("Terraria.Tile");rt=T("Terraria.Utilities.UnifiedRandom");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(rt,42));
  C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  {var pj=(Array)G(main,"projectile");for(int k=0;k<pj.Length;k++)if(pj.GetValue(k)==null)pj.SetValue(N(T("Terraria.Projectile")),k);}
  {var pl=Players;for(int k=0;k<pl.Length;k++)if(pl.GetValue(k)==null)pl.SetValue(N(T("Terraria.Player")),k);}
  try{S(main,"chatMonitor",DispatchProxy.Create(Field(main,"chatMonitor").FieldType,typeof(NullProxy)));}catch(Exception e){Console.WriteLine("chatMonitor: "+e.Message);}
  S(main,"Assets",DispatchProxy.Create(Field(main,"Assets").FieldType,typeof(NullProxy)));
  {var lm=G(T("Terraria.Localization.LanguageManager"),"Instance");Call(lm,"SetLanguage",1);}
  C(T("Terraria.ID.ContentSamples"),null,"Initialize");
  try{C(T("Terraria.Lang"),null,"InitializeLegacyLocalization");}catch(Exception e){Console.WriteLine("lang: "+Err(e));}
  var db=N(T("Terraria.GameContent.Bestiary.BestiaryDatabase"));var pop=N(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));Call(pop,"Populate",db);S(main,"BestiaryDB",db);
  C(T("Terraria.ID.ContentSamples"),null,"RebuildBestiarySortingIDsByBestiaryDatabaseContents",db);
  S(main,"ActiveWorldFileData",N(T("Terraria.IO.WorldFileData")));
  S(main,"BestiaryTracker",N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
  {var cpm=G(T("Terraria.GameContent.Creative.CreativePowerManager"),"Instance");Call(cpm,"Initialize");}
  FreshNpcs();
 }

 static int[] Trues(bool[] a)=>Enumerable.Range(0,a.Length).Where(k=>a[k]).ToArray();
 static int[] SetOf(string cls,string name){var t=game.GetTypes().First(x=>x.FullName==cls);return Trues((bool[])t.GetField(name,F).GetValue(null));}

 static void Survey(string outPath,string sha){
  var log=new Dictionary<string,object>();
  log["npcIdCount"]=Convert.ToInt32(G(T("Terraria.ID.NPCID"),"Count"));
  log["maxNPCs"]=(int)G(main,"maxNPCs");log["npcArray"]=Npcs.Length;
  log["sWidth"]=(int)C(npcT,null,"get_sWidth");log["sHeight"]=(int)C(npcT,null,"get_sHeight");log["safeRangeX"]=(int)G(npcT,"safeRangeX");log["safeRangeY"]=(int)G(npcT,"safeRangeY");
  log["npcSpawnPeriod"]=Convert.ToInt32(G(wg,"npcSpawnPeriod"));log["npcSpawnDelay"]=Convert.ToInt32(G(wg,"npcSpawnDelay"));
  log["desiredWorldTilesUpdateRate"]=Convert.ToInt32(G(main,"desiredWorldTilesUpdateRate"));
  log["isTownPet"]=SetOf("Terraria.ID.NPCID+Sets","IsTownPet");log["searchReverse"]=SetOf("Terraria.ID.NPCID+Sets","SearchSpawnSlotsInReverse");log["cannotSlot0"]=SetOf("Terraria.ID.NPCID+Sets","CannotSpawnInSlot0");
  log["bombs"]=SetOf("Terraria.ID.ItemID+Sets","ItemsThatCountAsBombsForDemolitionistToSpawn");log["bullet"]=Convert.ToInt32(G(T("Terraria.ID.AmmoID"),"Bullet"));
  log["mushroomTileThreshold"]=Convert.ToInt32(G(T("Terraria.SceneMetrics"),"MushroomTileThreshold"));
  log["worldUpdateRate"]=(int)C(wg,null,"GetWorldUpdateRate");
  {var mv=(Point)G(main,"MaxWorldViewSize");log["maxWorldViewSize"]=new[]{mv.X,mv.Y};}
  {int ic=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count"));log["itemCount"]=ic;var am=new List<int>();var ua=new List<int>();var dy=new List<int[]>();
   for(int id=1;id<ic;id++){var it=N(T("Terraria.Item"));Call(it,"SetDefaults",id);int a=(int)G(it,"ammo"),u=(int)G(it,"useAmmo"),d=Convert.ToInt32(G(it,"dye"));if(a==97)am.Add(id);if(u==97)ua.Add(id);if(d>0)dy.Add(new[]{id,d});}
   log["ammoBullet"]=am;log["useAmmoBullet"]=ua;log["dyes"]=dy;}
  // NewNPC per town type: slot, draws, initial fields of the new NPC
  var types=new[]{17,18,19,20,22,37,38,54,107,108,124,142,160,178,207,208,209,227,228,229,353,369,441,550,588,633,637,638,656,663,670,678,679,680,681,682,683,684,368,453};
  var rows=new List<object>();var src=C(npcT,null,"GetSpawnSourceForTownSpawn");
  foreach(var good in new[]{false,true})foreach(var type in types)for(int seed=1;seed<=12;seed++){
   S(main,"getGoodWorld",good);FreshNpcs();{var sp=(int[])G(npcT,"spawnSlotProtected");Array.Clear(sp,0,sp.Length);}
   S(main,"rand",N(rt,seed));string fail=null;int slot=-2;try{slot=(int)C(npcT,null,"NewNPC",src,1600,3200,type,1,0f,0f,0f,0f,255);}catch(Exception e){fail=Err(e);}
   int draws=Draws(seed,RngHash());object f=null;
   if(slot>=0&&slot<200){var n=Npcs.GetValue(slot);var p=(Vector2)G(n,"position");f=new{type=(int)G(n,"type"),townNPC=(bool)G(n,"townNPC"),homeless=(bool)G(n,"homeless"),homeX=(int)G(n,"homeTileX"),homeY=(int)G(n,"homeTileY"),direction=(int)G(n,"direction"),housing=(int)G(n,"housingCategory"),lookForHomeTimeout=(int)G(n,"lookForHomeTimeout"),homelessDespawn=(bool)G(n,"homelessDespawn"),netUpdate=(bool)G(n,"netUpdate"),width=(int)G(n,"width"),height=(int)G(n,"height"),px=U(p.X),py=U(p.Y),replace=(bool)G(n,"CanBeReplacedByOtherNPCs"),protect=((int[])G(npcT,"spawnSlotProtected"))[slot]};}
   rows.Add(new{good,type,seed,slot,draws,fail,f});}
  S(main,"getGoodWorld",false);log["newnpc"]=rows;
  // default fields of a fresh inactive NPC
  {var n=N(npcT);log["freshNpc"]=new{type=(int)G(n,"type"),homeless=(bool)G(n,"homeless"),replace=(bool)G(n,"CanBeReplacedByOtherNPCs"),direction=(int)G(n,"direction")};}
  using var o=new FileStream(outPath,FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=sha,log});Console.WriteLine("survey done");
 }

 // ---------- scenarios ----------
 static readonly string[] UnlockNames={"unlockedMerchantSpawn","unlockedNurseSpawn","unlockedArmsDealerSpawn","unlockedDyeTraderSpawn","unlockedDemolitionistSpawn","unlockedPartyGirlSpawn","unlockedPrincessSpawn","unlockedSlimeGreenSpawn","unlockedTruffleSpawn"};
 static readonly string[] NpcFlags={"downedBoss1","downedBoss2","downedBoss3","downedQueenBee","downedMechBossAny","downedPlantBoss","downedPirates","downedFrost","savedStylist","savedAngler","savedGoblin","savedTaxCollector","savedWizard","savedMech","savedBartender","savedGolfer","boughtCat","boughtDog","boughtBunny","unlockedSlimeBlueSpawn","unlockedSlimeOldSpawn","unlockedSlimePurpleSpawn","unlockedSlimeRainbowSpawn","unlockedSlimeRedSpawn","unlockedSlimeYellowSpawn","unlockedSlimeCopperSpawn"};
 static readonly string[] MainFlags={"hardMode","tenthAnniversaryWorld","getGoodWorld","infectedSeed","vampireSeed","xMas","eclipse"};
 static readonly string[] Room={"canSpawn","roomX1","roomX2","roomY1","roomY2","numRoomTiles","hiScore","bestX","bestY","sharedRoomX","roomCheckFailureReason","roomChair","roomDoor","roomTable","roomTorch","roomOccupied","roomHasStandingSpace","roomEvil","roomHasStinkbug","roomHasEchoStinkbug"};
 static object Val(object v)=>v is bool b?(object)b:v is Enum?Convert.ToInt32(v):Convert.ToInt32(v);

 static void Setup(JsonElement c){
  var w=c.GetProperty("world");int W=w.GetProperty("W").GetInt32(),H=w.GetProperty("H").GetInt32();
  S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(wg,"lastMaxTilesY",H);S(main,"worldSurface",w.GetProperty("worldSurface").GetDouble());S(main,"rockLayer",w.GetProperty("worldSurface").GetDouble()+100);
  S(main,"dungeonX",w.GetProperty("dungeonX").GetInt32());S(main,"dungeonY",w.GetProperty("dungeonY").GetInt32());S(main,"invasionType",w.GetProperty("invasionType").GetInt32());
  S(main,"desiredWorldTilesUpdateRate",w.GetProperty("updateRate").GetInt32());S(wg,"npcSpawnPeriod",w.GetProperty("npcSpawnPeriod").GetInt32());S(main,"dayTime",true);
  var fl=w.GetProperty("flags");foreach(var n in MainFlags)S(main,n,fl.TryGetProperty(n,out var v)&&v.GetBoolean());foreach(var n in NpcFlags)S(npcT,n,fl.TryGetProperty(n,out var v)&&v.GetBoolean());
  var un=w.GetProperty("unlocked");foreach(var n in UnlockNames)S(npcT,n,un.TryGetProperty(n,out var v)&&v.GetBoolean());
  S(T("Terraria.GameContent.Events.BirthdayParty"),"GenuineParty",fl.TryGetProperty("genuineParty",out var gp)&&gp.GetBoolean());
  // tiles: a fresh Tile in every cell, then ground columns, then explicit tiles [x,y,type(-1 none),frameX,frameY,wall,inActive], then nulls
  var tiles=Array.CreateInstance(tileT,W,H);Field(main,"tile").SetValue(null,tiles);
  for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(tileT),x,y);
  var gr=c.GetProperty("ground");for(int x=0;x<gr.GetArrayLength()&&x<W;x++){int g=gr[x].GetInt32();if(g<0)continue;for(int y=g;y<H;y++){var tl=tiles.GetValue(x,y);S(tl,"type",(ushort)0);Call(tl,"active",true);}}
  foreach(var t in c.GetProperty("tiles").EnumerateArray()){var tl=tiles.GetValue(t[0].GetInt32(),t[1].GetInt32());int ty=t[2].GetInt32();
   if(ty<0){Call(tl,"active",false);S(tl,"type",(ushort)0);}else{S(tl,"type",(ushort)ty);Call(tl,"active",true);}
   S(tl,"frameX",(short)t[3].GetInt32());S(tl,"frameY",(short)t[4].GetInt32());S(tl,"wall",(ushort)t[5].GetInt32());Call(tl,"inActive",t[6].GetBoolean());}
  if(c.TryGetProperty("nulls",out var nl))foreach(var t in nl.EnumerateArray())tiles.SetValue(null,t[0].GetInt32(),t[1].GetInt32());
  // NPCs: [slot,type,active,homeless,homeX,homeY,lookForHomeTimeout,cx,cy]
  FreshNpcs();{var sp=(int[])G(npcT,"spawnSlotProtected");Array.Clear(sp,0,sp.Length);}
  foreach(var e in c.GetProperty("npcs").EnumerateArray()){int slot=e[0].GetInt32();var n=N(npcT);Call(n,"SetDefaults",e[1].GetInt32(),Activator.CreateInstance(T("Terraria.NPCSpawnParams")));S(n,"whoAmI",slot);S(n,"active",e[2].GetBoolean());S(n,"homeless",e[3].GetBoolean());S(n,"homeTileX",e[4].GetInt32());S(n,"homeTileY",e[5].GetInt32());S(n,"lookForHomeTimeout",e[6].GetInt32());
   var p=(Vector2)G(n,"position");p.X=e[7].GetInt32()*16f;p.Y=e[8].GetInt32()*16f;S(n,"position",p);Npcs.SetValue(n,slot);}
  if(c.TryGetProperty("protected",out var pr))foreach(var e in pr.EnumerateArray())((int[])G(npcT,"spawnSlotProtected"))[e[0].GetInt32()]=e[1].GetInt32();
  // TownRoomManager: [type,x,y] via SetRoom
  var tm=N(T("Terraria.GameContent.TownRoomManager"));S(wg,"TownManager",tm);
  foreach(var e in c.GetProperty("rooms").EnumerateArray())tm.GetType().GetMethod("SetRoom",new[]{typeof(int),typeof(int),typeof(int)}).Invoke(tm,new object[]{e[0].GetInt32(),e[1].GetInt32(),e[2].GetInt32()});
  // players: {slot,x,y,lifeMax,inv:[[slot,type,stack]],dyes:[[slot,type]],misc:[[slot,type]]}
  for(int k=0;k<Players.Length;k++){var p=N(T("Terraria.Player"));S(p,"active",false);Players.SetValue(p,k);}
  foreach(var e in c.GetProperty("players").EnumerateArray()){var p=Players.GetValue(e.GetProperty("slot").GetInt32());S(p,"active",true);var pos=(Vector2)G(p,"position");pos.X=F32(e.GetProperty("x"));pos.Y=F32(e.GetProperty("y"));S(p,"position",pos);
   S(p,"statLifeMax",e.GetProperty("lifeMax").GetInt32());
   var inv=(Array)G(p,"inventory");foreach(var it in e.GetProperty("inv").EnumerateArray()){var item=(object)inv.GetValue(it[0].GetInt32());Call(item,"SetDefaults",it[1].GetInt32());S(item,"stack",it[2].GetInt32());if(it.GetArrayLength()>3)S(item,"dye",(byte)it[3].GetInt32());}
   var armor=(Array)G(p,"armor");var dye=(Array)G(p,"dye");foreach(var it in e.GetProperty("dyes").EnumerateArray()){var item=dye.GetValue(it[0].GetInt32());Call(item,"SetDefaults",it[1].GetInt32());}
   var misc=(Array)G(p,"miscDyes");foreach(var it in e.GetProperty("misc").EnumerateArray()){var item=misc.GetValue(it[0].GetInt32());Call(item,"SetDefaults",it[1].GetInt32());if(it.GetArrayLength()>2)S(item,"dye",(byte)it[2].GetInt32());}}
  // statics
  var st=c.GetProperty("statics");
  S(main,"checkForSpawns",st.GetProperty("checkForSpawns").GetInt32());S(wg,"npcSpawnDelay",st.GetProperty("npcSpawnDelay").GetInt32());S(wg,"prioritizedTownNPCType",st.GetProperty("prioritized").GetInt32());
  var can=(bool[])G(main,"townNPCCanSpawn");Array.Clear(can,0,can.Length);foreach(var e in st.GetProperty("canSpawn").EnumerateArray())can[e.GetInt32()]=true;
  foreach(var n in Room){var f=Field(wg,n);f.SetValue(null,f.FieldType==typeof(bool)?(object)false:f.FieldType.IsEnum?Enum.ToObject(f.FieldType,0):Convert.ChangeType(0,f.FieldType));}
  S(wg,"roomTiles",N(T("Terraria.Utilities.BitSet2D")));S(wg,"houseTile",new bool[((bool[])G(wg,"houseTile")).Length]);S(wg,"currentlyTryingToUseAlternateHousingSpot",false);
  Field(wg,"LastFoundHouse").SetValue(null,new Point(0,0));
  if(st.TryGetProperty("canSpawnStatic",out var cs))S(wg,"canSpawn",cs.GetBoolean());
  S(main,"rand",N(rt,c.GetProperty("seed").GetInt32()));
 }

 static object Snapshot(){
  var npcs=new List<object>();var a=Npcs;var sp=(int[])G(npcT,"spawnSlotProtected");
  for(int k=0;k<a.Length;k++){var n=a.GetValue(k);int pk=k<sp.Length?sp[k]:0;if(!(bool)G(n,"active")&&pk==0)continue;var p=(Vector2)G(n,"position");
   npcs.Add(new object[]{k,(int)G(n,"type"),(bool)G(n,"active"),(bool)G(n,"homeless"),(int)G(n,"homeTileX"),(int)G(n,"homeTileY"),(int)G(n,"direction"),(bool)G(n,"netUpdate"),(bool)G(n,"homelessDespawn"),U(p.X+(int)G(n,"width")/2f),U(p.Y+(int)G(n,"height")),pk,(bool)G(n,"townNPC")});}
  var room=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var n in Room)room[n]=Val(G(wg,n));
  var unl=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var n in UnlockNames)unl[n]=(bool)G(npcT,n);
  var lfh=(Point)G(wg,"LastFoundHouse");
  float best=float.NaN;try{var rep=C(main,null,"GetBestiaryProgressReport");best=(float)rep.GetType().GetProperty("CompletionPercent").GetValue(rep);}catch(Exception){}
  return new{bestiary=U(best),rng=RngHash(),checkForSpawns=(int)G(main,"checkForSpawns"),npcSpawnDelay=Convert.ToInt32(G(wg,"npcSpawnDelay")),prioritized=(int)G(wg,"prioritizedTownNPCType"),canSpawn=Trues((bool[])G(main,"townNPCCanSpawn")),
   room,unlocked=unl,lastFoundHouse=new[]{lfh.X,lfh.Y},alt=(bool)G(wg,"currentlyTryingToUseAlternateHousingSpot"),solid379=((bool[])G(main,"tileSolid"))[379],npcs};
 }

 static void Cases(string outPath,string sha,string input){
  var doc=JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,input)));var rows=new List<object>();int k=0;
  foreach(var c in doc.GetProperty("cases").EnumerateArray()){
   string fail=null;var steps=new List<object>();
   try{Setup(c);steps.Add(new{op="init",ret=0,fail=(string)null,s=Snapshot()});}catch(Exception e){fail="setup "+Err(e);}
   if(fail==null)foreach(var op in c.GetProperty("ops").EnumerateArray()){
    string kind=op[0].GetString();int ret=0;string f=null;
    try{
     if(kind=="census")C(main,null,"UpdateTime_SpawnTownNPCs");
     else if(kind=="try")C(wg,null,"TrySpawningTownNPC",op[1].GetInt32(),op[2].GetInt32());
     else if(kind=="spawn")ret=(int)C(wg,null,"SpawnTownNPC",op[1].GetInt32(),op[2].GetInt32(),op[3].GetBoolean());
     else if(kind=="setDelay")S(wg,"npcSpawnDelay",op[1].GetInt32());
     else if(kind=="prio")C(wg,null,"UpdatePrioritizedTownNPC");
     else if(kind=="houses"){S(main,"_gameUpdateCount",(uint)op[1].GetInt64());var ff=game.GetTypes().First(t=>t.Name=="CurrentFrameFlags");ff.GetField("ActivePlayersCount",F).SetValue(null,op[2].GetInt32());C(wg,null,"CheckForHousesNearAPlayer");}
     else throw new Exception("unknown op "+kind);
    }catch(Exception e){f=Err(e);}
    steps.Add(new{op=kind,ret,fail=f,s=Snapshot()});
    if(f!=null)break;}
   rows.Add(new{name=c.GetProperty("name").GetString(),fail,steps});
   if(++k%50==0)Console.WriteLine("cases: "+k);}
  using var o=new FileStream(outPath,FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=sha,rows});Console.WriteLine("cases: "+rows.Count);
 }

 static void Main(string[] args){
  try{Init();}catch(Exception e){Console.WriteLine("INIT "+Err(e));throw;}
  if(args[2]=="survey")Survey(args[0],args[1]);
  else if(args[2]=="cases")Cases(args[0],args[1],args[3]);
  else throw new Exception("unknown mode "+args[2]);
 }
}
