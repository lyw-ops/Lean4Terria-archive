using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// Real, unmodified desktop 1.4.5.8 methods called by reflection on a physical private copy:
//  A. Terraria.GameContent.Luck.Roll{Luck,BadLuck,BadLuckExtreme,OnlyBadLuck,OnlyBadLuckExtreme}
//  B. Player.RecalculateLuck / GetLadyBugLuck / CalculateCoinLuck; ResetEffects + UpdateEquips luck bonus
//  C. NPC.Spawner.SetSpawnFlagsForChosenTile on a declared world with marble / granite;
//     NPC.Spawner.SetSpawnFlags + GetSpawnRate with varied luck, town NPCs, nearby NPCs, expert mode.
// Inputs (seeds, draw prefixes, fields, tiles) are declared; outputs are only logged.
static class LuckProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,playerT,spawnerT,luckT;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static void Seed(int seed,int burn){var r=N(T("Terraria.Utilities.UnifiedRandom"),seed);for(int k=0;k<burn;k++)C(r.GetType(),r,"Next");S(main,"rand",r);}
 static List<object> LuckMatrix(){var rows=new List<object>();
  float[] lucks={0f,-0f,0.05f,-0.05f,0.3f,-0.3f,1f,-1f,2f,-2f,1e-7f,-1e-7f,float.NaN,0.999f};int[] ranges={0,1,2,5,7,9,10,20,35,50,100,180,500};
  foreach(var m in new[]{"RollLuck","RollBadLuck","RollBadLuckExtreme","RollOnlyBadLuck","RollOnlyBadLuckExtreme"})foreach(var l in lucks)foreach(var r in ranges)foreach(var (seed,burn) in new[]{(7,0),(42,0),(42,13),(1234567,55)}){
   Seed(seed,burn);string fail=null;int res=0;try{res=(int)C(luckT,null,m,l,r);}catch(Exception e){fail=e.InnerException?.GetType().Name??e.GetType().Name;}
   rows.Add(new{method=m,luck=U(l),range=r,seed,burn,result=res,failure=fail,after=Rng()});}
  // luck exactly equal to the float the roll will draw: separates < from <= (and -luck likewise)
  foreach(var m in new[]{"RollLuck","RollBadLuck","RollBadLuckExtreme","RollOnlyBadLuck","RollOnlyBadLuckExtreme"})foreach(var (seed,burn) in new[]{(7,0),(42,0),(42,13),(1234567,55),(99,3)})foreach(int sign in new[]{1,-1})foreach(int r in new[]{7,50,180}){
   Seed(seed,burn);var probe=G(main,"rand");var clone=N(T("Terraria.Utilities.UnifiedRandom"),seed);for(int k=0;k<burn;k++)C(clone.GetType(),clone,"Next");float f0=(float)(double)C(clone.GetType(),clone,"NextDouble");float l=sign*f0;
   string fail=null;int res=0;try{res=(int)C(luckT,null,m,l,r);}catch(Exception e){fail=e.InnerException?.GetType().Name??e.GetType().Name;}
   rows.Add(new{method=m,luck=U(l),range=r,seed,burn,result=res,failure=fail,after=Rng(),exactEquality=true});}
  return rows;}
 static List<object> RecalcMatrix(){var rows=new List<object>();var rnd=new Random(20261119);
  var cases=new List<Action<object>>();
  cases.Add(p=>{});cases.Add(p=>S(p,"equipmentBasedLuckBonus",0.05f));cases.Add(p=>{S(p,"equipmentBasedLuckBonus",0.05f);S(p,"torchLuck",1f);});
  cases.Add(p=>{S(p,"ladyBugLuckTimeLeft",43200);});cases.Add(p=>{S(p,"ladyBugLuckTimeLeft",-18000);});cases.Add(p=>{S(p,"ladyBugLuckTimeLeft",12345);S(p,"luckPotion",(byte)3);});
  cases.Add(p=>{S(p,"kiteLuckLevel",(byte)1);});cases.Add(p=>{S(p,"kiteLuckLevel",(byte)2);S(p,"usedGalaxyPearl",true);});cases.Add(p=>{S(p,"HasGardenGnomeNearby",true);S(p,"stinky",true);});
  cases.Add(p=>{S(p,"brokenMirrorBadLuck",true);S(p,"equipmentBasedLuckBonus",-0.15f);});
  foreach(float c in new[]{0f,0.1f,0.249f,0.25f,2.49f,2.5f,24.9f,25f,249f,250f,2490f,2491f,24900f,24901f,249000f,249001f})cases.Add(p=>S(p,"coinLuck",c));
  for(int k=0;k<120;k++){int a=rnd.Next(-20000,45000),b=rnd.Next(4),kk=rnd.Next(4);float t=(float)rnd.NextDouble()*2-0.5f,e=(float)(rnd.Next(-3,4)*0.05),coin=(float)(rnd.NextDouble()*30000);bool g=rnd.Next(2)==0,h=rnd.Next(2)==0,s=rnd.Next(3)==0,br=rnd.Next(3)==0;
   cases.Add(p=>{S(p,"ladyBugLuckTimeLeft",a);S(p,"luckPotion",(byte)b);S(p,"kiteLuckLevel",(byte)kk);S(p,"torchLuck",t);S(p,"equipmentBasedLuckBonus",e);S(p,"coinLuck",coin);S(p,"usedGalaxyPearl",g);S(p,"HasGardenGnomeNearby",h);S(p,"stinky",s);S(p,"brokenMirrorBadLuck",br);});}
  foreach(var set in cases){var p=N(playerT);set(p);var lantern=(bool)C(T("Terraria.GameContent.Events.LanternNight"),null,"get_LanternsUp");C(playerT,p,"RecalculateLuck");
   rows.Add(new{ladyBugLuckTimeLeft=(int)G(p,"ladyBugLuckTimeLeft"),torchLuck=U((float)G(p,"torchLuck")),luckPotion=(int)(byte)G(p,"luckPotion"),kiteLuckLevel=(int)(byte)G(p,"kiteLuckLevel"),usedGalaxyPearl=(bool)G(p,"usedGalaxyPearl"),lanternsUp=lantern,hasGardenGnomeNearby=(bool)G(p,"HasGardenGnomeNearby"),stinky=(bool)G(p,"stinky"),equipmentBasedLuckBonus=U((float)G(p,"equipmentBasedLuckBonus")),coinLuck=U((float)G(p,"coinLuck")),brokenMirrorBadLuck=(bool)G(p,"brokenMirrorBadLuck"),
    ladyBugLuck=U((float)C(playerT,p,"GetLadyBugLuck")),coinLuckBonus=U((float)C(playerT,p,"CalculateCoinLuck")),luck=U((float)G(p,"luck"))});}
  return rows;}
 static List<object> EquipMatrix(){var rows=new List<object>();string[] flags={"hasLuck_LuckyClover","hasLuck_WiltedClover","hasLuck_RavenFeather","hasLuck_LuckyHorseshoe","hasLuck_LuckyCoin"};
  for(int mask=0;mask<32;mask++)foreach(bool local in new[]{true,false}){var p=N(playerT);S(p,"whoAmI",local?0:1);((Array)G(main,"player")).SetValue(p,local?0:1);S(main,"myPlayer",0);string fail=null;
   try{C(playerT,p,"ResetEffects");for(int k=0;k<5;k++)if((mask>>k&1)==1)S(p,flags[k],true);C(playerT,p,"UpdateEquips",local?0:1);}catch(Exception e){fail=(e.InnerException??e).ToString();}
   rows.Add(new{mask,local,failure=fail,flagsAfter=flags.Select(f=>(bool)G(p,f)).ToArray(),equipmentBasedLuckBonus=U((float)G(p,"equipmentBasedLuckBonus"))});}
  foreach(var (item,name) in new[]{(158,"horseshoe"),(855,"luckyCoin")}){var p=N(playerT);S(p,"whoAmI",0);((Array)G(main,"player")).SetValue(p,0);string fail=null;
   try{var it=N(T("Terraria.Item"));C(it.GetType(),it,"SetDefaults",item);((Array)G(p,"armor")).SetValue(it,3);C(playerT,p,"ResetEffects");C(playerT,p,"UpdateEquips",0);}catch(Exception e){fail=(e.InnerException??e).ToString();}
   rows.Add(new{item,name,failure=fail,flagsAfter=flags.Select(f=>(bool)G(p,f)).ToArray(),equipmentBasedLuckBonus=U((float)G(p,"equipmentBasedLuckBonus"))});}
  return rows;}
 // ---- world for the Spawner calls ----
 const int W=400,H=600;static Array tiles;static List<object> tileList=new();
 static void BuildWorld(){S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",120d);S(main,"rockLayer",220d);tiles=Array.CreateInstance(T("Terraria.Tile"),W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  void Put(int x,int y,int type,int wall=0){var t=tiles.GetValue(x,y);C(t.GetType(),t,"active",true);S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);}
  for(int x=0;x<W;x++)for(int y=130;y<H;y++)Put(x,y,1);
  Put(100,140,367);Put(120,160,368);for(int x=200;x<206;x++)Put(x,150,367);for(int x=260;x<264;x++)Put(x,180,368);Put(300,150,367);Put(301,150,368);for(int x=330;x<350;x++)for(int y=140;y<160;y++)Put(x,y,367);for(int x=350;x<370;x++)for(int y=140;y<160;y++)Put(x,y,368);Put(5,150,368);Put(395,150,367);Put(150,128,0,2);
  for(int x=0;x<W;x++)for(int y=0;y<H;y++){var t=tiles.GetValue(x,y);bool a=(bool)C(t.GetType(),t,"active");if(a&&(ushort)G(t,"type")!=1||(ushort)G(t,"wall")!=0)tileList.Add(new{x,y,type=(int)(ushort)G(t,"type"),wall=(int)(ushort)G(t,"wall"),active=a});}}
 static List<object> ChosenTileMatrix(){var rows=new List<object>();
  var cases=new List<(int x,int y,int px,int py,int tile)>{(100,140,50,135,367),(120,160,50,135,368),(60,170,100,140,1),(60,170,120,160,1),(190,150,60,170,1),(270,175,60,170,1),(302,152,60,170,1),(3,150,60,170,1),(397,150,60,170,1),(80,200,80,190,1),(80,210,250,200,1),(150,135,150,129,1),(220,215,30,140,1),(30,140,20,138,1),(205,145,207,145,1),(345,170,340,165,1),(360,175,350,170,1)};
  int seed=900;foreach(var c in cases)foreach(int burn in new[]{0,7}){var sp=N(spawnerT);S(sp,"pX",c.px);S(sp,"pY",c.py);S(sp,"skyMob",false);S(sp,"noGroundWorms",false);S(sp,"noWorms",false);S(sp,"nearMarble",false);S(sp,"nearGranite",false);Seed(seed++,burn);var before=Rng();string fail=null;
   try{C(spawnerT,sp,"SetSpawnFlagsForChosenTile",c.x,c.y,c.y,c.tile,0);}catch(Exception e){fail=(e.InnerException??e).ToString();}
   rows.Add(new{c.x,c.y,c.px,c.py,c.tile,seed=seed-1,burn,before,failure=fail,nearMarble=(bool)G(sp,"nearMarble"),nearGranite=(bool)G(sp,"nearGranite"),waterTile=(bool)G(sp,"waterTile"),spawnUndergroundDesert=(bool)G(sp,"spawnUndergroundDesert"),surfaceSpawn=(bool)G(sp,"surfaceSpawn"),deeperThanRockLayer=(bool)G(sp,"deeperThanRockLayer"),isOcean=(bool)G(sp,"isOcean"),isBeach=(bool)G(sp,"isBeach"),after=Rng()});}
  return rows;}
 static List<object> SpawnRateMatrix(){var rows=new List<object>();int seed=5000;
  foreach(bool expert in new[]{false,true})foreach(int towns in new[]{0,1,2,3})foreach(float luck in new[]{0f,0.05f,-0.05f,-0.3f,-1f,-2f})foreach(float near in new[]{0f,2.5f})foreach(int burn in new[]{0,11}){
   var p=N(playerT);S(p,"active",true);S(p,"whoAmI",0);S(p,"position",new Vector2(60*16,120*16-42));S(p,"luck",luck);S(p,"townNPCs",towns);S(p,"nearbyActiveNPCs",near);((Array)G(main,"player")).SetValue(p,0);
   main.GetProperty("GameMode",F).SetValue(null,expert?1:0);var sp=N(spawnerT);Seed(seed++,burn);string fail=null;int sr=0,ms=0;object[] a=null;
   try{C(spawnerT,sp,"SetSpawnFlags",p);a=new object[]{p,0,0};spawnerT.GetMethod("GetSpawnRate",F).Invoke(sp,a);sr=(int)a[1];ms=(int)a[2];}catch(Exception e){fail=(e.InnerException??e).ToString();}
   rows.Add(new{expert=(bool)C(main,null,"get_expertMode"),towns,luck=U(luck),near=U(near),seed=seed-1,burn,failure=fail,spawnRate=sr,maxSpawns=ms,spawnFriendly=(bool)G(sp,"spawnFriendly"),spawnerLuck=U((float)G(sp,"luck")),after=Rng()});}
  return rows;}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));
  main=T("Terraria.Main");playerT=T("Terraria.Player");spawnerT=T("Terraria.NPC+Spawner");luckT=T("Terraria.GameContent.Luck");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"dayTime",true);S(main,"time",13500d);
  BuildWorld();var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var n=N(T("Terraria.NPC"));S(n,"whoAmI",i);npcs.SetValue(n,i);}
  var meta=new{ladyBugGoodLuckTime=(int)G(T("Terraria.NPC"),"ladyBugGoodLuckTime"),ladyBugBadLuckTime=(int)G(T("Terraria.NPC"),"ladyBugBadLuckTime"),defaultSpawnRate=(int)G(T("Terraria.NPC"),"defaultSpawnRate"),defaultMaxSpawns=(int)G(T("Terraria.NPC"),"defaultMaxSpawns"),
   sWidth=(int)C(T("Terraria.NPC"),null,"get_sWidth"),sHeight=(int)C(T("Terraria.NPC"),null,"get_sHeight"),underworldLayer=(int)C(main,null,"get_UnderworldLayer"),oceanDistance=(int)G(T("Terraria.WorldGen"),"oceanDistance"),beachDistance=(int)G(T("Terraria.WorldGen"),"beachDistance"),
   desertWalls=((bool[])G(T("Terraria.ID.WallID+Sets"),"AllowsUndergroundDesertEnemiesToSpawn")).Select((b,i)=>(b,i)).Where(z=>z.b).Select(z=>z.i).ToArray()};
  var result=new{desktopSha256=args[1],meta,world=new{width=W,height=H,worldSurface=120,rockLayer=220,solidRowsFrom=130,solidType=1,tiles=tileList},luck=LuckMatrix(),recalc=RecalcMatrix(),equip=EquipMatrix(),chosenTile=ChosenTileMatrix(),spawnRate=SpawnRateMatrix()};
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,result);Console.WriteLine("captured");}
}
