using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// MONO variant of ../original-lightmap/LightProbe.cs: runs INSIDE the shipped bundled Mono (a physical copy of
// Terraria.bin.osx launching this assembly), reflection only on an unmodified physical copy of Terraria.exe.
// Same corpus format, so the released ReplayLightMap executable replays it unchanged. Writes a binary corpus (little endian):
//   magic "LMAPCAP2", u32 processorCount, then records:
//   'S' str name                                       scenario start (map state slots reset)
//   'R' u8 op, u64 seed, args.., outputs.., u64 seedAfter   FastRandom case
//   'O' u8 op, args.., u8 status (0 ok / 1 exception + str type), outputs.., state   map/engine op
// state = 'M' map-state (one map) or 'E' engine-state (engine scalars + lists + 2 map-states)
// map-state = i32 pad,width,height, f32 air,solid,cracked, 3 f32 water, 3 f32 honey, u64 seed,
//   u32 colorsLen, u32 maskLen, u8 full, then full ? all cells : u32 n + n * (u32 index, cell)
//   cell = 3 f32 bits + u8 mask (mask only while index < maskLen)
static class LightProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static BinaryWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static object GS(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static MethodInfo M(Type t,string n,params Type[] p)=>t.GetMethod(n,F,null,p,null)??throw new MissingMethodException(t.FullName,n);
 static uint U(float v)=>BitConverter.ToUInt32(BitConverter.GetBytes(v),0);static float Fl(uint u)=>BitConverter.ToSingle(BitConverter.GetBytes(u),0);static ulong NextI64()=>((ulong)(uint)gen.Next()<<33)^((ulong)(uint)gen.Next()<<11)^(ulong)(uint)gen.Next();
 static void Str(string s){var b=System.Text.Encoding.UTF8.GetBytes(s);w.Write((ushort)b.Length);w.Write(b);}
 static void V(Vector3 v){w.Write(U(v.X));w.Write(U(v.Y));w.Write(U(v.Z));}
 static void Rect(Rectangle r){w.Write(r.X);w.Write(r.Y);w.Write(r.Width);w.Write(r.Height);}
 static Type LM,FR,LE,MaskT;static Random gen;

 // ---------- FastRandom ----------
 static object FRnew(ulong s){var r=RuntimeHelpers.GetUninitializedObject(FR);M(FR,"set_Seed",typeof(ulong)).Invoke(r,new object[]{s});return r;}
 static ulong Seed(object r)=>(ulong)M(FR,"get_Seed").Invoke(r,null);
 static void Rng(){
  ulong[] seeds={0,1,11,0xFFFFFFFFFFFFUL,0x1000000000000UL,0xFFFFFFFFFFFFFFFFUL,0x8000000000000000UL,0x123456789ABCDEFUL,unchecked((ulong)(long)int.MinValue),unchecked((ulong)(long)-1234567),42,0x5DEECE66DUL,0xBAB2DFB46C26UL}; // last: first NextBits(31) == 2, the only accept/reject boundary of Next(-1)
  var all=seeds.Concat(Enumerable.Range(0,40).Select(_=>NextI64())).ToArray();
  int[] maxes={0,1,2,3,4,5,7,8,98,100,255,256,1000,0x40000000,int.MaxValue,int.MinValue,-1,-2,-3,-7,-1024,-65537};  // 0xC0000001 dropped: ~2^30 expected rejection draws per call (cost only)
  int[] bitsArgs={0,1,8,24,31,32,47,48,49,63,64,-1,-16};
  foreach(var s in all){
   foreach(var b in bitsArgs){var r=FRnew(s);int v=(int)M(FR,"NextBits",typeof(int)).Invoke(r,new object[]{b});w.Write((byte)'R');w.Write((byte)1);w.Write(s);w.Write(b);w.Write(v);w.Write(Seed(r));}
   foreach(var mx in maxes){var r=FRnew(s);int v=(int)M(FR,"Next",typeof(int)).Invoke(r,new object[]{mx});w.Write((byte)'R');w.Write((byte)2);w.Write(s);w.Write(mx);w.Write(v);w.Write(Seed(r));}
   foreach(var (lo,hi) in new[]{(98,100),(0,1),(-5,5),(int.MinValue,int.MaxValue),(10,3),(-100,-1),(0,0)}){var r=FRnew(s);int v=(int)M(FR,"Next",typeof(int),typeof(int)).Invoke(r,new object[]{lo,hi});w.Write((byte)'R');w.Write((byte)3);w.Write(s);w.Write(lo);w.Write(hi);w.Write(v);w.Write(Seed(r));}
   {var r=FRnew(s);float f=(float)M(FR,"NextFloat").Invoke(r,null);w.Write((byte)'R');w.Write((byte)4);w.Write(s);w.Write(U(f));w.Write(Seed(r));}
   {var r=FRnew(s);double d=(double)M(FR,"NextDouble").Invoke(r,null);w.Write((byte)'R');w.Write((byte)5);w.Write(s);w.Write((ulong)BitConverter.DoubleToInt64Bits(d));w.Write(Seed(r));}
   {var r=FRnew(s);M(FR,"NextSeed",Type.EmptyTypes).Invoke(r,null);w.Write((byte)'R');w.Write((byte)6);w.Write(s);w.Write(Seed(r));}
   foreach(var mod in new ulong[]{0,1,41208,ulong.MaxValue,unchecked((ulong)(long)-5),NextI64()}){var r=FRnew(s);var o=M(FR,"WithModifier",typeof(ulong)).Invoke(r,new object[]{mod});w.Write((byte)'R');w.Write((byte)7);w.Write(s);w.Write(mod);w.Write(Seed(o));w.Write(Seed(r));}
   foreach(var (x,y) in new[]{(0,0),(1,2),(-1,-1),(int.MaxValue,int.MinValue),(gen.Next(),-gen.Next())}){var r=FRnew(s);var o=M(FR,"WithModifier",typeof(int),typeof(int)).Invoke(r,new object[]{x,y});w.Write((byte)'R');w.Write((byte)8);w.Write(s);w.Write(x);w.Write(y);w.Write(Seed(o));w.Write(Seed(r));}
  }
  foreach(var i in new[]{0,1,-1,int.MinValue,int.MaxValue,gen.Next()}){var r=Activator.CreateInstance(FR,new object[]{i});w.Write((byte)'R');w.Write((byte)9);w.Write((ulong)0);w.Write(i);w.Write(Seed(r));}
 }

 // ---------- map state ----------
 static Dictionary<string,(Vector3[] c,byte[] m)> last=new();
 static void MapState(string slot,object map){
  w.Write((byte)'M');
  w.Write((int)M(LM,"get_NonVisiblePadding").Invoke(map,null));w.Write((int)M(LM,"get_Width").Invoke(map,null));w.Write((int)M(LM,"get_Height").Invoke(map,null));
  w.Write(U((float)M(LM,"get_LightDecayThroughAir").Invoke(map,null)));w.Write(U((float)M(LM,"get_LightDecayThroughSolid").Invoke(map,null)));w.Write(U((float)M(LM,"get_LightDecayThroughCrackedBrick").Invoke(map,null)));
  V((Vector3)M(LM,"get_LightDecayThroughWater").Invoke(map,null));V((Vector3)M(LM,"get_LightDecayThroughHoney").Invoke(map,null));
  w.Write(Seed(G(map,"_random")));
  var c=(Vector3[])G(map,"_colors");var m=(byte[])((byte[])(Array)G(map,"_mask")).Clone(); // enum[] -> byte[] array cast (same element layout)
  w.Write((uint)c.Length);w.Write((uint)m.Length);
  bool full=!last.TryGetValue(slot,out var p)||p.c.Length!=c.Length||p.m.Length!=m.Length;
  w.Write((byte)(full?1:0));
  void Cell(int i){V(c[i]);if(i<m.Length)w.Write(m[i]);}
  if(full){for(int i=0;i<c.Length;i++)Cell(i);}
  else{var idx=new List<int>();for(int i=0;i<c.Length;i++)if(U(c[i].X)!=U(p.c[i].X)||U(c[i].Y)!=U(p.c[i].Y)||U(c[i].Z)!=U(p.c[i].Z)||(i<m.Length&&m[i]!=p.m[i]))idx.Add(i);w.Write((uint)idx.Count);foreach(var i in idx){w.Write((uint)i);Cell(i);}}
  last[slot]=((Vector3[])c.Clone(),m);
 }
 static object Mode(byte b)=>Enum.ToObject(MaskT,b);
 // op: run native body, record status, outputs (written by body only on success), then state
 static void Op(byte code,Action args,Action body,Action state){
  w.Write((byte)'O');w.Write(code);args();
  var ms=new MemoryStream();var saved=w;w=new BinaryWriter(ms);string err=null;
  try{body();}catch(TargetInvocationException e){err=e.InnerException.GetType().FullName;}catch(Exception e){err=e.GetType().FullName;}
  w.Flush();w=saved;
  if(err==null){w.Write((byte)0);w.Write(ms.ToArray());}else{w.Write((byte)1);Str(err);}
  state();
 }
 static object map;
 static void MOp(byte code,Action args,Action body)=>Op(code,args,body,()=>MapState("map",map));
 static void New(){object m=Activator.CreateInstance(LM);map=m;last.Remove("map");w.Write((byte)'O');w.Write((byte)1);w.Write((byte)0);MapState("map",map);}
 static void SetSize(int a,int b)=>MOp(2,()=>{w.Write(a);w.Write(b);},()=>M(LM,"SetSize",typeof(int),typeof(int)).Invoke(map,new object[]{a,b}));
 static void Pad(int p)=>MOp(3,()=>w.Write(p),()=>M(LM,"set_NonVisiblePadding",typeof(int)).Invoke(map,new object[]{p}));
 static void Set(int x,int y,Vector3 v)=>MOp(4,()=>{w.Write(x);w.Write(y);V(v);},()=>M(LM,"set_Item",typeof(int),typeof(int),typeof(Vector3)).Invoke(map,new object[]{x,y,v}));
 static void Mask(int x,int y,byte b)=>MOp(5,()=>{w.Write(x);w.Write(y);w.Write(b);},()=>M(LM,"SetMaskAt",typeof(int),typeof(int),MaskT).Invoke(map,new object[]{x,y,Mode(b)}));
 static void Get(int x,int y)=>MOp(6,()=>{w.Write(x);w.Write(y);},()=>{V((Vector3)M(LM,"get_Item",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}));
   var a=new object[]{x,y,null};M(LM,"GetLight",typeof(int),typeof(int),typeof(Vector3).MakeByRefType()).Invoke(map,a);V((Vector3)a[2]);});
 static void GetMask(int x,int y)=>MOp(7,()=>{w.Write(x);w.Write(y);},()=>w.Write(Convert.ToByte(M(LM,"GetMask",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}))));
 static void Clear()=>MOp(8,()=>{},()=>M(LM,"Clear").Invoke(map,null));
 static PropertyInfo Force;
 static void Blur(bool forced)=>MOp((byte)(forced?10:9),()=>{},()=>{Force.SetValue(null,forced);try{M(LM,"Blur").Invoke(map,null);}finally{Force.SetValue(null,false);}});
 static void Decay(float air,float solid,float cracked,Vector3 water,Vector3 honey)=>MOp(11,()=>{w.Write(U(air));w.Write(U(solid));w.Write(U(cracked));V(water);V(honey);},()=>{
   M(LM,"set_LightDecayThroughAir",typeof(float)).Invoke(map,new object[]{air});M(LM,"set_LightDecayThroughSolid",typeof(float)).Invoke(map,new object[]{solid});M(LM,"set_LightDecayThroughCrackedBrick",typeof(float)).Invoke(map,new object[]{cracked});
   M(LM,"set_LightDecayThroughWater",typeof(Vector3)).Invoke(map,new object[]{water});M(LM,"set_LightDecayThroughHoney",typeof(Vector3)).Invoke(map,new object[]{honey});});
 // test injection of the FastRandom field (the game only seeds it from a Guid in .ctor)
 static void Random(ulong s)=>MOp(12,()=>w.Write(s),()=>S(map,"_random",FRnew(s)));
 static void Scenario(string n){Console.Error.WriteLine("scenario "+n);w.Write((byte)'S');Str(n);}

 static float R01()=>(float)gen.NextDouble();
 static Vector3 RandColor(float scale=1.2f)=>new Vector3(R01()*scale,R01()*scale,R01()*scale);
 // op 13: one native batch of set_Item / SetMaskAt calls in (x, y) order, colour before mask
 static void Fill(int wdt,int hgt,Func<int,int,Vector3?> color,Func<int,int,byte?> mask){var cs=new List<(int,int,Vector3?,byte?)>();for(int x=0;x<wdt;x++)for(int y=0;y<hgt;y++)cs.Add((x,y,color(x,y),mask(x,y)));
  MOp(13,()=>{w.Write(cs.Count);foreach(var (x,y,c,m) in cs){w.Write(x);w.Write(y);w.Write((byte)((c.HasValue?1:0)|(m.HasValue?2:0)));if(c.HasValue)V(c.Value);if(m.HasValue)w.Write(m.Value);}},
   ()=>{var si=M(LM,"set_Item",typeof(int),typeof(int),typeof(Vector3));var sm=M(LM,"SetMaskAt",typeof(int),typeof(int),MaskT);foreach(var (x,y,c,m) in cs){if(c.HasValue)si.Invoke(map,new object[]{x,y,c.Value});if(m.HasValue)sm.Invoke(map,new object[]{x,y,Mode(m.Value)});}});}
 static readonly float[] Edge={0f,-0f,0.0185f,Fl(0x3C978D4F),Fl(0x3C978D51),0.0185f/0.91f,0.02033f,1f,float.NaN,float.PositiveInfinity,float.NegativeInfinity,-0.5f,float.Epsilon,3.4e38f,0.5f};

 static void Maps(){
  Scenario("default-empty");New();Blur(false);Get(0,0);Get(202,202);GetMask(5,5);Blur(true);
  Scenario("single-point-default");New();Set(100,100,new Vector3(1,1,1));Blur(false);Blur(false);
  // narrow and non-square, several paddings, single point and RGB sources
  foreach(var (wd,ht) in new[]{(1,40),(40,1),(37,11),(5,64),(64,5),(2,2),(1,1),(23,23)})foreach(int pad in new[]{0,1,3,18}){
   if(pad>ht)continue;Scenario($"narrow-{wd}x{ht}-pad{pad}");New();SetSize(wd,ht);Pad(pad);
   Fill(wd,ht,(x,y)=>(x+y)%7==0||gen.Next(9)==0?RandColor():(Vector3?)null,(x,y)=>(byte)gen.Next(5));bool unsafeMt=pad>wd;Blur(unsafeMt);Blur(unsafeMt);
   for(int k=0;k<6;k++)Get(gen.Next(wd),gen.Next(ht));}
  Scenario("pad-equals-height");New();SetSize(9,6);Pad(6);Fill(9,6,(x,y)=>RandColor(),(x,y)=>(byte)gen.Next(5));Blur(false);
  // overlapping RGB lights in air / walls
  for(int t=0;t<6;t++){int wd=30+gen.Next(50),ht=20+gen.Next(40);Scenario($"rgb-overlap-{t}");New();SetSize(wd,ht);Pad(gen.Next(0,Math.Min(19,ht)));
   for(int k=0;k<5;k++){int x=gen.Next(wd),y=gen.Next(ht);var c=k%3==0?new Vector3(1.1f,0,0):k%3==1?new Vector3(0,0.9f,0):new Vector3(0,0,1.3f);Set(x,y,c);}
   Fill(wd,ht,(x,y)=>null,(x,y)=>t<2?(byte)0:(gen.Next(4)==0?(byte)1:(byte)0));Blur(false);Blur(false);Blur(false);}
  // liquids: water / honey / cracked / raw bytes, persistent random over repeated passes
  foreach(var name in new[]{"water","honey","mixed","raw-bytes"}){int wd=48,ht=32;Scenario("liquid-"+name);New();SetSize(wd,ht);Pad(2);
   Fill(wd,ht,(x,y)=>gen.Next(20)==0?RandColor(1.5f):(Vector3?)null,(x,y)=>name=="water"?(byte)2:name=="honey"?(byte)3:name=="mixed"?(byte)gen.Next(5):(byte)new[]{5,6,200,255,2,4}[gen.Next(6)]);
   for(int pass=0;pass<4;pass++){Blur(false);if(pass==1)Set(10,10,new Vector3(2,2,2));}}
  Scenario("water-injected-seeds");New();SetSize(40,20);Pad(0);Fill(40,20,(x,y)=>x==0?new Vector3(1,1,1):(Vector3?)null,(x,y)=>2);
  foreach(var s in new ulong[]{0,0xFFFFFFFFFFFFFFFFUL,0x0000FFFFFFFFFFFFUL,12345}){Random(s);Blur(false);}
  // thresholds and special floats as sources, every mode
  for(int t=0;t<5;t++){Scenario($"thresholds-{t}");New();SetSize(31,17);Pad(t%3);
   Fill(31,17,(x,y)=>gen.Next(3)==0?new Vector3(Edge[gen.Next(Edge.Length)],Edge[gen.Next(Edge.Length)],Edge[gen.Next(Edge.Length)]):(Vector3?)null,(x,y)=>(byte)gen.Next(6));Blur(false);Blur(true);}
  Scenario("threshold-chain");New();SetSize(60,1);Pad(0);Set(0,0,new Vector3(0.0185f/0.91f/0.91f,0.0185f,Fl(0x3C978D51)/0.91f));Blur(false);
  // custom decay values (setters), including > 1 and NaN
  foreach(var (air,sol,cr) in new[]{(0.5f,0.25f,0.75f),(1.0f,1.0f,1.0f),(1.02f,0.9f,0f),(float.NaN,0.56f,0.8f)}){Scenario($"decay-{air}-{sol}-{cr}");New();SetSize(25,25);Pad(1);
   Decay(air,sol,cr,new Vector3(0.95f,1.01f,0.5f),new Vector3(0.3f,0.6f,0.9f));Fill(25,25,(x,y)=>gen.Next(15)==0?RandColor():(Vector3?)null,(x,y)=>(byte)gen.Next(5));Blur(false);Blur(false);}
  // resize / clear / stale contents / index edges
  Scenario("resize-clear");New();SetSize(20,10);Pad(0);Fill(20,10,(x,y)=>RandColor(),(x,y)=>(byte)gen.Next(5));Blur(false);
  SetSize(10,20);Get(3,15);Get(9,19);Blur(false);SetSize(300,200);Get(0,0);Fill(3,3,(x,y)=>RandColor(),(x,y)=>3);Blur(false);
  SetSize(5,5);Get(299,199);Get(100,0);Get(0,59999);Get(0,60000);Get(-1,0);Get(0,-1);GetMask(0,60000);Set(-1,4,Vector3.One);Mask(1,-6,2);Set(0,60000,Vector3.One);Clear();Get(1,1);Blur(false);
  Scenario("wrapping-size");New();SetSize(65536,65537);Get(0,65535);Get(1,0);Get(65535,65535);Set(0,100,Vector3.One);Mask(0,100,4);Get(1,-65437);Blur(true);
  Scenario("negative-size");New();SetSize(-3,-4);Get(1,1);Get(-1,-1);Blur(false);Blur(true);SetSize(-3,4);Blur(false);Blur(true);SetSize(3,-4);Blur(true);
  Scenario("out-of-domain-padding-forced");New();SetSize(12,8);Fill(12,8,(x,y)=>RandColor(),(x,y)=>(byte)gen.Next(5));foreach(var p in new[]{-2,9,8,7,-1,20}){Pad(p);Blur(true);}
  Scenario("zero-dims");New();SetSize(0,10);Blur(false);SetSize(10,0);Blur(false);SetSize(0,0);Blur(false);Blur(true);
  // forced (calling-thread) Blur on fresh sparse maps, in domain: pass order is observable here
  for(int t=0;t<3;t++){int wd=29+t*11,ht=19+t*5;Scenario($"forced-sparse-{t}");New();SetSize(wd,ht);Pad(t);
   Fill(wd,ht,(x,y)=>gen.Next(25)==0?RandColor(1.4f):(Vector3?)null,(x,y)=>(byte)(t==2?gen.Next(5):(gen.Next(3)==0?2:0)));Blur(true);Blur(true);}
  // SetSize with w*h exactly the physical length keeps the old arrays (> not >=)
  Scenario("setsize-equal-length");New();SetSize(20,10);Fill(20,10,(x,y)=>RandColor(),(x,y)=>(byte)gen.Next(5));SetSize(203,203);Get(0,5);Get(1,0);SetSize(1,41209);Get(0,13);GetMask(0,13);Blur(false);
  Scenario("large-forest-frame");New();SetSize(176,124);Pad(18);Fill(176,124,(x,y)=>y>70?(Vector3?)Vector3.Zero:(gen.Next(40)==0?RandColor(1.3f):(Vector3?)null),(x,y)=>y>70?(byte)(gen.Next(10)==0?2:1):(byte)0);Blur(false);Blur(false);Blur(false);
 }

 // ---------- engine ----------
 static object engine;static Type MainT,Lighting;
 static void EngineState(){
  w.Write((byte)'E');w.Write((uint)G(engine,"_perFrameLightSwapUpdateCount"));
  foreach(var n in new[]{"_perFrameLights","_oldPerFrameLights"}){var l=(IList)G(engine,n);w.Write(l.Count);foreach(var it in l){var p=(Point)G(it,"Position");w.Write(p.X);w.Write(p.Y);V((Vector3)G(it,"Color"));}}
  Rect((Rectangle)G(engine,"_activeProcessedArea"));Rect((Rectangle)G(engine,"_workingProcessedArea"));w.Write(Convert.ToInt32(G(engine,"_state")));
  MapState("active",G(engine,"_activeLightMap"));MapState("working",G(engine,"_workingLightMap"));
 }
 static void EOp(byte code,Action args,Action body)=>Op(code,args,body,EngineState);
 static void ENew(){engine=Activator.CreateInstance(LE);last.Remove("active");last.Remove("working");w.Write((byte)'O');w.Write((byte)20);w.Write((byte)0);EngineState();}
 static void AddLight(int x,int y,Vector3 c)=>EOp(21,()=>{w.Write(x);w.Write(y);V(c);},()=>M(LE,"AddLight",typeof(int),typeof(int),typeof(Vector3)).Invoke(engine,new object[]{x,y,c}));
 static void Scan(Rectangle r)=>EOp(22,()=>Rect(r),()=>M(LE,"ProcessScan",typeof(Rectangle)).Invoke(engine,new object[]{r}));
 static object playerObj,metrics,sceneState;
 static void SetDecayInputs(int ws,bool nv,bool bl,bool bo,bool hc,float air,float sol){SS(MainT,"waterStyle",ws);S(playerObj,"nightVision",nv);S(playerObj,"blind",bl);S(playerObj,"blackout",bo);S(playerObj,"headcovered",hc);S(sceneState,"airLightDecay",air);S(sceneState,"solidLightDecay",sol);}
 static void UpdateDecay(int ws,bool nv,bool bl,bool bo,bool hc,float air,float sol)=>EOp(23,()=>{w.Write(ws);w.Write((byte)((nv?1:0)|(bl?2:0)|(bo?4:0)|(hc?8:0)));w.Write(U(air));w.Write(U(sol));},()=>{SetDecayInputs(ws,nv,bl,bo,hc,air,sol);M(LE,"UpdateLightDecay").Invoke(engine,null);});
 static object captureManager,captureCamera;
 static void SetCapture(uint count,bool capturing){SS(MainT,"_gameUpdateCount",count);S(captureCamera,"_activeSettings",capturing?RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureSettings")):null);}
 static void ApplyLights(uint count,bool capturing)=>EOp(24,()=>{w.Write(count);w.Write((byte)(capturing?1:0));},()=>{SetCapture(count,capturing);M(LE,"ApplyPerFrameLights").Invoke(engine,null);});
 static void ProcessBlur(int ws,bool nv,bool bl,bool bo,bool hc,float air,float sol,uint count,bool capturing)=>EOp(25,()=>{w.Write(ws);w.Write((byte)((nv?1:0)|(bl?2:0)|(bo?4:0)|(hc?8:0)));w.Write(U(air));w.Write(U(sol));w.Write(count);w.Write((byte)(capturing?1:0));},()=>{SetDecayInputs(ws,nv,bl,bo,hc,air,sol);SetCapture(count,capturing);M(LE,"ProcessBlur").Invoke(engine,null);});
 static void Present()=>EOp(26,()=>{},()=>M(LE,"Present").Invoke(engine,null));
 static void EGet(int x,int y)=>EOp(27,()=>{w.Write(x);w.Write(y);},()=>V((Vector3)M(LE,"GetColor",typeof(int),typeof(int)).Invoke(engine,new object[]{x,y})));
 // op 32: test injection of _workingProcessedArea (no game method writes it except ProcessScan/Present/Rebuild)
 static void SetWorkArea(Rectangle r)=>EOp(32,()=>Rect(r),()=>S(engine,"_workingProcessedArea",r));
 static void Incr()=>EOp(28,()=>{},()=>M(LE,"IncrementState").Invoke(engine,null));
 static void EClear()=>EOp(29,()=>{},()=>M(LE,"Clear").Invoke(engine,null));
 static void Rebuild()=>EOp(30,()=>{},()=>M(LE,"Rebuild").Invoke(engine,null));
 // Lighting.GetColor overloads through Lighting._activeEngine = engine
 static void LColor(int x,int y,bool menu,float gb,uint tint)=>EOp(31,()=>{w.Write(x);w.Write(y);w.Write((byte)(menu?1:0));w.Write(U(gb));w.Write(tint);},()=>{
   SS(MainT,"gameMenu",menu);SS(Lighting,"_activeEngine",engine);Field(Lighting,"<GlobalBrightness>k__BackingField").SetValue(null,gb);
   w.Write(((Color)M(Lighting,"GetColor",typeof(int),typeof(int)).Invoke(null,new object[]{x,y})).PackedValue);
   w.Write(((Color)M(Lighting,"GetColor",typeof(int),typeof(int),typeof(Color)).Invoke(null,new object[]{x,y,new Color{PackedValue=tint}})).PackedValue);
   w.Write(((Color)M(Lighting,"GetColor",typeof(Point),typeof(Color)).Invoke(null,new object[]{new Point(x,y),new Color{PackedValue=tint}})).PackedValue);
   w.Write(((Color)M(Lighting,"GetColor",typeof(Point)).Invoke(null,new object[]{new Point(x,y)})).PackedValue);
   SS(MainT,"gameMenu",false);});

 static void Engines(){
  SS(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));MainT=T("Terraria.Main");Lighting=T("Terraria.Lighting");
  SS(MainT,"maxTilesX",0);SS(MainT,"maxTilesY",0); // every scanned tile is outside the world: ExportTo's null branch
  SS(MainT,"dedServ",false);
  playerObj=RuntimeHelpers.GetUninitializedObject(T("Terraria.Player"));metrics=RuntimeHelpers.GetUninitializedObject(T("Terraria.SceneMetrics"));S(metrics,"<PerspectivePlayer>k__BackingField",playerObj);
  SS(MainT,"_usingSeparateCameraSceneMetrics",false);SS(MainT,"_playerSceneMetrics",metrics);
  sceneState=GS(MainT,"SceneState")??RuntimeHelpers.GetUninitializedObject(Field(MainT,"SceneState").FieldType);SS(MainT,"SceneState",sceneState);
  SS(MainT,"dedServ",true);captureManager=GS(T("Terraria.Graphics.Capture.CaptureManager"),"Instance");SS(MainT,"dedServ",false); // real .cctor; dedServ skips the GPU camera
  captureCamera=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureCamera"));
  S(captureCamera,"_captureLock",new object());S(captureManager,"_camera",captureCamera);
  int[] styles={0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,-1,99};
  Scenario("engine-decay");ENew();foreach(var ws in styles)foreach(var flags in new[]{0,1,2,4,8,15,6})UpdateDecay(ws,(flags&1)!=0,(flags&2)!=0,(flags&4)!=0,(flags&8)!=0,flags==15?0.95f:1f,flags==6?1.1f:1f);
  UpdateDecay(11,false,false,false,false,1f,1f);UpdateDecay(3,false,false,false,false,0.5f,float.NaN);UpdateDecay(14,true,true,true,true,1f,1f);
  for(int f=0;f<3;f++){Scenario($"engine-frames-{f}");ENew();var area=new Rectangle(100+f*7,40-f*3,40+f*13,30+f*5);
   uint count=(uint)(10+f);
   for(int frame=0;frame<6;frame++){
    for(int k=0;k<4;k++)AddLight(area.X-30+gen.Next(area.Width+60),area.Y-30+gen.Next(area.Height+60),RandColor(1.1f));
    AddLight(area.X+5,area.Y+5,new Vector3(0.9f,0.1f,0.5f));
    // exactly on and just inside the processed area's exclusive right/bottom edges (Inflate 28)
    AddLight(area.X+area.Width+28,area.Y+5,new Vector3(0.7f,0.6f,0.5f));AddLight(area.X+5,area.Y+area.Height+28,new Vector3(0.4f,0.8f,0.3f));AddLight(area.X+area.Width+27,area.Y+area.Height+27,new Vector3(0.3f,0.2f,0.9f));
    if(frame==3)ApplyLights(count,true);
    Scan(area);Incr();
    ProcessBlur(styles[gen.Next(styles.Length)],gen.Next(4)==0,gen.Next(6)==0,false,gen.Next(5)==0,1f,1f,count,frame==4);
    Present();Incr();
    EGet(area.X+area.Width+28,area.Y+5);EGet(area.X+area.Width+27,area.Y+5);EGet(area.X+5,area.Y+area.Height+28);EGet(area.X-28,area.Y-28);EGet(area.X-29,area.Y);
    for(int k=0;k<8;k++)EGet(area.X-32+gen.Next(area.Width+64),area.Y-32+gen.Next(area.Height+64));
    LColor(area.X+5,area.Y+5,false,1f,0xFFFFFFFF);LColor(area.X+gen.Next(area.Width),area.Y+gen.Next(area.Height),false,0.8f,(uint)gen.Next());LColor(area.X-200,area.Y,false,1.2f,0xFF8040C0);LColor(area.X+5,area.Y+5,true,1f,0x11223344);
    if(frame%2==1)count++;
    if(frame==2)area.Offset(3,-2);if(frame==4)area=new Rectangle(area.X,area.Y,area.Width-9,area.Height+4);
   }
   if(f==1){EClear();EGet(area.X+5,area.Y+5);}if(f==2){Rebuild();EGet(area.X+5,area.Y+5);Scan(area);}
  }
  // per-frame lights with -0, NaN and equal channels: MathHelper.Max(map, light) argument order
  Scenario("engine-signed-zero-nan");ENew();Scan(new Rectangle(0,0,10,10));AddLight(1,1,new Vector3(-0f,float.NaN,0f));AddLight(2,2,new Vector3(0f,-0f,float.NaN));AddLight(3,3,new Vector3(0.25f,0.25f,0.25f));AddLight(3,3,new Vector3(0.25f,-0f,0.5f));ApplyLights(1,false);
  AddLight(1,1,new Vector3(-0f,-0f,-0f));ApplyLights(2,false);EGet(1,1);
  Scenario("engine-same-count");ENew();var ar=new Rectangle(0,0,20,20);AddLight(5,5,Vector3.One);ApplyLights(0,false);AddLight(6,6,Vector3.One);ApplyLights(0,false);Scan(ar);AddLight(-20,-20,Vector3.One);AddLight(10,10,new Vector3(0.2f,2,0));ApplyLights(7,false);ApplyLights(7,false);AddLight(9,9,Vector3.One);ApplyLights(8,true);ApplyLights(8,false);ApplyLights(9,false);
  // light outside the working map but inside the area (map smaller than area): exception path
  Scenario("engine-area-map-mismatch");ENew();Scan(new Rectangle(0,0,4,4));SetWorkArea(new Rectangle(0,0,500,500));AddLight(300,300,Vector3.One);ApplyLights(1,false);
 }

 // ---------- targeted water counterexamples through the real LightMap.Blur ----------
 static List<string> scalars=new List<string>();
 static float ScalarChain(float acc,float w,float r){return acc*(w*r);} // same IL shape as BlurLine IL_0265..027d (supplementary only)
 static void Water(string root){
  int k=0;
  foreach(var line in File.ReadAllLines(Path.Combine(root,"targets.txt"))){
   if(line.Trim().Length==0)continue;var p=line.Split(' ');ulong seed=ulong.Parse(p[0]);var src=new Vector3(Fl(uint.Parse(p[1])),Fl(uint.Parse(p[2])),Fl(uint.Parse(p[3])));
   foreach(bool forced in new[]{false,true}){
    Scenario($"water-target-{k}-{(forced?"forced":"mt")}");New();SetSize(1,6);Pad(0);Random(seed);
    Fill(1,6,(x,y)=>y==0?src:(Vector3?)null,(x,y)=>2);Blur(forced);Get(0,1);Blur(forced);}
   // supplementary scalar: the probe's own Single chain under the same JIT
   var wv=(Vector3)M(LM,"get_LightDecayThroughWater").Invoke(map,null);
   foreach(var r in new[]{Fl(0x3F7AE148),Fl(0x3F7D70A4)})scalars.Add($"{U(src.X)} {U(wv.X)} {U(r)} {U(ScalarChain(src.X,wv.X,r))}");
   k++;}
  // small mixed-water maps, explicit random states, consecutive blurs (multi-threaded and calling-thread)
  ulong[] seeds={0,1,0xFFFFFFFFFFFFFFFFUL,0x0000FFFFFFFFFFFFUL,0xBAB2DFB46C26UL,123456789};
  for(int t=0;t<seeds.Length;t++){int wd=7+t*3,ht=5+t*2;bool forced=t%2==1;Scenario($"water-mixed-{t}");New();SetSize(wd,ht);Pad(t%3);Random(seeds[t]);
   Fill(wd,ht,(x,y)=>gen.Next(4)==0?RandColor(2.5f):(Vector3?)null,(x,y)=>(byte)(gen.Next(3)==0?gen.Next(5):2));
   for(int b=0;b<5;b++){Blur(forced);if(b==2)Random(seeds[(t+1)%seeds.Length]);}}
  Scenario("water-default-seed-consecutive");New();SetSize(16,12);Pad(1);Fill(16,12,(x,y)=>(x*7+y)%9==0?RandColor(3f):(Vector3?)null,(x,y)=>2);for(int b=0;b<6;b++)Blur(false);
 }

 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  LM=T("Terraria.Graphics.Light.LightMap");FR=T("Terraria.Utilities.FastRandom");LE=T("Terraria.Graphics.Light.LightingEngine");MaskT=T("Terraria.Graphics.Light.LightMaskMode");
  Force=Type.GetType("ReLogic.Threading.FastParallel, ReLogic",true).GetProperty("ForceTasksOnCallingThread",F);
  gen=new Random(int.Parse(args[1]));
  using(var fs=new FileStream(args[0],FileMode.CreateNew)){w=new BinaryWriter(fs);w.Write(System.Text.Encoding.ASCII.GetBytes("LMAPCAP2"));w.Write((uint)Environment.ProcessorCount);
   var parts=args.Length>2?args[2]:"water,rng,maps";
   if(parts.Contains("water"))Water(root);if(parts.Contains("rng"))Rng();if(parts.Contains("maps"))Maps();
   w.Write((byte)'Z');w.Flush();}
  File.WriteAllLines(args[0]+".scalars.txt",scalars);
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  var ri=Type.GetType("System.Runtime.InteropServices.RuntimeInformation");var pa=ri?.GetProperty("ProcessArchitecture")?.GetValue(null,null);var osd=ri?.GetProperty("OSDescription")?.GetValue(null,null);
  Console.WriteLine("arch="+(pa??"unknown")+" os='"+(osd??"")+"' intptr="+IntPtr.Size+" monoEnv='"+Environment.GetEnvironmentVariable("MONO_ENV_OPTIONS")+"'");
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" clr="+Environment.Version+" is64="+Environment.Is64BitProcess+" ProcessorCount="+Environment.ProcessorCount
   +" ReLogic="+Force.DeclaringType.Assembly.FullName+" reLogicLocation='"+Force.DeclaringType.Assembly.Location+"' terraria="+game.FullName);
 }
}
