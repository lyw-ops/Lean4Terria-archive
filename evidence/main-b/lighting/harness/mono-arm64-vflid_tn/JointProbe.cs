using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// main-B joint lighting probe INSIDE the shipped Mono (physical copy of Terraria.bin.osx launching this assembly).
// Reflection only on an unmodified physical copy of Terraria.exe. Runs the real Lighting.LightTiles(Main.GetAreaToLight()),
// LightingEngine, TileLightScanner (GetTileMask/GetTileLight on the real worker threads), Main.UpdateSceneMetrics,
// WorldMap.UpdateLighting, Main.ApplyColorOfTheSkiesToTiles, Lighting.AddLight and Lighting.GetColor over a Main.tile
// filled from the Lean runtime's own Tile encoding of a real world (tiles.txt), driven by scenario.txt.
// Output records are the same as ../JointLighting.lean (minus its I lines).
static class JointProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static object GS(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static MethodInfo M(Type t,string n,params Type[] p)=>t.GetMethod(n,F,null,p,null)??throw new MissingMethodException(t.FullName,n);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod,null,o,a);
 static uint U(float v)=>BitConverter.ToUInt32(BitConverter.GetBytes(v),0);
 static string V(Vector3 v)=>U(v.X)+" "+U(v.Y)+" "+U(v.Z);
 static string Rc(Rectangle r)=>r.X+" "+r.Y+" "+r.Width+" "+r.Height;
 static string B(bool b)=>b?"1":"0";
 static Type MainT,LE,FR,Lighting,TileT,MapT,MapHelperT;
 static object engine,player,metrics,sceneState,captureCamera;
 static int MaxX,MaxY;static Array tiles;

 static object FRnew(ulong s){var r=RuntimeHelpers.GetUninitializedObject(FR);M(FR,"set_Seed",typeof(ulong)).Invoke(r,new object[]{s});return r;}
 static ulong Seed(object r)=>(ulong)M(FR,"get_Seed").Invoke(r,null);
 static object Scanner=>G(engine,"_tileScanner");
 const ulong P=1099511628211UL;
 static string MapLine(object map){
  var c=(Vector3[])G(map,"_colors");var mk=(Array)G(map,"_mask");ulong h=14695981039346656037UL;
  unchecked{foreach(var v in c){h=(h^U(v.X))*P;h=(h^U(v.Y))*P;h=(h^U(v.Z))*P;}for(int i=0;i<mk.Length;i++)h=(h^Convert.ToByte(mk.GetValue(i)))*P;}
  return "M "+G(map,"<NonVisiblePadding>k__BackingField")+" "+G(map,"<Width>k__BackingField")+" "+G(map,"<Height>k__BackingField")+" "
   +U((float)G(map,"<LightDecayThroughAir>k__BackingField"))+" "+U((float)G(map,"<LightDecayThroughSolid>k__BackingField"))+" "+U((float)G(map,"<LightDecayThroughCrackedBrick>k__BackingField"))+" "
   +V((Vector3)G(map,"<LightDecayThroughWater>k__BackingField"))+" "+V((Vector3)G(map,"<LightDecayThroughHoney>k__BackingField"))+" "+Seed(G(map,"_random"))+" "+c.Length+" "+mk.Length+" "+h;
 }
 static string Lights(string n){var l=(IList)G(engine,n);var s=l.Count.ToString();foreach(var it in l){var p=(Point)G(it,"Position");s+=" "+p.X+" "+p.Y+" "+V((Vector3)G(it,"Color"));}return s;}
 static float Brightness()=>(float)Lighting.GetProperty("GlobalBrightness",F).GetValue(null,null);
 static void State(){
  var upd=GS(MainT,"updateMap");string u=upd==null?"0 0 0 0 0":"1 "+Rc((Rectangle)upd);var sc=Scanner;
  w.WriteLine("E "+Convert.ToInt32(G(engine,"_state"))+" "+(uint)G(engine,"_perFrameLightSwapUpdateCount")+" "+Rc((Rectangle)G(engine,"_activeProcessedArea"))+" "+Rc((Rectangle)G(engine,"_workingProcessedArea"))
   +" | "+Lights("_perFrameLights")+" | "+Lights("_oldPerFrameLights")+" | "+Seed(G(sc,"_random"))+" "+B((bool)G(sc,"_drawInvisibleWalls"))
   +" | "+GS(MainT,"mapDelay")+" "+GS(MainT,"renderCount")+" "+u+" | "+U(Brightness()));
  w.WriteLine(MapLine(G(engine,"_activeLightMap")));w.WriteLine(MapLine(G(engine,"_workingLightMap")));
 }
 // ---------- scenario inputs ----------
 static int camX,camY,camW,camH;static byte skyR=255,skyG=255,skyB=255;static bool day=true,blind=false,echo=false;static double time=27000;static uint count=100;
 static float[] liquidAlpha;
 static void ApplyInputs(){
  SS(MainT,"gameMenu",false);SS(MainT,"gamePaused",false);SS(MainT,"netMode",0);SS(MainT,"myPlayer",0);
  SS(MainT,"screenPosition",new Vector2(camX,camY));SS(MainT,"screenWidth",camW);SS(MainT,"screenHeight",camH);
  S(player,"position",new Vector2(camX+camW/2f,camY+camH/2f));
  SS(MainT,"mapEnabled",true);SS(MapHelperT,"sceneArea",new Rectangle(0,0,MaxX,MaxY));SS(MainT,"waterStyle",0);
  S(player,"nightVision",false);S(player,"blind",blind);S(player,"blackout",false);S(player,"headcovered",false);S(player,"CanSeeInvisibleBlocks",false);
  S(sceneState,"airLightDecay",1f);S(sceneState,"solidLightDecay",1f);SS(MainT,"_gameUpdateCount",count);S(captureCamera,"_activeSettings",null);
  Field(metrics.GetType(),"<EchoMonolith>k__BackingField").SetValue(metrics,echo);
  Field(metrics.GetType(),"<PerspectivePlayer>k__BackingField").SetValue(metrics,player);
  SS(MainT,"mouseTextColor",(byte)255);SS(MainT,"DiscoR",255);SS(MainT,"DiscoG",0);SS(MainT,"DiscoB",0);SS(MainT,"demonTorch",0f);
  SS(MainT,"GlobalTimeWrappedHourly",0f);SS(MainT,"timeForVisualEffects",0d);SS(MainT,"dayTime",day);SS(MainT,"time",time);SS(MainT,"raining",false);
  SS(MainT,"sundialCooldown",0);SS(MainT,"moondialCooldown",0);SS(MainT,"shimmerDarken",0f);SS(MainT,"cageFrames",25);
  for(int i=0;i<liquidAlpha.Length;i++)liquidAlpha[i]=i==0?1f:0f;
  var jm=(byte[,])GS(MainT,"jellyfishCageMode");for(int i=0;i<jm.GetLength(0);i++)for(int j=0;j<jm.GetLength(1);j++)jm[i,j]=0;
  SS(MainT,"ColorOfTheSkies",new Color(skyR,skyG,skyB));M(MainT,"ApplyColorOfTheSkiesToTiles").Invoke(null,null);
 }
 static void Fresh(ulong a,ulong b,ulong c){
  engine=Activator.CreateInstance(LE);SS(Lighting,"_activeEngine",engine);
  S(Scanner,"_random",FRnew(a));S(G(engine,"_activeLightMap"),"_random",FRnew(b));S(G(engine,"_workingLightMap"),"_random",FRnew(c));
 }
 static void Step(){
  count++;ApplyInputs();
  var area=(Rectangle)M(MainT,"GetAreaToLight").Invoke(null,null);w.WriteLine("A "+Rc(area));
  string err=null;try{M(Lighting,"LightTiles",typeof(Rectangle)).Invoke(null,new object[]{area});}
  catch(TargetInvocationException e){err=e.InnerException.GetType().FullName+" "+e.InnerException.Message;}
  w.WriteLine(err==null?"X ok":"X ex "+err);State();
 }
 static void Query(){
  ApplyInputs();
  int x0=(int)Math.Floor(camX/16f),y0=(int)Math.Floor(camY/16f),x1=(int)Math.Floor((camX+camW)/16f),y1=(int)Math.Floor((camY+camH)/16f);
  var gc=M(Lighting,"GetColor",typeof(int),typeof(int));var sb=new System.Text.StringBuilder();
  for(int i=x0;i<=x1;i++)for(int j=y0;j<=y1;j++){var c=(Color)gc.Invoke(null,new object[]{i,j});sb.Append(" "+(((uint)c.R<<24)|((uint)c.G<<16)|((uint)c.B<<8)|c.A).ToString("x"));}
  w.WriteLine("Q "+x0+" "+y0+" "+(x1-x0+1)+" "+(y1-y0+1)+sb);
 }
 static void LoadTiles(string path){
  var ctor=TileT.GetConstructor(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,Type.EmptyTypes,null);
  var fs=new[]{"type","wall","liquid","sTileHeader","bTileHeader","bTileHeader2","bTileHeader3","frameX","frameY"}.Select(n=>Field(TileT,n)).ToArray();
  int filled=0;
  foreach(var line in File.ReadLines(path)){
   var t=line.Split(' ');
   if(t[0]=="W"){MaxX=int.Parse(t[1]);MaxY=int.Parse(t[2]);tiles=Array.CreateInstance(TileT,MaxX,MaxY);
    for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++)tiles.SetValue(ctor.Invoke(null),x,y);continue;}
   if(t[0]!="T")continue;int cx=int.Parse(t[1]),y0=int.Parse(t[2]),n=int.Parse(t[3]);
   for(int k=0;k<n;k++){var cell=t[4+k];if(cell=="-")throw new Exception("null cell in dump");var v=cell.Split(',');var tile=tiles.GetValue(cx,y0+k);
    for(int f=0;f<9;f++)fs[f].SetValue(tile,Convert.ChangeType(long.Parse(v[f]),fs[f].FieldType));filled++;}
  }
  Console.Error.WriteLine("tiles "+MaxX+"x"+MaxY+" filled "+filled);
 }
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");LE=T("Terraria.Graphics.Light.LightingEngine");FR=T("Terraria.Utilities.FastRandom");Lighting=T("Terraria.Lighting");
  TileT=T("Terraria.Tile");MapT=T("Terraria.Map.WorldMap");MapHelperT=T("Terraria.Map.MapHelper");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(instance);SS(MainT,"instance",instance);
  SS(MainT,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(MainT,null,"Initialize_TileAndNPCData1");C(MainT,null,"Initialize_TileAndNPCData2");
  var torch=T("Terraria.ID.TorchID");if(GS(torch,"_lights")==null)torch.GetMethod("Initialize",F).Invoke(null,null);
  liquidAlpha=(float[])GS(MainT,"liquidAlpha");
  SS(MainT,"myPlayer",0);SS(MainT,"netMode",0);SS(MainT,"gameMenu",false);
  var players=(Array)GS(MainT,"player");for(int i=0;i<players.Length;i++)players.SetValue(N(T("Terraria.Player")),i);player=players.GetValue(0);S(player,"whoAmI",0);S(player,"active",true);
  var matrixField=Field(MainT,"GameViewMatrix");var matrix=N(matrixField.FieldType,new object[]{null});matrixField.SetValue(null,matrix);
  S(matrix,"_viewport",new Microsoft.Xna.Framework.Graphics.Viewport(0,0,1600,900));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",new Vector2(1f,1f));S(matrix,"_translation",new Vector2(0f,0f));
  if(GS(MainT,"Camera")==null)SS(MainT,"Camera",N(T("Terraria.Graphics.Camera")));
  foreach(var f in Lighting.GetFields(BindingFlags.Static|BindingFlags.NonPublic|BindingFlags.Public))if(f.FieldType.Name=="LightMode")f.SetValue(null,Enum.ToObject(f.FieldType,3));
  LoadTiles(args[0]);
  var hdr=File.ReadLines(args[0]).First(l=>l.StartsWith("S "));
  SS(MainT,"maxTilesX",MaxX);SS(MainT,"maxTilesY",MaxY);SS(MainT,"tile",tiles);
  SS(MainT,"worldSurface",BitConverter.Int64BitsToDouble(long.Parse(hdr.Split(' ')[1])));SS(MainT,"rockLayer",BitConverter.Int64BitsToDouble(long.Parse(hdr.Split(' ')[2])));
  var npcs=(Array)GS(MainT,"npc");for(int i=0;i<npcs.Length;i++)npcs.SetValue(N(T("Terraria.NPC")),i);
  SS(MainT,"dedServ",true);var manager=GS(T("Terraria.Graphics.Capture.CaptureManager"),"Instance");SS(MainT,"dedServ",false);
  captureCamera=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureCamera"));S(captureCamera,"_captureLock",new object());S(manager,"_camera",captureCamera);
  metrics=GS(MainT,"_playerSceneMetrics");if(metrics==null){metrics=N(T("Terraria.SceneMetrics"));SS(MainT,"_playerSceneMetrics",metrics);}SS(MainT,"_cameraSceneMetrics",metrics);SS(MainT,"_usingSeparateCameraSceneMetrics",true);
  sceneState=GS(MainT,"SceneState")??RuntimeHelpers.GetUninitializedObject(Field(MainT,"SceneState").FieldType);SS(MainT,"SceneState",sceneState);
  C(MapHelperT,null,"Initialize");SS(MainT,"Map",N(MapT,MaxX,MaxY));
  Fresh(0,0,0);
  using(w=new StreamWriter(new FileStream(args[2],FileMode.CreateNew))){
   w.WriteLine("W "+MaxX+" "+MaxY);
   foreach(var raw in File.ReadLines(args[1])){
    if(raw.Length==0||raw.StartsWith("#"))continue;w.WriteLine("O "+raw);var t=raw.Split(' ').Where(s=>s.Length>0).ToArray();
    switch(t[0]){
     case "seeds":Fresh(ulong.Parse(t[1]),ulong.Parse(t[2]),ulong.Parse(t[3]));break;
     case "statics":SS(MainT,"mapDelay",int.Parse(t[1]));SS(MainT,"renderCount",int.Parse(t[2]));break;
     case "cam":camX=int.Parse(t[1]);camY=int.Parse(t[2]);camW=int.Parse(t[3]);camH=int.Parse(t[4]);break;
     case "sky":skyR=byte.Parse(t[1]);skyG=byte.Parse(t[2]);skyB=byte.Parse(t[3]);break;
     case "clock":day=t[1]=="1";time=double.Parse(t[2]);break;
     case "blind":blind=t[1]=="1";break;
     case "echo":echo=t[1]=="1";break;
     case "edit":break; // applied by the Lean side before the tile dump
     case "light":ApplyInputs();M(Lighting,"AddLight",typeof(int),typeof(int),typeof(float),typeof(float),typeof(float)).Invoke(null,new object[]{int.Parse(t[1]),int.Parse(t[2]),int.Parse(t[3])/256f,int.Parse(t[4])/256f,int.Parse(t[5])/256f});break;
     case "step":for(int k=int.Parse(t[1]);k>0;k--)Step();break;
     case "query":Query();break;
     default:w.WriteLine("X unknown");break;}
   }
   w.WriteLine("Z");}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" clr="+Environment.Version+" is64="+Environment.Is64BitProcess+" ProcessorCount="+Environment.ProcessorCount+" terraria="+game.FullName);
 }
}
