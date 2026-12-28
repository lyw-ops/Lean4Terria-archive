using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// LightingEngine frame-state capture INSIDE the shipped Mono (physical copy of Terraria.bin.osx launching this
// assembly). Reflection only on an unmodified physical copy of Terraria.exe: real LightingEngine.ProcessArea /
// AddLight / Clear / Rebuild / GetColor, real Lighting.AddLight, real TileLightScanner, real WorldMap,
// real Main.UpdateSceneMetrics / SceneMetrics.Scan. Test injections (reflection field writes) are listed as ops.
// Text corpus, one record per line (all floats as u32 bit patterns, decimal):
//   W maxX maxY
//   S name scannerSeed activeSeed workingSeed          scenario start (fresh engine, seeds injected)
//   O kind args... | inputs...                          operation and the native inputs it will read
//   X ok | X ex TypeName                                outcome
//   R ...                                               GetColor result (op get)
//   E ...                                               engine + scanner + Main statics state
//   M ...  (twice: active, working)                     map scalars + digest of the physical arrays
//   L n (x y light)*                                    nonzero WorldMap tile lights after the op
//   C seed draw x y mask r g b                          native GetTileMask/GetTileLight of the real scanner
//                                                       for every non-null cell of a scan (after the op)
static class EngineProbe {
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
 static Type MainT,LE,LM,FR,Lighting,TileT,MapT,MapTileT,MapHelperT;
 static object engine,player,metrics,sceneState,captureCamera;
 const int MaxX=300,MaxY=300;
 static Array tiles;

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
 static void State(){
  var upd=GS(MainT,"updateMap");string u=upd==null?"0 0 0 0 0":"1 "+Rc((Rectangle)upd);
  var sc=Scanner;
  w.WriteLine("E "+Convert.ToInt32(G(engine,"_state"))+" "+(uint)G(engine,"_perFrameLightSwapUpdateCount")+" "+Rc((Rectangle)G(engine,"_activeProcessedArea"))+" "+Rc((Rectangle)G(engine,"_workingProcessedArea"))
   +" | "+Lights("_perFrameLights")+" | "+Lights("_oldPerFrameLights")+" | "+Seed(G(sc,"_random"))+" "+B((bool)G(sc,"_drawInvisibleWalls"))
   +" | "+GS(MainT,"mapDelay")+" "+GS(MainT,"renderCount")+" "+u+" "+B((bool)GS(MainT,"_usingSeparateCameraSceneMetrics")));
  w.WriteLine(MapLine(G(engine,"_activeLightMap")));w.WriteLine(MapLine(G(engine,"_workingLightMap")));
  var map=GS(MainT,"Map");var mt=(Array)G(map,"_tiles");var fl=Field(MapTileT,"Light");var sb=new System.Text.StringBuilder();int n=0;
  for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++){var b=(byte)fl.GetValue(mt.GetValue(x,y));if(b!=0){n++;sb.Append(" "+x+" "+y+" "+b);}}
  w.WriteLine("L "+n+sb);
 }
 // ---------- inputs ----------
 static bool mapEnabled=true,capturing=false,echo=false,canSee=false;static Rectangle sceneArea=new Rectangle(0,0,MaxX,MaxY);
 static int waterStyle=0;static bool nv,bl,bo,hc;static float air=1f,sol=1f;static uint count=100;static List<Point> punched=new List<Point>();
 static void ApplyInputs(){
  SS(MainT,"mapEnabled",mapEnabled);SS(MapHelperT,"sceneArea",sceneArea);SS(MainT,"waterStyle",waterStyle);
  S(player,"nightVision",nv);S(player,"blind",bl);S(player,"blackout",bo);S(player,"headcovered",hc);S(player,"CanSeeInvisibleBlocks",canSee);
  S(sceneState,"airLightDecay",air);S(sceneState,"solidLightDecay",sol);SS(MainT,"_gameUpdateCount",count);
  S(captureCamera,"_activeSettings",capturing?RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureSettings")):null);
  Field(metrics.GetType(),"<EchoMonolith>k__BackingField").SetValue(metrics,echo);
  SS(MainT,"Map",N(MapT,MaxX,MaxY));SS(MainT,"_usingSeparateCameraSceneMetrics",true);
 }
 static string Inputs(){
  var pp=G(metrics,"<PerspectivePlayer>k__BackingField");
  bool e=(bool)M(metrics.GetType(),"get_EchoMonolith").Invoke(metrics,null);
  string see=pp==null?"null":B((bool)G(pp,"CanSeeInvisibleBlocks"));
  var s=" | "+B((bool)GS(MainT,"mapEnabled"))+" "+Rc((Rectangle)GS(MapHelperT,"sceneArea"))+" "+GS(MainT,"waterStyle")+" "+B(nv)+" "+B(bl)+" "+B(bo)+" "+B(hc)+" "+U(air)+" "+U(sol)+" "+(uint)GS(MainT,"_gameUpdateCount")+" "+B(capturing)+" "+B(e)+" "+see+" | "+punched.Count;
  foreach(var p in punched)s+=" "+p.X+" "+p.Y;return s;
 }
 static void Op(string head,Action body){
  ApplyInputs();var restore=new List<Tuple<Point,object>>();
  foreach(var p in punched){restore.Add(Tuple.Create(p,tiles.GetValue(p.X,p.Y)));tiles.SetValue(null,p.X,p.Y);}
  w.WriteLine("O "+head+Inputs());
  string err=null;try{body();}catch(TargetInvocationException e){err=e.InnerException.GetType().FullName;}catch(Exception e){err=e.GetType().FullName;}
  foreach(var r in restore)tiles.SetValue(r.Item2,r.Item1.X,r.Item1.Y);
  w.WriteLine(err==null?"X ok":"X ex "+err);State();
 }
 static void Area(int x,int y,int wd,int ht){var r=new Rectangle(x,y,wd,ht);int before=Convert.ToInt32(G(engine,"_state"));
  Op("area "+Rc(r),()=>{
   M(LE,"ProcessArea",typeof(Rectangle)).Invoke(engine,new object[]{r});
   if(before==2){ // native GetTileMask/GetTileLight of the real scanner for every cell of the scanned area that is in the world and non-null
    var sc=Scanner;var area=(Rectangle)G(engine,"_workingProcessedArea");ulong s0=Seed(G(sc,"_random"));bool draw=(bool)G(sc,"_drawInvisibleWalls");
    var gl=M(sc.GetType(),"GetTileLight",typeof(int),typeof(int),typeof(Vector3).MakeByRefType());var gm=M(sc.GetType(),"GetTileMask",TileT);
    foreach(var p in punched)tiles.SetValue(null,p.X,p.Y);
    for(int i=area.Left;i<area.Right;i++)for(int j=area.Top;j<area.Bottom;j++){
     if(i<1||i>=MaxX-1||j<1||j>=MaxY-1)continue;var t=tiles.GetValue(i,j);if(t==null)continue;
     var a=new object[]{i,j,null};gl.Invoke(sc,a);var mk=Convert.ToByte(gm.Invoke(sc,new object[]{t}));
     w.WriteLine("C "+s0+" "+B(draw)+" "+i+" "+j+" "+mk+" "+V((Vector3)a[2]));}
    if(Seed(G(sc,"_random"))!=s0)throw new Exception("GetTileLight mutated the scanner random");
   }});}
 static void AddLight(int x,int y,float r,float g,float b)=>Op("addlight "+x+" "+y+" "+V(new Vector3(r,g,b)),()=>M(LE,"AddLight",typeof(int),typeof(int),typeof(Vector3)).Invoke(engine,new object[]{x,y,new Vector3(r,g,b)}));
 static void LAdd(int x,int y,float r,float g,float b,bool paused,int net)=>Op("ladd "+x+" "+y+" "+U(r)+" "+U(g)+" "+U(b)+" "+B(paused)+" "+net,()=>{
   SS(Lighting,"_activeEngine",engine);SS(MainT,"gamePaused",paused);SS(MainT,"netMode",net);
   try{M(Lighting,"AddLight",typeof(int),typeof(int),typeof(float),typeof(float),typeof(float)).Invoke(null,new object[]{x,y,r,g,b});}finally{SS(MainT,"gamePaused",false);SS(MainT,"netMode",0);}});
 static void Get(int x,int y)=>Op("get "+x+" "+y,()=>{var v=(Vector3)M(LE,"GetColor",typeof(int),typeof(int)).Invoke(engine,new object[]{x,y});w.WriteLine("R "+V(v));});
 static void Clear()=>Op("clear",()=>M(LE,"Clear").Invoke(engine,null));
 // Rebuild draws two Guid seeds natively; the new maps' _random are then injected (listed)
 static void Rebuild(ulong a,ulong b)=>Op("rebuild "+a+" "+b,()=>{M(LE,"Rebuild").Invoke(engine,null);S(G(engine,"_activeLightMap"),"_random",FRnew(a));S(G(engine,"_workingLightMap"),"_random",FRnew(b));});
 static void SetState(int v)=>Op("setstate "+v,()=>S(engine,"_state",Enum.ToObject(Field(LE,"_state").FieldType,v)));
 static void SetDelay(int v)=>Op("setdelay "+v,()=>SS(MainT,"mapDelay",v));
 static void SetRender(int v)=>Op("setrender "+v,()=>SS(MainT,"renderCount",v));
 static void SetPerspectiveNull(bool isNull)=>Op("perspective "+B(isNull),()=>Field(metrics.GetType(),"<PerspectivePlayer>k__BackingField").SetValue(metrics,isNull?null:player));
 static void Scenario(string name,ulong a,ulong b,ulong c){
  engine=Activator.CreateInstance(LE);SS(Lighting,"_activeEngine",engine);
  S(Scanner,"_random",FRnew(a));S(G(engine,"_activeLightMap"),"_random",FRnew(b));S(G(engine,"_workingLightMap"),"_random",FRnew(c));
  Console.Error.WriteLine("scenario "+name);w.WriteLine("S "+name+" "+a+" "+b+" "+c);
  mapEnabled=true;capturing=false;echo=false;canSee=false;sceneArea=new Rectangle(0,0,MaxX,MaxY);waterStyle=0;nv=bl=bo=hc=false;air=sol=1f;punched.Clear();
  Field(metrics.GetType(),"<PerspectivePlayer>k__BackingField").SetValue(metrics,player);
  SetDelay(0);SetRender(99);
 }
 static void Step(int n,int x,int y,int wd,int ht){for(int i=0;i<n;i++){count++;Area(x,y,wd,ht);}}

 static void Scenarios(){
  // 1: steady cycle, entry mapDelay 1 (old value > 0 decrements without export), per-frame lights around phases
  Scenario("steady",11,22,33);SetDelay(1);
  for(int k=0;k<16;k++){count++;
   if(k==2)AddLight(110,150,1f,0.5f,0.25f);if(k==3)AddLight(105,145,0.2f,0.9f,0.3f);if(k==4)AddLight(140,170,1.5f,1.5f,1.5f);
   if(k==6)AddLight(-5,-5,1,1,1);if(k==7){AddLight(115,151,0.7f,0.7f,0.1f);AddLight(115,151,0.1f,0.8f,0.8f);}
   Area(100,140,30,20);if(k%4==0)Get(115,150);}
  Get(71,111);Get(72,112);Get(158,180);Get(157,179);Get(158,179);Get(-1,-1);
  // 2: moving / overlapping areas, water styles, decay flags, minimap scene clipping, repeated update counts
  Scenario("moving",0xFFFFFFFFFFFFUL,1,0x123456789ABCUL);
  for(int k=0;k<20;k++){
   if(k%4==3){waterStyle=new[]{2,11,13,-1,5}[k/4];nv=k==3;bl=k==7;bo=k==11;hc=k==15;air=k==11?0.95f:1f;sol=k==15?1.1f:1f;}
   if(k%4==0)sceneArea=new[]{new Rectangle(0,0,MaxX,MaxY),new Rectangle(0,0,140,MaxY),new Rectangle(120,150,10,10),new Rectangle(500,500,10,10),new Rectangle(0,0,MaxX,MaxY)}[k/4];
   mapEnabled=k!=8;if(k!=9&&k!=10)count++;capturing=k==11;
   if(k%3==0)AddLight(100+3*k,150-k,0.3f*(k%4),0.5f,1.2f);
   Area(90+3*k,140-2*k,24+k,18);if(k%4==3){Get(90+3*k,140-2*k);Get(90+3*k-28,140-2*k-28);}}
  // 3: realloc / stale cells / clear / rebuild mid-cycle
  Scenario("resize",5,6,7);SetDelay(-3);
  Step(4,20,20,200,220);Step(4,100,140,10,8);count++;Area(100,140,10,8);Area(100,140,10,8);Clear();Step(2,100,140,10,8);
  AddLight(105,142,1,1,1);Rebuild(77,88);Step(8,60,60,40,30);Get(80,75);SetDelay(2);Step(8,60,60,40,30);
  // 4: world edges, out-of-world, null tiles (IsTileNullOrTouchingNull), echo/canSee/drawInvisibleWalls
  Scenario("edges",42,43,44);
  Step(4,-30,-30,40,40);echo=true;Step(4,270,265,40,40);echo=false;canSee=true;
  punched.AddRange(new[]{new Point(150,150),new Point(151,150),new Point(160,155),new Point(170,149)});
  Step(4,140,140,40,20);canSee=false;Step(4,140,140,40,20);punched.Clear();SetDelay(int.MinValue);Step(4,140,140,40,20);
  // 5: raw states outside 0..3: no phase work, IndexOutOfRange on TimeLogger.LightingByPass, state kept
  Scenario("invalid-states",9,8,7);Step(3,100,140,30,20);
  foreach(var v in new[]{4,-1,int.MaxValue,int.MinValue,5,7}){SetState(v);count++;Area(100,140,30,20);}
  SetState(3);Step(5,100,140,30,20);
  // 6: Lighting.AddLight gate, capturing, same-count blur
  Scenario("addlight-gate",3,4,5);Step(3,100,140,30,20);
  LAdd(110,150,1,0,0,false,0);LAdd(111,150,0,1,0,true,0);LAdd(112,150,0,0,1,false,2);LAdd(113,150,1,1,0,false,1);
  Area(100,140,30,20);count++;Step(3,100,140,30,20);
  AddLight(114,150,0.5f,0.5f,0.5f);Step(3,100,140,30,20);capturing=true;Area(100,140,30,20);capturing=false;
  AddLight(116,152,0.9f,0.1f,0.4f);Step(4,100,140,30,20);Area(100,140,30,20);Area(100,140,30,20);Area(100,140,30,20);Area(100,140,30,20);
  // 7: null PerspectivePlayer at the ShouldShowInvisibleBlocksAndWalls read (scan phase) -> NullReferenceException
  Scenario("null-perspective-scan",1,2,3);Step(2,100,140,30,20);SetPerspectiveNull(true);count++;Area(100,140,30,20);
  // 8: negative scan width -> FastParallel.For(-14) -> CountdownEvent throws after Update / SetSize
  Scenario("negative-scan",1,2,3);Step(2,100,140,30,20);count++;Area(100,140,-70,20);
  // 9: negative minimap width -> FastParallel.For throws in ExportToMiniMap
  Scenario("negative-minimap",1,2,3);Step(2,100,140,30,20);Step(2,100,140,-10,20);count++;Area(100,140,30,20);
 }

 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");LE=T("Terraria.Graphics.Light.LightingEngine");LM=T("Terraria.Graphics.Light.LightMap");FR=T("Terraria.Utilities.FastRandom");Lighting=T("Terraria.Lighting");
  TileT=T("Terraria.Tile");MapT=T("Terraria.Map.WorldMap");MapTileT=T("Terraria.Map.MapTile");MapHelperT=T("Terraria.Map.MapHelper");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(instance);SS(MainT,"instance",instance);
  SS(MainT,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(MainT,null,"Initialize_TileAndNPCData1");
  SS(MainT,"myPlayer",0);SS(MainT,"netMode",0);SS(MainT,"gameMenu",false);
  var players=(Array)GS(MainT,"player");for(int i=0;i<players.Length;i++)players.SetValue(N(T("Terraria.Player")),i);player=players.GetValue(0);S(player,"whoAmI",0);S(player,"active",true);
  var matrixField=Field(MainT,"GameViewMatrix");var matrix=N(matrixField.FieldType,new object[]{null});matrixField.SetValue(null,matrix);
  S(matrix,"_viewport",new Microsoft.Xna.Framework.Graphics.Viewport(0,0,320,240));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",new Vector2(1f,1f));S(matrix,"_translation",new Vector2(0f,0f));
  S(player,"position",new Vector2(2400f,2400f));SS(MainT,"screenPosition",new Vector2(2240f,2280f));SS(MainT,"screenWidth",320);SS(MainT,"screenHeight",240);
  SS(MainT,"maxTilesX",MaxX);SS(MainT,"maxTilesY",MaxY);SS(MainT,"worldSurface",1d); // every row is below the surface: MapHelper.GetBackgroundType keeps the light byte (sky rows store 255, see REPORT)
  SS(MainT,"rockLayer",200d);
  tiles=Array.CreateInstance(TileT,MaxX,MaxY);for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++)tiles.SetValue(N(TileT),x,y);SS(MainT,"tile",tiles);
  object Tl(int x,int y)=>tiles.GetValue(x,y);
  for(int x=100;x<140;x++)for(int y=160;y<176;y++){S(Tl(x,y),"type",Convert.ChangeType(1,Field(TileT,"type").FieldType));C(TileT,Tl(x,y),"active",true);}
  for(int x=60;x<80;x++)for(int y=120;y<136;y++){S(Tl(x,y),"liquid",(byte)255);C(TileT,Tl(x,y),"liquidType",0);}
  for(int x=85;x<91;x++)for(int y=120;y<136;y++){S(Tl(x,y),"liquid",(byte)200);C(TileT,Tl(x,y),"liquidType",2);}
  for(int x=95;x<99;x++)for(int y=150;y<170;y++)S(Tl(x,y),"wall",Convert.ChangeType(1,Field(TileT,"wall").FieldType));
  foreach(var p in new[]{new Point(112,150),new Point(130,155),new Point(150,152),new Point(75,118),new Point(200,200)}){S(Tl(p.X,p.Y),"type",Convert.ChangeType(4,Field(TileT,"type").FieldType));C(TileT,Tl(p.X,p.Y),"active",true);}
  var npcs=(Array)GS(MainT,"npc");for(int i=0;i<npcs.Length;i++)npcs.SetValue(N(T("Terraria.NPC")),i);
  SS(MainT,"dedServ",true);var manager=GS(T("Terraria.Graphics.Capture.CaptureManager"),"Instance");SS(MainT,"dedServ",false);
  captureCamera=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureCamera"));S(captureCamera,"_captureLock",new object());S(manager,"_camera",captureCamera);
  metrics=GS(MainT,"_playerSceneMetrics");if(metrics==null){metrics=N(T("Terraria.SceneMetrics"));SS(MainT,"_playerSceneMetrics",metrics);}SS(MainT,"_cameraSceneMetrics",metrics);
  sceneState=GS(MainT,"SceneState")??RuntimeHelpers.GetUninitializedObject(Field(MainT,"SceneState").FieldType);SS(MainT,"SceneState",sceneState);
  C(MapHelperT,null,"Initialize");
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("W "+MaxX+" "+MaxY);Scenarios();w.WriteLine("Z");}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" clr="+Environment.Version+" is64="+Environment.Is64BitProcess+" ProcessorCount="+Environment.ProcessorCount+" intptr="+IntPtr.Size+" terraria="+game.FullName);
 }
}
