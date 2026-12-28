using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// Real, unmodified desktop 1.4.5.8 NPC.Spawner methods on a physical private copy, called by reflection:
//  - SetSpawnFlags(player) then SetSpawnFlagsForChosenTile(...) prepare the Spawner exactly as TrySpawnAnNPC does;
//    the random state BEFORE SetSpawnFlagsForChosenTile ("pre") and AFTER it ("entry") are recorded;
//  - SpawnAnNPC(x, y, tileType, wallType, inSafeX=false, target=0) for a tile BELOW the surface, day or night;
//    every NPC active after the call (slot order; pre-placed NPCs are listed in "before") and the 56-entry
//    table and cursor after the call are logged.
// World, statics, player fields, pre-placed NPCs and seeds are declared inputs; outputs are only logged.
static class UndergroundProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,playerT,spawnerT,npcT;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 const int W=400,H=1200;const double Surface=300,Rock=420;static Array tiles;
 static object Tile(int x,int y)=>tiles.GetValue(x,y);
 static void Set(int x,int y,int type,int wall,bool active=true){var t=Tile(x,y);C(t.GetType(),t,"active",active);S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);}
 static List<(int x,int y)> touched=new();
 static void Touch(int x,int y,int type,int wall,bool active=true){touched.Add((x,y));Set(x,y,type,wall,active);}
 static void Untouch(){foreach(var (x,y) in touched)Set(x,y,0,0,false);touched.Clear();}
 static void BuildWorld(){S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",Surface);S(main,"rockLayer",Rock);tiles=Array.CreateInstance(T("Terraria.Tile"),W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);}
 static void Statics(Dictionary<string,object> d){foreach(var kv in d)switch(kv.Key){
  case "dayTime":S(main,"dayTime",(bool)kv.Value);break;case "halloween":S(main,"halloween",(bool)kv.Value);break;case "xMas":S(main,"xMas",(bool)kv.Value);break;
  case "expert":main.GetProperty("GameMode",F).SetValue(null,(bool)kv.Value?1:0);break;case "fairyLog":S(spawnerT,"fairyLog",(bool)kv.Value);break;
  case "goldCritterChance":S(npcT,"goldCritterChance",Convert.ToInt32(kv.Value));break;case "savedStylist":S(npcT,"savedStylist",(bool)kv.Value);break;
  case "windSpeedTarget":S(main,"windSpeedTarget",Convert.ToSingle(kv.Value));break;case "moonPhase":S(main,"moonPhase",Convert.ToInt32(kv.Value));break;
  default:throw new Exception("static "+kv.Key);}}
 static object Npcs(){var a=(Array)G(main,"npc");var l=new List<object>();for(int i=0;i<a.Length;i++){var n=a.GetValue(i);if(!(bool)G(n,"active"))continue;var p=(Vector2)G(n,"position");int w=(int)G(n,"width"),h=(int)G(n,"height");var ai=(float[])G(n,"ai");
  l.Add(new{slot=i,type=(int)G(n,"type"),netID=(int)G(n,"netID"),position=new[]{U(p.X),U(p.Y)},width=w,height=h,ai2=U(ai[2]),target=(int)G(n,"target")});}return l;}
 static void ClearNpcs(){Array.Clear((int[])G(npcT,"spawnSlotProtected"));var a=(Array)G(main,"npc");for(int i=0;i<a.Length;i++){var n=N(npcT);S(n,"whoAmI",i);a.SetValue(n,i);}}
 static void Place(int slot,int type,int x,int y){var n=((Array)G(main,"npc")).GetValue(slot);C(npcT,n,"SetDefaults",type);S(n,"active",true);S(n,"position",new Vector2(x*16,y*16));}
 // Main.worldID is a getter over the active world file data: declare its id there
 static void SetWorldId(int v){var pr=main.GetProperty("worldID",F);if(pr.CanWrite){pr.SetValue(null,v);return;}
  var dataP=main.GetProperty("ActiveWorldFileData",F);var data=dataP!=null?dataP.GetValue(null):null;if(data==null){var dt=T("Terraria.IO.WorldFileData");data=N(dt);if(dataP!=null&&dataP.CanWrite)dataP.SetValue(null,data);else S(main,"ActiveWorldFileData",data);}
  var dtp=data.GetType().GetProperty("WorldId",F);if(dtp!=null&&dtp.CanWrite)dtp.SetValue(data,v);else S(data,"WorldId",v);
  if(Convert.ToInt32(pr.GetValue(null))!=v)throw new Exception("worldID not declared");}
 static object Case(int id,int seed,int burn,Dictionary<string,object> st,float luck,int x,int y,int tileType,int wallAtTile,int wallType,int px,int py,int playerWall,int playerTile,bool robe,bool wizardHat,bool shadowCandle,List<int[]> walls62,List<int[]> preNpcs,List<int[]> extraTiles){
  ClearNpcs();Statics(st);S(main,"time",3600d);
  foreach(var pn in preNpcs)Place(pn[0],pn[1],pn[2],pn[3]);Array.Clear((int[])G(npcT,"spawnSlotProtected"));
  Touch(x,y,tileType,wallAtTile);
  foreach(var w in walls62){var t=Tile(w[0],w[1]);touched.Add((w[0],w[1]));S(t,"wall",(ushort)62);}
  foreach(var e in extraTiles)Touch(e[0],e[1],e[2],0);
  {var t=Tile(px,py);touched.Add((px,py));S(t,"wall",(ushort)playerWall);if(playerTile>=0){C(t.GetType(),t,"active",true);S(t,"type",(ushort)playerTile);}}
  var p=N(playerT);S(p,"active",true);S(p,"whoAmI",0);S(p,"position",new Vector2(px*16+8-10,py*16+8-21));S(p,"luck",luck);S(p,"statLifeMax",100);S(p,"statLifeMax2",100);
  var armor=(Array)G(p,"armor");if(robe){var it=armor.GetValue(1);C(it.GetType(),it,"SetDefaults",1282);}if(wizardHat){var it=armor.GetValue(0);C(it.GetType(),it,"SetDefaults",238);}
  if(shadowCandle)C(playerT,p,"set_ZoneShadowCandle",true);
  ((Array)G(main,"player")).SetValue(p,0);
  var r=N(T("Terraria.Utilities.UnifiedRandom"),seed);for(int k=0;k<burn;k++)C(r.GetType(),r,"Next");S(main,"rand",r);
  var sp=N(spawnerT);string fail=null;object pre=null,entry=null,before=null,births=null,after=null,fields=null;
  try{C(spawnerT,sp,"SetSpawnFlags",p);pre=Rng();C(spawnerT,sp,"SetSpawnFlagsForChosenTile",x,y,y,tileType,wallType);S(sp,"spawnFriendly",false);
   fields=new{luck=U((float)G(sp,"luck")),waterTile=(bool)G(sp,"waterTile"),livingTree=(bool)G(sp,"livingTree"),noWorms=(bool)G(sp,"noWorms"),underGround=(bool)G(sp,"underGround"),deeperThanRockLayer=(bool)G(sp,"deeperThanRockLayer"),surfaceSpawn=(bool)G(sp,"surfaceSpawn"),
    nearMarble=(bool)G(sp,"nearMarble"),nearGranite=(bool)G(sp,"nearGranite"),spawnSpider=(bool)G(sp,"spawnSpider"),spawnUndergroundDesert=(bool)G(sp,"spawnUndergroundDesert"),offensiveToTim=(bool)G(sp,"offensiveToTim"),zoneShadowCandle=(bool)G(sp,"ZoneShadowCandle"),
    pX=(int)G(sp,"pX"),pY=(int)G(sp,"pY"),fairyLog=(bool)G(spawnerT,"fairyLog"),
    zoneCorrupt=(bool)G(sp,"ZoneCorrupt"),zoneCrimson=(bool)G(sp,"ZoneCrimson"),zoneSnow=(bool)G(sp,"ZoneSnow"),zoneJungle=(bool)G(sp,"ZoneJungle"),zoneHallow=(bool)G(sp,"ZoneHallow"),zoneGlowshroom=(bool)G(sp,"ZoneGlowshroom"),zoneGraveyard=(bool)G(sp,"ZoneGraveyard"),zoneDungeon=(bool)G(sp,"ZoneDungeon"),zoneMeteor=(bool)G(sp,"ZoneMeteor"),invaders=(bool)G(sp,"invaders"),
    expert=(bool)C(main,null,"get_expertMode"),dayTime=(bool)G(main,"dayTime"),halloween=(bool)G(main,"halloween"),goldCritterChance=(int)G(npcT,"goldCritterChance"),savedStylist=(bool)G(npcT,"savedStylist"),
    worldSurface=(double)G(main,"worldSurface"),rockLayer=(double)G(main,"rockLayer"),maxTilesX=(int)G(main,"maxTilesX"),maxTilesY=(int)G(main,"maxTilesY"),underworldLayer=(int)C(main,null,"get_UnderworldLayer"),wallAtTile=(int)(ushort)G(Tile(x,y),"wall")};
   entry=Rng();before=Npcs();C(spawnerT,sp,"SpawnAnNPC",x,y,tileType,wallType,false,0);births=Npcs();after=Rng();}
  catch(Exception e){fail=(e.InnerException??e).ToString();}
  Untouch();
  return new{id,seed,burn,statics=st.ToDictionary(k=>k.Key,k=>k.Value is float f?(object)U(f):k.Value),luck=U(luck),x,y,tileType,wallAtTile,wallType,px,py,playerWall,playerTile,robe,wizardHat,shadowCandle,walls62,preNpcs,extraTiles,failure=fail,fields,pre,entry,before,births,after};}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));
  main=T("Terraria.Main");playerT=T("Terraria.Player");spawnerT=T("Terraria.NPC+Spawner");npcT=T("Terraria.NPC");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);S(main,"dedServ",false);S(main,"gameMenu",false);
  S(npcT,"savedBartender",true);S(npcT,"savedAngler",true);S(npcT,"downedBoss3",false);
  // (fixture) TownNPCProfiles is constructed once with dedServ set, so its profiles skip texture requests; the Skeleton
  // Merchant's NewNPC reads it in GiveTownUniqueDataToNPCsThatNeedIt
  BuildWorld();ClearNpcs();var projs=(Array)G(main,"projectile");for(int i=0;i<projs.Length;i++){var q=N(T("Terraria.Projectile"));S(q,"whoAmI",i);projs.SetValue(q,i);}var pls=(Array)G(main,"player");for(int i=0;i<pls.Length;i++){var q=N(playerT);S(q,"whoAmI",i);pls.SetValue(q,i);}
  var cases=new List<object>();var fx=new Random(20261120);int id=0;
  // the world's cavern monsters: real NPC.setWorldMonsters under a declared world id, re-rolled per block of cases
  var tables=new List<object>();
  int[] ordinary={0,0,0,1,1,1,1,40,59,57,6,7,8,9,166,167,168,169,30,38,53,397,396,179,180,181,182,183,70,2,22,204,226,232,116,117,164,147,161,162,367,368,123,224};
  int[] edgeTiles={60,225,199,200,203,234,662,23,25,112,163,661};
  int[] wallsSet={0,0,0,0,1,2,63,196,197,198,199,4,5,62,86};
  float[] lucks={0f,0f,0.05f,-0.05f,0.5f,-0.5f,-1f,1f};
  int[] preTypes={453,480,483,354,624,624};
  for(int k=0;k<6000;k++){
   if(k%500==0){SetWorldId(fx.Next(1,1<<30));C(npcT,null,"SetWorldSpecificMonstersByWorldID");var cm=(int[,])G(npcT,"cavernMonsterType");tables.Add(new{fromCase=k,worldID=Convert.ToInt32(main.GetProperty("worldID",F).GetValue(null)),table=new[]{new[]{cm[0,0],cm[0,1],cm[0,2]},new[]{cm[1,0],cm[1,1],cm[1,2]}}});}
   var st=new Dictionary<string,object>{{"dayTime",fx.Next(2)==0},{"halloween",fx.Next(5)==0},{"xMas",fx.Next(6)==0},{"expert",fx.Next(2)==0},{"fairyLog",fx.Next(3)==0},
    {"goldCritterChance",fx.Next(3)==0?fx.Next(1,4):fx.Next(150,500)},{"savedStylist",fx.Next(3)==0},{"windSpeedTarget",(float)(fx.NextDouble()-0.5)},{"moonPhase",fx.Next(8)}};
   int band=fx.Next(10);int y=band switch{0=>fx.Next(301,331),1=>fx.Next(301,421),2=>new[]{301,330,331,419,420,421,809,810,811,989,990,1009,1010}[fx.Next(13)],3=>fx.Next(360,421),4=>fx.Next(811,1011),5=>fx.Next(1011,1100),_=>fx.Next(421,1011)};
   int x=fx.Next(40,360);int tile=fx.Next(25)==0?edgeTiles[fx.Next(edgeTiles.Length)]:ordinary[fx.Next(ordinary.Length)];
   int wall=wallsSet[fx.Next(wallsSet.Length)];int wallType=fx.Next(4)==0?wallsSet[fx.Next(wallsSet.Length)]:wall;
   int px=x+(fx.Next(2)==0?fx.Next(30,70):-fx.Next(30,70));px=Math.Clamp(px,2,W-3);int py=Math.Clamp(y-fx.Next(-20,20),2,H-3);
   int playerWall=new[]{0,0,0,244,4,62,2}[fx.Next(7)];int playerTile=fx.Next(6)==0?new[]{367,368}[fx.Next(2)]:-1;
   var walls62=new List<int[]>();if(fx.Next(5)==0){int r=fx.Next(1,16);int cx=x+fx.Next(-r,r+1),cy=y+fx.Next(-r,r+1);for(int a=0;a<fx.Next(1,4);a++)walls62.Add(new[]{Math.Clamp(cx+a,0,W-1),Math.Clamp(cy,0,H-1)});}
   var extra=new List<int[]>();if(fx.Next(6)==0){for(int a=0;a<fx.Next(1,4);a++)extra.Add(new[]{Math.Clamp(x+fx.Next(-30,31),0,W-1),Math.Clamp(y+fx.Next(-30,31),0,H-1),new[]{367,368}[fx.Next(2)]});}
   var pre=new List<int[]>();if(fx.Next(4)==0){for(int a=0;a<fx.Next(1,4);a++)pre.Add(new[]{150+a,preTypes[fx.Next(preTypes.Length)],Math.Clamp(x+fx.Next(-40,40),0,W-1),Math.Clamp(y-3,0,H-1)});}
   cases.Add(Case(id++,fx.Next(1,1000000),fx.Next(0,60),st,lucks[fx.Next(lucks.Length)],x,y,tile,wall,wallType,px,py,playerWall,playerTile,fx.Next(4)==0,fx.Next(8)==0,fx.Next(8)==0,walls62,pre,extra));}
  // focus batch (added after the first negative run): rare rolls need many attempts, so these cases sit in the
  // fairy / gnome depth bands with fairyLog set, ordinary dry tiles, gnome walls, and keep the world's last table
  var fy=new Random(20261121);int[] focusWalls={0,2,63,196,197,198,199,1};
  for(int k=0;k<24000;k++){
   var st=new Dictionary<string,object>{{"dayTime",fy.Next(2)==0},{"halloween",false},{"xMas",false},{"expert",fy.Next(2)==0},{"fairyLog",true},
    {"goldCritterChance",fy.Next(150,500)},{"savedStylist",false},{"windSpeedTarget",0f},{"moonPhase",0}};
   int y=fy.Next(3)==0?fy.Next(301,331):fy.Next(331,450);int x=fy.Next(40,360);int tile=new[]{0,1,40,59,30}[fy.Next(5)];int wall=focusWalls[fy.Next(focusWalls.Length)];
   int px=Math.Clamp(x+(fy.Next(2)==0?fy.Next(30,70):-fy.Next(30,70)),2,W-3);int py=Math.Clamp(y-fy.Next(-20,20),2,H-3);
   var pre=new List<int[]>();if(fy.Next(5)==0)pre.Add(new[]{150,624,Math.Clamp(x+fy.Next(-40,40),0,W-1),y-3});
   cases.Add(Case(id++,fy.Next(1,1000000),fy.Next(0,60),st,lucks[fy.Next(lucks.Length)],x,y,tile,wall,wall,px,py,new[]{0,0,244}[fy.Next(3)],-1,false,false,false,new List<int[]>(),pre,new List<int[]>()));}
  // cavern focus batch: ordinary cavern tiles and walls (no spider walls, no boundaries), varied flags
  var fc=new Random(20261122);
  for(int k=0;k<12000;k++){
   var st=new Dictionary<string,object>{{"dayTime",fc.Next(2)==0},{"halloween",fc.Next(5)==0},{"xMas",false},{"expert",fc.Next(2)==0},{"fairyLog",fc.Next(3)==0},
    {"goldCritterChance",fc.Next(150,500)},{"savedStylist",false},{"windSpeedTarget",0f},{"moonPhase",0}};
   int y=fc.Next(421,1011);int x=fc.Next(40,360);int tile=new[]{0,1,1,40,59,30,147,161,162,367,368,6,7}[fc.Next(13)];int wall=new[]{0,0,1,2,4,5}[fc.Next(6)];
   int px=Math.Clamp(x+(fc.Next(2)==0?fc.Next(30,70):-fc.Next(30,70)),2,W-3);int py=Math.Clamp(y-fc.Next(-20,20),2,H-3);
   var pre=new List<int[]>();if(fc.Next(6)==0)pre.Add(new[]{150,new[]{453,483,480}[fc.Next(3)],Math.Clamp(x+fc.Next(-40,40),0,W-1),y-3});
   cases.Add(Case(id++,fc.Next(1,1000000),fc.Next(0,60),st,lucks[fc.Next(lucks.Length)],x,y,tile,wall,wall,px,py,new[]{0,0,4}[fc.Next(3)],-1,fc.Next(4)==0,fc.Next(8)==0,fc.Next(8)==0,new List<int[]>(),pre,new List<int[]>()));}
  // spider-scan focus batch: a marble tile at the player's tile (the marble scan then draws nothing, so the
  // spider scan starts at the recorded "pre" state) and a line of wall 62 at distance d = 5..15 on one side,
  // so the scan's half-open edges (x - r .. x + r - 1, y - r .. y + r - 1) decide
  var fs=new Random(20261123);
  for(int k=0;k<5000;k++){
   var st=new Dictionary<string,object>{{"dayTime",fs.Next(2)==0},{"halloween",false},{"xMas",false},{"expert",false},{"fairyLog",false},
    {"goldCritterChance",400},{"savedStylist",fs.Next(2)==0},{"windSpeedTarget",0f},{"moonPhase",0}};
   int y=fs.Next(440,980);int x=fs.Next(60,340);int d=fs.Next(5,16);int side=fs.Next(4);var w62=new List<int[]>();
   for(int t=-16;t<=16;t++){if(side==0)w62.Add(new[]{x+d,y+t});else if(side==1)w62.Add(new[]{x-d,y+t});else if(side==2)w62.Add(new[]{x+t,y+d});else w62.Add(new[]{x+t,y-d});}
   int px=Math.Clamp(x+(fs.Next(2)==0?fs.Next(30,70):-fs.Next(30,70)),2,W-3);int py=Math.Clamp(y-fs.Next(-20,20),2,H-3);
   cases.Add(Case(id++,fs.Next(1,1000000),fs.Next(0,60),st,0f,x,y,new[]{0,1}[fs.Next(2)],0,0,px,py,0,367,false,false,false,w62,new List<int[]>(),new List<int[]>()));}
  // NPCID.FromNetId over every net ID a birth here can request (Spawner.SpawnNPC's pinky roll tests it == 1)
  var fromNetId=new Dictionary<string,int>();var fn=T("Terraria.ID.NPCID").GetMethod("FromNetId",F);for(int v=-70;v<=700;v++){if(v==0)continue;try{fromNetId[v.ToString()]=(int)fn.Invoke(null,new object[]{v});}catch(TargetInvocationException){}}
  // static tables the spawn path reads before IL_45d5 (for the update-49 reconstruction)
  bool[] B(Type t,string n)=>(bool[])G(t,n);
  var statics=new{tileSolid=B(main,"tileSolid"),tileSolidTop=B(main,"tileSolidTop"),wallHouse=B(main,"wallHouse"),
   inheritBelow=B(T("Terraria.ID.TileID+Sets"),"InheritTypeOfTileBelowForNPCSpawning"),desertWalls=B(T("Terraria.ID.WallID+Sets"),"AllowsUndergroundDesertEnemiesToSpawn")};
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=args[1],surface=Surface,rock=Rock,tables,fromNetId,statics,cases});Console.WriteLine("captured "+cases.Count);}
}
