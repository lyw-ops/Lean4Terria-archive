using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// Real, unmodified desktop 1.4.5.8 NPC.Spawner methods on a physical private copy, called by reflection:
//  - SetSpawnFlags(player) + SetSpawnFlagsForChosenTile(...) prepare the Spawner exactly as TrySpawnAnNPC does;
//    the random state AFTER them is recorded as the declared ENTRY state of SpawnAnNPC;
//  - SpawnAnNPC(x, y, tileType, wallType, inSafeX=false, target=0) at night; every NPC born (slot order),
//    the 56-entry table and cursor after the call are logged;
//  - GetZombieSettings(out ...) for starting-health / active-player combinations.
// World, statics, player fields and seeds are declared inputs; outputs are only logged.
public static class GnomeProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,playerT,spawnerT,npcT;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);
 static List<object> points=new List<object>();
 public static void CapturePoint(int tag){points.Add(new{tag,random=Rng()});}
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 const int W=400,H=600,Ground=150;static Array tiles;
 static object Tile(int x,int y)=>tiles.GetValue(x,y);
 static void Put(int x,int y,int type,int wall=0){var t=Tile(x,y);C(t.GetType(),t,"active",true);S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);}
 static void BuildWorld(){S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",200d);S(main,"rockLayer",300d);tiles=Array.CreateInstance(T("Terraria.Tile"),W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  for(int x=0;x<W;x++){int g=GroundAt(x);Put(x,g,2);for(int y=g+1;y<H;y++)Put(x,y,0);}}
 static int GroundAt(int x)=>x>=300&&x<390?180:x>=100&&x<160?230:Ground;
 static void Statics(Dictionary<string,object> d){foreach(var kv in d)switch(kv.Key){
  case "moonPhase":S(main,"moonPhase",Convert.ToInt32(kv.Value));break;case "raining":S(main,"raining",(bool)kv.Value);break;case "windSpeedTarget":S(main,"windSpeedTarget",Convert.ToSingle(kv.Value));break;
  case "bloodMoon":S(main,"bloodMoon",(bool)kv.Value);break;case "halloween":S(main,"halloween",(bool)kv.Value);break;case "xMas":S(main,"xMas",(bool)kv.Value);break;case "expert":main.GetProperty("GameMode",F).SetValue(null,(bool)kv.Value?1:0);break;
  case "fireFlyChance":S(npcT,"fireFlyChance",Convert.ToInt32(kv.Value));break;case "fireFlyMultiple":S(npcT,"fireFlyMultiple",Convert.ToInt32(kv.Value));break;case "fairyLog":S(spawnerT,"fairyLog",(bool)kv.Value);break;
  case "activePlayers":S(T("Terraria.Main+CurrentFrameFlags"),"ActivePlayersCount",Convert.ToInt32(kv.Value));break;default:throw new Exception("static "+kv.Key);}}
 static object Npcs(){var a=(Array)G(main,"npc");var l=new List<object>();for(int i=0;i<a.Length;i++){var n=a.GetValue(i);if(!(bool)G(n,"active")||(int)G(n,"whoAmI")>=100&&(int)G(n,"whoAmI")<110&&false)continue;var p=(Vector2)G(n,"position");int w=(int)G(n,"width"),h=(int)G(n,"height");var ai=(float[])G(n,"ai");
  l.Add(new{slot=i,type=(int)G(n,"type"),netID=(int)G(n,"netID"),position=new[]{U(p.X),U(p.Y)},width=w,height=h,bottom=new[]{U(p.X+w/2),U(p.Y+h)},ai2=U(ai[2]),target=(int)G(n,"target"),life=(int)G(n,"life"),lifeMax=(int)G(n,"lifeMax"),damage=(int)G(n,"damage"),defense=(int)G(n,"defense"),aiStyle=(int)G(n,"aiStyle"),knockBackResist=U((float)G(n,"knockBackResist")),rarity=(int)G(n,"rarity"),scale=U((float)G(n,"scale")),alpha=(int)G(n,"alpha"),value=U((float)G(n,"value")),npcSlots=U((float)G(n,"npcSlots")),direction=(int)G(n,"direction"),spriteDirection=(int)G(n,"spriteDirection"),friendly=(bool)G(n,"friendly"),townNPC=(bool)G(n,"townNPC"),noGravity=(bool)G(n,"noGravity"),noTileCollide=(bool)G(n,"noTileCollide"),timeLeft=(int)G(n,"timeLeft"),homeless=(bool)G(n,"homeless")});}return l;}
 static void ClearNpcs(){Array.Clear((int[])G(npcT,"spawnSlotProtected"));var a=(Array)G(main,"npc");for(int i=0;i<a.Length;i++){var n=N(npcT);S(n,"whoAmI",i);a.SetValue(n,i);}}
 static object Case(int id,int seed,int burn,Dictionary<string,object> st,float luck,int statLifeMax,int x,int tileType,int wallAtTile,int playerWall,int gnomes,bool day,int zone){
  ClearNpcs();Statics(st);S(main,"dayTime",day);S(main,"time",day?27000d:3600d);points=new List<object>();
  { var arr=(Array)G(main,"npc");for(int g=0;g<gnomes;g++){var gn=arr.GetValue(100+g);S(gn,"active",true);S(gn,"type",624);S(gn,"netID",624);} }
  // tile under the spawn, the wall behind it, and the wall at the player's tile (244 = living tree)
  int gy=GroundAt(x);Put(x,gy,tileType,wallAtTile);int px=x<300?x+60:x-120;var pt=Tile(px,Ground-2);S(pt,"wall",(ushort)playerWall);
  var p=N(playerT);S(p,"active",true);S(p,"whoAmI",0);S(p,"position",new Vector2(px*16+8-10,(Ground-2)*16+8-21));S(p,"luck",luck);S(p,"statLifeMax",statLifeMax);S(p,"statLifeMax2",statLifeMax);if(zone==1)C(playerT,p,"set_ZoneCorrupt",true);if(zone==2)C(playerT,p,"set_ZoneCrimson",true);((Array)G(main,"player")).SetValue(p,0);
  var r=N(T("Terraria.Utilities.UnifiedRandom"),seed);for(int k=0;k<burn;k++)C(r.GetType(),r,"Next");S(main,"rand",r);
  var sp=N(spawnerT);string fail=null;object entry=null,before=null;List<object> births=null;object after=null;object fields=null;
  try{C(spawnerT,sp,"SetSpawnFlags",p);C(spawnerT,sp,"SetSpawnFlagsForChosenTile",x,gy,gy,tileType,wallAtTile);S(sp,"spawnFriendly",false);
   fields=new{luck=U((float)G(sp,"luck")),raining=(bool)G(sp,"raining"),waterTile=(bool)G(sp,"waterTile"),livingTree=(bool)G(sp,"livingTree"),fairyLog=(bool)G(spawnerT,"fairyLog"),numberOfActivePlayers=(int)G(sp,"numberOfActivePlayers"),playerHasStartingHealth=(bool)G(sp,"playerHasStartingHealth"),
    zoneCorrupt=(bool)G(sp,"ZoneCorrupt"),zoneCrimson=(bool)G(sp,"ZoneCrimson"),zoneSnow=(bool)G(sp,"ZoneSnow"),zoneJungle=(bool)G(sp,"ZoneJungle"),zoneGraveyard=(bool)G(sp,"ZoneGraveyard"),zoneDungeon=(bool)G(sp,"ZoneDungeon"),zoneMeteor=(bool)G(sp,"ZoneMeteor"),surfaceSpawn=(bool)G(sp,"surfaceSpawn"),
    tooWindy=(bool)C(npcT,null,"get_TooWindyForButterflies"),expert=(bool)C(main,null,"get_expertMode"),moonPhase=(int)G(main,"moonPhase"),halloween=(bool)G(main,"halloween"),xMas=(bool)G(main,"xMas"),fireFlyChance=(int)G(npcT,"fireFlyChance"),fireFlyMultiple=(int)G(npcT,"fireFlyMultiple"),
    icesSnow=((bool[])G(T("Terraria.ID.TileID+Sets"),"IcesSnow"))[tileType],worldSurface=(double)G(main,"worldSurface"),rockLayer=(double)G(main,"rockLayer"),maxTilesY=(int)G(main,"maxTilesY"),wallAtTile=(int)(ushort)G(Tile(x,gy),"wall"),bloodMoon=(bool)G(main,"bloodMoon")};
   entry=Rng();before=Npcs();C(spawnerT,sp,"SpawnAnNPC",x,gy,tileType,wallAtTile,false,0);births=((List<object>)Npcs());after=Rng();}
  catch(Exception e){fail=(e.InnerException??e).ToString();}
  Put(x,gy,2,0);S(pt,"wall",(ushort)0);
  return new{points,gnomes,day,id,seed,burn,statics=st.ToDictionary(k=>k.Key,k=>k.Value is float f?(object)U(f):k.Value),luck=U(luck),statLifeMax,x,y=gy,tileType,wallAtTile,playerWall,failure=fail,fields,entry,before,births,after};}
 static List<object> Settings(){var rows=new List<object>();foreach(int life in new[]{100,99,101,140,400})foreach(int n in new[]{1,2,3,4,5,9}){
  S(T("Terraria.Main+CurrentFrameFlags"),"ActivePlayersCount",n);var p=N(playerT);S(p,"active",true);S(p,"statLifeMax",life);S(p,"position",new Vector2(160*16,(Ground-3)*16));((Array)G(main,"player")).SetValue(p,0);
  foreach(int seed in new[]{3,17}){S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));var sp=N(spawnerT);C(spawnerT,sp,"SetSpawnFlags",p);var a=new object[]{0,false,0,0};spawnerT.GetMethod("GetZombieSettings",F).Invoke(sp,a);
   rows.Add(new{life,activePlayers=n,seed,playerHasStartingHealth=(bool)G(sp,"playerHasStartingHealth"),numberOfActivePlayers=(int)G(sp,"numberOfActivePlayers"),family=(int)a[0],canSpawnArmed=(bool)a[1],torch=(int)a[2],maggot=(int)a[3],after=Rng()});}}
  return rows;}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));
  main=T("Terraria.Main");playerT=T("Terraria.Player");spawnerT=T("Terraria.NPC+Spawner");npcT=T("Terraria.NPC");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);S(main,"gameMenu",false);
  S(npcT,"savedBartender",true);S(npcT,"savedAngler",true);S(npcT,"downedBoss3",false);
  BuildWorld();ClearNpcs();var projs=(Array)G(main,"projectile");for(int i=0;i<projs.Length;i++){var q=N(T("Terraria.Projectile"));S(q,"whoAmI",i);projs.SetValue(q,i);}var pls=(Array)G(main,"player");for(int i=0;i<pls.Length;i++){var q=N(playerT);S(q,"whoAmI",i);pls.SetValue(q,i);}
  var cases=new List<object>();var fx=new Random(20261119);int id=0;
  int[] tilesSet={2,2,2,2,0,1,53,147,161};int[] walls={0,0,0,2,63,196,197,199,5,1,244,86};float[] lucks={0f,0f,0.05f,-0.05f,0.5f,-0.5f,-1f,1f};
  for(int k=0;k<5000;k++){var st=new Dictionary<string,object>{{"moonPhase",fx.Next(8)},{"raining",fx.Next(4)==0},{"windSpeedTarget",fx.Next(4)==0?0.5f:(float)(fx.NextDouble()*0.6-0.3)},{"halloween",false},{"xMas",false},{"expert",fx.Next(2)==0},
    {"fireFlyChance",fx.Next(30,400)},{"fireFlyMultiple",fx.Next(30,400)},{"bloodMoon",fx.Next(12)==0},{"fairyLog",fx.Next(8)==0},{"activePlayers",1}};
   int tile=tilesSet[fx.Next(tilesSet.Length)];int wall=walls[fx.Next(walls.Length)];int x=fx.Next(3)==0?fx.Next(300,380):fx.Next(4)==0?fx.Next(100,160):fx.Next(60,300);bool day=fx.Next(6)!=0;
   cases.Add(Case(id++,fx.Next(1,1000000),fx.Next(0,60),st,lucks[fx.Next(lucks.Length)],100,x,tile,wall,fx.Next(3)==0?244:0,fx.Next(5)==0?fx.Next(1,4):0,day,fx.Next(8)==0?1:fx.Next(8)==0?2:0));}
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=args[1],ground=Ground,cases,settings=new object[0]});Console.WriteLine("captured "+cases.Count);}
}
