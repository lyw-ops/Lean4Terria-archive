using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using System.Collections.Generic;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

public static class DrawProbe {
 const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game; static Type main,npc; static object instance,player;
 static SpriteBatch batch; static Color light=new Color(96,128,192,255);
 static List<object> draws;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo F(Type t,string n){for(;t!=null;t=t.BaseType){var f=t.GetField(n,B|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(n);}
 static object G(object o,string n)=>o is Type t?F(t,n).GetValue(null):F(o.GetType(),n).GetValue(o);
 static void S(object o,string n,object v){if(o is Type t)F(t,n).SetValue(null,v);else F(o.GetType(),n).SetValue(o,v);}
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(object o,string n,params object[] a){try{return(o is Type t?t:o.GetType()).InvokeMember(n,B|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o is Type?null:o,a);}catch(TargetInvocationException e)when(e.InnerException!=null){System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}}
 static uint U(float f)=>BitConverter.SingleToUInt32Bits(f);
 static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 static int[] R(Color c)=>new[]{(int)c.R,c.G,c.B,c.A};
 static object Rng(){var r=G(main,"rand");return new{index=Convert.ToUInt32(G(r,"inext")),table=((int[])G(r,"SeedArray")).ToArray()};}
 public static Color FixtureLight(int x,int y)=>light;
 public static void CaptureSprite(SpriteBatch b,Texture2D t,Vector2 p,Rectangle? source,Color color,float rotation,Vector2 origin,float scale,SpriteEffects effects,float depth)=>CaptureVectorSprite(b,t,p,source,color,rotation,origin,new Vector2(scale),effects,depth);
 public static void CaptureVectorSprite(SpriteBatch b,Texture2D t,Vector2 p,Rectangle? source,Color color,float rotation,Vector2 origin,Vector2 scale,SpriteEffects effects,float depth){
  var r=source.GetValueOrDefault(new Rectangle(0,0,t.Width,t.Height));
  draws.Add(new{position=V(p),source=new[]{r.X,r.Y,r.Width,r.Height},rgba=R(color),rotation=U(rotation),origin=V(origin),scale=V(scale),effects=(int)effects,depth=U(depth)});
 }
 static object Spawn(){
  var slots=(Array)G(main,"npc");for(int i=0;i<slots.Length;i++)if(slots.GetValue(i)!=null)S(slots.GetValue(i),"active",false);
  Array.Clear((int[])G(npc,"spawnSlotProtected"));
  int slot=(int)C(npc,"NewNPC",null,2200,3200,685,0,0f,0f,0f,0f,255);
  if(slot!=0)throw new Exception("unexpected spawn slot");return slots.GetValue(slot);
 }
 static object State(object n){
  var r=new Dictionary<string,object>();
  foreach(var k in new[]{"position","velocity","oldPosition","oldVelocity","netOffset"})r[k]=V((Vector2)G(n,k));
  foreach(var k in new[]{"scale","rotation","gfxOffY","stepSpeed"})r[k]=U((float)G(n,k));
  foreach(var k in new[]{"width","height","direction","directionY","oldDirection","oldDirectionY","spriteDirection","target","oldTarget","life","lifeMax","timeLeft","friendlyRegen","alpha","aiAction","soundDelay"})r[k]=G(n,k);
  foreach(var k in new[]{"active","collideX","collideY","wet","stairFall","justHit","netUpdate","despawnEncouraged"})r[k]=G(n,k);
  r["ai"]=((float[])G(n,"ai")).Select(U).ToArray();r["localAI"]=((float[])G(n,"localAI")).Select(U).ToArray();r["oldPos"]=((Vector2[])G(n,"oldPos")).Select(V).ToArray();r["oldRot"]=((float[])G(n,"oldRot")).Select(U).ToArray();
  var f=(Rectangle)G(n,"frame");var t=(Rectangle)G(n,"targetRect");r["frame"]=new[]{f.X,f.Y,f.Width,f.Height};r["targetRect"]=new[]{t.X,t.Y,t.Width,t.Height};r["frameCounter"]=U((float)(double)G(n,"frameCounter"));
  return r;
 }
 static void Texture(){
  var a=(Array)G(T("Terraria.GameContent.TextureAssets"),"Npc");
  var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);
  F(typeof(Texture2D),"<Width>k__BackingField").SetValue(tex,32);F(typeof(Texture2D),"<Height>k__BackingField").SetValue(tex,28);
  var asset=N(a.GetType().GetElementType(),"Images/NPC_685");asset.GetType().GetProperty("Value",B).SetValue(asset,tex);
  var state=asset.GetType().GetProperty("State",B);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));a.SetValue(asset,685);
 }
 static object Draw(object n,Vector2 screen){draws=new();var before=State(n);var rng=Rng();C(instance,"DrawNPCDirect",batch,n,false,screen);return new{before,screen=V(screen),light=R(light),draws,rngBefore=rng,rngAfter=Rng()};}
 static List<object> Posed(){
  var cases=new List<object>();int i=0;
  var deltas=new[]{Vector2.Zero,new Vector2(5.5f,0),new Vector2(-12f,3f),new Vector2(12f,5f),new Vector2(25f,0),new Vector2(40f,-11f)};
  var cameras=new[]{new Vector2(1750.25f,1980.5f),new Vector2(0.5f,-3.25f),new Vector2(2300.75f,3400.25f)};
  foreach(int dir in new[]{-1,1})foreach(float gfx in new[]{0f,3.5f,-2.25f})foreach(float scale in new[]{0.75f,1f,1.3f})foreach(float rotation in new[]{0f,0.17f,-0.31f})foreach(int alpha in new[]{0,64,175,255})foreach(var delta in deltas){
   var n=Spawn();var pos=new Vector2(2190.75f,3172.25f);S(n,"position",pos);S(n,"direction",i%2==0?dir:-dir);S(n,"spriteDirection",dir);S(n,"gfxOffY",gfx);S(n,"scale",scale);S(n,"rotation",rotation);S(n,"alpha",alpha);
   // Do not tie velocity to delta/camera indices: every delta must be exercised
   // grounded as well as airborne, including the 20/30-pixel clamp ranges.
   int motion=(i/6)%3;S(n,"velocity",new Vector2(1.7f,motion==0?0f:motion==1?-2.5f:1.25f));
   var trail=(Vector2[])G(n,"oldPos");trail[9]=i%7==0?Vector2.Zero:pos+delta;
   light=i%3==0?new Color(96,128,192,255):i%3==1?Color.White:new Color(255,37,0,100);
   cases.Add(Draw(n,cameras[i%3]));i++;
  }
  foreach(float x in new[]{-15.75f,-2.01f,-2f,-1.99f,-0.5f,0f,0.5f,1.99f,2f,2.01f,13.99f,14f,14.01f,15.99f})foreach(float vy in new[]{0f,0.125f})foreach(float cameraY in new[]{3150.5f,3205.75f}){
   var n=Spawn();S(n,"position",new Vector2(2190.75f,3172.25f));S(n,"velocity",new Vector2(0,vy));light=new Color(96,128,192,255);
   cases.Add(Draw(n,new Vector2(2190.75f+15-x,cameraY)));
  }
  return cases;
 }
 static List<object> Continuous(){
  var cases=new List<object>();
  foreach(int direction in new[]{-1,1}){
   var n=Spawn();S(player,"position",new Vector2(direction==1?2360:2040,3158));S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),1212));
   for(int tick=0;tick<360;tick++){
    var before=State(n);var rng=Rng();C(n,"UpdateNPC",0);var after=State(n);var afterRng=Rng();
    var camera=new Vector2(1750.25f+(tick%3)*0.25f,2800.5f);light=new Color(96,128,192,255);
    cases.Add(new{direction,tick,before,after,rngBefore=rng,rngAfter=afterRng,drawing=Draw(n,camera)});
   }
  }
  return cases;
 }
 public static void Main(string[] args){
  AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(AppContext.BaseDirectory,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"Terraria.exe"));Run(args);
 }
 [MethodImpl(MethodImplOptions.NoInlining)]static void Run(string[] args){
  Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"save"));S(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));
  main=T("Terraria.Main");npc=T("Terraria.NPC");instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),1212));C(main,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"worldSurface",115d);S(main,"rockLayer",170d);S(main,"dayTime",true);S(main,"time",12500d);
  S(main,"maxTilesX",360);S(main,"maxTilesY",600);S(main,"rightWorld",5760f);S(main,"bottomWorld",9600f);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(main,"screenPosition",new Vector2(1750.25f,2800.5f));
  var slots=(Array)G(main,"npc");for(int i=0;i<slots.Length;i++)slots.SetValue(N(npc),i);
  var projectiles=(Array)G(main,"projectile");for(int i=0;i<projectiles.Length;i++)projectiles.SetValue(N(T("Terraria.Projectile")),i);
  var players=(Array)G(main,"player");for(int i=0;i<players.Length;i++)players.SetValue(N(T("Terraria.Player")),i);player=players.GetValue(0);S(player,"active",true);S(player,"position",new Vector2(2360,3158));
  var tiles=Array.CreateInstance(T("Terraria.Tile"),360,600);var active=T("Terraria.Tile").GetMethod("active",B,null,new[]{typeof(bool)},null);
  for(int x=0;x<360;x++)for(int y=0;y<600;y++){var t=N(T("Terraria.Tile"));if(y>=200){active.Invoke(t,new object[]{true});S(t,"type",(ushort)44);}tiles.SetValue(t,x,y);}S(main,"tile",tiles);((bool[])G(main,"tileSolid"))[44]=true;
  Texture();batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);
  var mode=((int[])G(T("Terraria.ID.NPCID+Sets"),"TrailingMode"))[685];var sample=Spawn();var length=((Vector2[])G(sample,"oldPos")).Length;
  var posed=Posed();var continuous=Continuous();
  using var stream=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(stream,new{desktopSha256=args[1],trailingMode=mode,trailLength=length,posed,continuous});
 }
}
