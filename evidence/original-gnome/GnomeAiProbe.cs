using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// Real, unmodified NPC.UpdateNPC of NPC 624 on declared worlds; every tick logs the NPC and the full Main.rand table.
public static class GnomeAiProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,npcT,playerT,tileT;static Array tiles;static int W,H;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 static string Where(Exception e){var x=e;while(x.InnerException!=null)x=x.InnerException;return x.GetType().Name+": "+x.Message+" @ "+x.StackTrace?.Split('\n').FirstOrDefault();}
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static void SetTile(int x,int y,int type,int wall,int slope=0,bool half=false){var t=tiles.GetValue(x,y);C(tileT,t,"active",type>=0);if(type>=0)S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);if(type>=0){C(tileT,t,"slope",(byte)slope);C(tileT,t,"halfBrick",half);}}
 static object Npc(object n){var p=(Vector2)G(n,"position");var ai=(float[])G(n,"ai");var fr=(Rectangle)G(n,"frame");
  return new{active=(bool)G(n,"active"),position=V(p),velocity=V((Vector2)G(n,"velocity")),oldPosition=V((Vector2)G(n,"oldPosition")),oldVelocity=V((Vector2)G(n,"oldVelocity")),direction=(int)G(n,"direction"),directionY=(int)G(n,"directionY"),
   oldDirection=(int)G(n,"oldDirection"),oldDirectionY=(int)G(n,"oldDirectionY"),spriteDirection=(int)G(n,"spriteDirection"),target=(int)G(n,"target"),oldTarget=(int)G(n,"oldTarget"),ai=ai.Select(U).ToArray(),life=(int)G(n,"life"),
   frameY=fr.Y,frameHeight=fr.Height,frameCounter=U(Convert.ToSingle(G(n,"frameCounter"))),rotation=U((float)G(n,"rotation")),collideX=(bool)G(n,"collideX"),collideY=(bool)G(n,"collideY"),gfxOffY=U((float)G(n,"gfxOffY")),stepSpeed=U((float)G(n,"stepSpeed")),
   justHit=(bool)G(n,"justHit"),netUpdate=(bool)G(n,"netUpdate"),stairFall=(bool)G(n,"stairFall"),soundDelay=(int)G(n,"soundDelay"),timeLeft=(int)G(n,"timeLeft"),wet=(bool)G(n,"wet"),alpha=(int)G(n,"alpha"),despawnEncouraged=(bool)G(n,"despawnEncouraged"),targetRect=Rect((Rectangle)G(n,"targetRect"))};}
 static int[] Rect(Rectangle r)=>new[]{r.X,r.Y,r.Width,r.Height};
 static object Run(JsonElement sc){
  W=sc.GetProperty("w").GetInt32();H=sc.GetProperty("h").GetInt32();S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",sc.GetProperty("surface").GetDouble());S(main,"rockLayer",sc.GetProperty("rock").GetDouble());
  tiles=Array.CreateInstance(tileT,W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(tileT),x,y);S(main,"tile",tiles);
  foreach(var e in sc.GetProperty("tiles").EnumerateArray()){var a=e.EnumerateArray().Select(v=>v.GetInt32()).ToArray();SetTile(a[0],a[1],a[2],a[3],a.Length>4?a[4]:0,a.Length>5&&a[5]!=0);}
  S(main,"dayTime",sc.GetProperty("day").GetBoolean());S(main,"time",sc.GetProperty("day").GetBoolean()?27000d:3600d);S(main,"raining",false);S(main,"bloodMoon",false);S(main,"eclipse",false);
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var n=N(npcT);S(n,"whoAmI",i);npcs.SetValue(n,i);}
  var pls=(Array)G(main,"player");for(int i=0;i<pls.Length;i++){var q=N(playerT);S(q,"whoAmI",i);pls.SetValue(q,i);}
  var p=sc.GetProperty("player");var pl=pls.GetValue(0);S(pl,"active",true);S(pl,"position",new Vector2((float)p.GetProperty("x").GetDouble(),(float)p.GetProperty("y").GetDouble()));S(pl,"width",20);S(pl,"height",42);S(pl,"statLife",500);S(pl,"statLifeMax",500);S(pl,"statLifeMax2",500);S(pl,"immuneTime",1000000);S(pl,"immune",true);
  S(main,"myPlayer",0);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),sc.GetProperty("seed").GetInt32()));
  var rows=new List<object>();string error=null;int slot=-1;object born=null;
  try{
   int bx=sc.GetProperty("bx").GetInt32(),by=sc.GetProperty("by").GetInt32();
   slot=(int)C(npcT,null,"NewNPC",null,bx,by,624,0,0f,0f,0f,0f,255);
   var n=npcs.GetValue(slot);born=Npc(n);var initial=Rng();int ticks=sc.GetProperty("ticks").GetInt32();
   foreach(var ev in sc.GetProperty("events").EnumerateArray()){}
   for(int t=0;t<ticks;t++){
    foreach(var ev in sc.GetProperty("events").EnumerateArray()){if(ev.GetProperty("tick").GetInt32()!=t)continue;var k=ev.GetProperty("op").GetString();
     if(k=="player"){S(pl,"position",new Vector2((float)ev.GetProperty("x").GetDouble(),(float)ev.GetProperty("y").GetDouble()));}
     else if(k=="tile"){SetTile(ev.GetProperty("x").GetInt32(),ev.GetProperty("y").GetInt32(),ev.GetProperty("type").GetInt32(),ev.GetProperty("wall").GetInt32());}}
    C(npcT,n,"UpdateNPC",slot);rows.Add(new{tick=t,npc=Npc(n),random=Rng()});
    if(!(bool)G(n,"active"))break;}
   var colT=T("Terraria.Collision");var dbg=new{solid=(bool)C(colT,null,"SolidCollision",new Vector2(640f,945f),14,30),solid2=(bool)C(colT,null,"SolidCollision",new Vector2(640f,900f),14,30),tileActive=(bool)C(tileT,tiles.GetValue(40,60),"active"),tileType=Convert.ToInt32(G(tiles.GetValue(40,60),"type")),solidFlag=((bool[])G(main,"tileSolid"))[1],maxX=(int)G(main,"maxTilesX"),maxY=(int)G(main,"maxTilesY"),sameTile=ReferenceEquals(G(main,"tile"),tiles)};
   return new{name=sc.GetProperty("name").GetString(),slot,born,initial,rows,error,dbg};
  }catch(Exception e){error=Where(e);return new{name=sc.GetProperty("name").GetString(),slot,born,initial=(object)null,rows,error};}
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");npcT=T("Terraria.NPC");playerT=T("Terraria.Player");tileT=T("Terraria.Tile");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"gameMenu",false);
  S(npcT,"savedBartender",true);S(npcT,"savedAngler",true);
  var projs=(Array)G(main,"projectile");for(int i=0;i<projs.Length;i++){var q=N(T("Terraria.Projectile"));S(q,"whoAmI",i);projs.SetValue(q,i);}
  var dust=(Array)G(main,"dust");for(int k=0;k<dust.Length;k++)dust.SetValue(N(T("Terraria.Dust")),k);
  using var doc=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"scenarios.json")));var outs=new List<object>();
  foreach(var sc in doc.RootElement.GetProperty("scenarios").EnumerateArray())outs.Add(Run(sc));
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=args[1],scenarios=outs});Console.WriteLine("captured "+outs.Count);
 }
}
