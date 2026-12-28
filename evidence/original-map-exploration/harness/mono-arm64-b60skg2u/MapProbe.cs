using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// WorldMap / MapHelper capture INSIDE the shipped Mono (physical copy of Terraria.bin.osx), reflection only on an
// unmodified physical copy of Terraria.exe: real MapHelper.Initialize tables, real WorldMap.UpdateLighting / Update /
// IsRevealed / QueueUpdate / UpdateType / ConsumeUpdate / SetTile, real MapHelper.CreateMapTile / GetMapTileXnaColor /
// GetTileBaseOption / paintColor. Test fixtures (Main.tile contents, statics, sections) are reflection writes and are
// listed in the corpus (P / E / K lines). Text corpus, one record per line:
//   TL / WL / CL / SN / PC / POS / WC     lookup tables, paintColor(0..40), positions, WallID.Count
//   SW type option|ex                    GetTileBaseOption sweep (test tile, x=10 y=10)
//   E worldSurface rockLayer maxTilesY remix generating showUnbreakable sceneArea(4) snowinessBits   statics (doubles as u64 bits)
//   K width height bits...               WorldSections (bit 0 of each BitsByte)
//   P x y null | P x y type wall liquid sTileHeader bTileHeader bTileHeader3 frameX frameY
//   B x y type option                    native GetTileBaseOption for a special-type fixture cell
//   O kind x y [arg [arg]]               op;  then  R ok result | R ex Type ;  then  Q type light extra  (map tile after)
//   D digest                             FNV-1a over every map tile (type, light, extra) after a phase
static class MapProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static object GS(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static MethodInfo M(Type t,string n,params Type[] p)=>t.GetMethod(n,F,null,p,null)??throw new MissingMethodException(t.FullName,n);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static uint U(float v)=>BitConverter.ToUInt32(BitConverter.GetBytes(v),0);
 static ulong UD(double v)=>BitConverter.ToUInt64(BitConverter.GetBytes(v),0);
 static Type MainT,TileT,MapT,MapTileT,MH,WG,SecT,BitsT;static object map,sections;static Array tiles;
 const int MaxX=120,MaxY=260;
 static string Join(IEnumerable e){var sb=new System.Text.StringBuilder();int n=0;foreach(var o in e){sb.Append(' ').Append(o);n++;}return n+sb.ToString();}
 static uint Packed(object c)=>(uint)c.GetType().GetProperty("PackedValue").GetValue(c,null);
 // ---------- fixture ----------
 static object Tl(int x,int y){var t=tiles.GetValue(x,y);if(t==null){t=N(TileT);tiles.SetValue(t,x,y);}return t;}
 static void P(int x,int y){var t=tiles.GetValue(x,y);
  w.WriteLine(t==null?"P "+x+" "+y+" null":"P "+x+" "+y+" "+G(t,"type")+" "+G(t,"wall")+" "+G(t,"liquid")+" "+G(t,"sTileHeader")+" "+G(t,"bTileHeader")+" "+G(t,"bTileHeader3")+" "+G(t,"frameX")+" "+G(t,"frameY"));}
 static void SetTile(int x,int y,int type,bool active,int wall=0,int liquid=0,int liqType=0,int paint=0,int wallPaint=0,int flags3=0,bool fullbrightWall=false,int fx=0,int fy=0){
  var t=Tl(x,y);S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);S(t,"liquid",(byte)liquid);
  S(t,"sTileHeader",(ushort)((active?32:0)|(paint&31)|(fullbrightWall?32768:0)));S(t,"bTileHeader",(byte)((wallPaint&31)|((liqType&3)<<5)));
  S(t,"bTileHeader3",(byte)flags3);S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);P(x,y);}
 static void Null(int x,int y){tiles.SetValue(null,x,y);P(x,y);}
 static void Env(double ws,double rock,bool remix,bool gen,bool unbreak,Rectangle scene,float snow){
  SS(MainT,"worldSurface",ws);SS(MainT,"rockLayer",rock);SS(MainT,"remixWorld",remix);SS(WG,"generatingWorld",gen);
  SS(T("Terraria.Testing.DebugOptions"),"ShowUnbreakableWall",unbreak);SS(MH,"sceneArea",scene);SS(MH,"sceneSnowiness",snow);
  w.WriteLine("E "+UD(ws)+" "+UD(rock)+" "+GS(MainT,"maxTilesY")+" "+(remix?1:0)+" "+(gen?1:0)+" "+(unbreak?1:0)+" "+scene.X+" "+scene.Y+" "+scene.Width+" "+scene.Height+" "+U(snow));}
 static FieldInfo bitsField;
 static void Sections(params bool[] loaded){var data=(Array)G(sections,"data");for(int i=0;i<data.Length;i++){var b=RuntimeHelpers.GetUninitializedObject(BitsT);bitsField.SetValue(b,(byte)(loaded[i]?1:0));data.SetValue(b,i);}
  w.WriteLine("K "+G(sections,"width")+" "+G(sections,"height")+" "+Join(loaded.Select(b=>b?1:0)));}
 // ---------- ops ----------
 static void Q(int x,int y){var t=M(MapT,"get_Item",typeof(int),typeof(int)).Invoke(map,new object[]{x,y});w.WriteLine("Q "+G(t,"Type")+" "+G(t,"Light")+" "+G(t,"_extraData"));}
 static void Op(string kind,int x,int y,string args,Func<object> body,bool tileAfter=true){
  w.WriteLine("O "+kind+" "+x+" "+y+(args==""?"":" "+args));
  try{var r=body();w.WriteLine("R ok "+(r is bool b?(b?"1":"0"):r==null?"-":r.ToString()));}
  catch(TargetInvocationException e){w.WriteLine("R ex "+e.InnerException.GetType().FullName);}
  if(tileAfter&&x>=0&&y>=0&&x<MaxX&&y<MaxY)Q(x,y);}
 static void UL(int x,int y,int l)=>Op("ul",x,y,l.ToString(),()=>M(MapT,"UpdateLighting",typeof(int),typeof(int),typeof(byte)).Invoke(map,new object[]{x,y,(byte)l}));
 static void Up(int x,int y,int l)=>Op("up",x,y,l.ToString(),()=>{M(MapT,"Update",typeof(int),typeof(int),typeof(byte)).Invoke(map,new object[]{x,y,(byte)l});return null;});
 static void Qu(int x,int y)=>Op("q",x,y,"",()=>M(MapT,"QueueUpdate",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}));
 static void UT(int x,int y)=>Op("ut",x,y,"",()=>M(MapT,"UpdateType",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}));
 static void CU(int x,int y)=>Op("cu",x,y,"",()=>{M(MapT,"ConsumeUpdate",typeof(int),typeof(int)).Invoke(map,new object[]{x,y});return null;});
 static void RV(int x,int y)=>Op("rv",x,y,"",()=>M(MapT,"IsRevealed",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}),false);
 static void Col(int x,int y)=>Op("col",x,y,"",()=>{var t=M(MapT,"get_Item",typeof(int),typeof(int)).Invoke(map,new object[]{x,y});return Packed(M(MH,"GetMapTileXnaColor",MapTileT,typeof(int),typeof(int)).Invoke(null,new object[]{t,x,y}));},false);
 static void CM(int x,int y,int l,int opt)=>Op("cm",x,y,l+" "+opt,()=>{var t=M(MH,"CreateMapTile",typeof(int),typeof(int),typeof(byte),typeof(int)).Invoke(null,new object[]{x,y,(byte)l,opt});return G(t,"Type")+" "+G(t,"Light")+" "+G(t,"_extraData");},false);
 static void ST(int x,int y,int type,int light,int extra)=>Op("st",x,y,type+" "+light+" "+extra,()=>{var t=N(MapTileT,(ushort)type,(byte)light,(byte)extra);var a=new object[]{x,y,t};M(MapT,"SetTile",typeof(int),typeof(int),MapTileT.MakeByRefType()).Invoke(map,a);return null;});
 static void Digest(){var arr=(Array)G(map,"_tiles");ulong h=14695981039346656037UL;const ulong P_=1099511628211UL;
  unchecked{for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++){var t=arr.GetValue(x,y);h=(h^(ushort)G(t,"Type"))*P_;h=(h^(byte)G(t,"Light"))*P_;h=(h^(byte)G(t,"_extraData"))*P_;}}
  w.WriteLine("D "+h);}
 static readonly int[] Special={4,15,19,21,26,27,28,31,80,82,83,84,89,105,129,133,134,137,149,160,165,178,184,185,186,187,227,240,242,419,420,423,428,440,441,453,457,461,467,468,493,518,519,529,530,548,560,572,591,597,627,628,647,648,649,650,653,692,693,694,695,696};
 static void BaseSample(int x,int y){var t=tiles.GetValue(x,y);if(t==null)return;int type=(ushort)G(t,"type");if(type==184&&(short)G(t,"frameX")/22==10)type=627;if(!Special.Contains(type))return;
  var a=new object[]{x,y,type,t,0};M(MH,"GetTileBaseOption",typeof(int),typeof(int),typeof(int),TileT,typeof(int).MakeByRefType()).Invoke(null,a);w.WriteLine("B "+x+" "+y+" "+type+" "+a[4]);}
 static int Light(int x,int y,int pass)=>((x*7+y*13+pass*29)%9==0)?0:(x*37+y*11+pass*53)%256;

 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");TileT=T("Terraria.Tile");MapT=T("Terraria.Map.WorldMap");MapTileT=T("Terraria.Map.MapTile");MH=T("Terraria.Map.MapHelper");WG=T("Terraria.WorldGen");SecT=T("Terraria.WorldSections");BitsT=T("Terraria.BitsByte");
  bitsField=BitsT.GetFields(BindingFlags.Instance|BindingFlags.NonPublic|BindingFlags.Public).First(f=>f.FieldType==typeof(byte));
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(instance);SS(MainT,"instance",instance);
  SS(MainT,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));M(MainT,"Initialize_TileAndNPCData1").Invoke(null,null);
  SS(MainT,"maxTilesX",MaxX);SS(MainT,"maxTilesY",MaxY);
  tiles=Array.CreateInstance(TileT,MaxX,MaxY);for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++)tiles.SetValue(N(TileT),x,y);SS(MainT,"tile",tiles);
  M(MH,"Initialize").Invoke(null,null);
  map=N(MapT,MaxX,MaxY);SS(MainT,"Map",map);
  sections=RuntimeHelpers.GetUninitializedObject(SecT);S(sections,"width",MaxX/200+1);S(sections,"height",MaxY/150+1);S(sections,"data",Array.CreateInstance(BitsT,(MaxX/200+1)*(MaxY/150+1)));SS(MainT,"sectionManager",sections);
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   // ---- tables ----
   w.WriteLine("TL "+Join((ushort[])GS(MH,"tileLookup")));w.WriteLine("WL "+Join((ushort[])GS(MH,"wallLookup")));
   w.WriteLine("CL "+Join(((Array)GS(MH,"colorLookup")).Cast<object>().Select(Packed)));w.WriteLine("SN "+Join((ushort[])GS(MH,"snowTypes")));
   w.WriteLine("POS "+GS(MH,"liquidPosition")+" "+GS(MH,"skyPosition")+" "+GS(MH,"dirtPosition")+" "+GS(MH,"rockPosition")+" "+GS(MH,"hellPosition")+" "+GS(MH,"wallRangeStart")+" "+GS(MH,"wallRangeEnd"));
   w.WriteLine("WC "+GS(T("Terraria.ID.WallID"),"Count"));
   w.WriteLine("PC "+Join(Enumerable.Range(0,41).Select(i=>Packed(M(WG,"paintColor",typeof(int)).Invoke(null,new object[]{i})))));
   int tileCount=Convert.ToInt32(GS(T("Terraria.ID.TileID"),"Count"));var sweep=Tl(10,10);
   foreach(var ff in new[]{new[]{0,0},new[]{54,36},new[]{18*7,18*11}}){int fx=ff[0],fy=ff[1];S(sweep,"frameX",(short)fx);S(sweep,"frameY",(short)fy);
    for(int t=0;t<tileCount;t++){S(sweep,"type",(ushort)t);var a=new object[]{10,10,t,sweep,-7};string r;
     try{M(MH,"GetTileBaseOption",typeof(int),typeof(int),typeof(int),TileT,typeof(int).MakeByRefType()).Invoke(null,a);r=a[4].ToString();}catch(TargetInvocationException){r="ex";}
     w.WriteLine("SW "+fx+" "+fy+" "+t+" "+r);}}
   S(sweep,"type",(ushort)0);S(sweep,"frameX",(short)0);S(sweep,"frameY",(short)0);
   // ---- fixture ----
   Env(20,40,false,false,false,new Rectangle(0,0,MaxX,MaxY),0.5f);Sections(true,true);
   for(int x=45;x<56;x++){SetTile(x,24,2,true);for(int y=25;y<36;y++)SetTile(x,y,0,true);}
   for(int x=56;x<61;x++)for(int y=42;y<51;y++)SetTile(x,y,1,true);
   for(int x=60;x<71;x++)for(int y=15;y<31;y++)SetTile(x,y,0,false,wall:2);
   for(int x=61;x<64;x++)for(int y=31;y<34;y++)SetTile(x,y,0,false,wall:27);
   SetTile(66,31,0,false,wall:21);SetTile(67,31,0,false,wall:90);SetTile(68,31,0,false,wall:366);SetTile(69,31,0,false,wall:367);
   for(int x=65;x<71;x++)for(int y=35;y<41;y++)SetTile(x,y,0,false,liquid:255,liqType:0,wall:x==65?2:0);
   SetTile(71,36,0,false,liquid:255,liqType:1);SetTile(72,36,0,false,liquid:200,liqType:2);SetTile(73,36,0,false,liquid:100,liqType:3);SetTile(74,36,0,false,liquid:32,liqType:0,wall:2);SetTile(75,36,0,false,liquid:33,liqType:0);
   SetTile(47,27,0,true,paint:5);SetTile(48,27,0,true,paint:29);SetTile(49,27,0,true,paint:30);SetTile(62,16,0,false,wall:2,wallPaint:30);SetTile(63,16,0,false,wall:2,wallPaint:29);SetTile(64,16,0,false,wall:2,wallPaint:7);
   SetTile(50,30,0,true,flags3:128);SetTile(51,30,0,true,flags3:32);SetTile(52,30,0,true,flags3:160);SetTile(64,18,0,false,wall:2,fullbrightWall:true);SetTile(65,18,0,false,wall:2,flags3:64);SetTile(66,18,0,false,wall:2,flags3:64,fullbrightWall:true);
   SetTile(52,22,19,true,fy:864);SetTile(53,22,19,true,fy:0);SetTile(54,22,51,true);SetTile(55,22,51,true);SetTile(54,21,697,true);SetTile(46,20,4,true,fy:22);
   SetTile(57,22,184,true,fx:220);SetTile(58,22,184,true,fx:0);SetTile(59,22,160,true,paint:5);SetTile(60,22,0,true,wall:350);
   for(int x=75;x<79;x++)for(int y=45;y<49;y++)SetTile(x,y,147,true);
   Null(44,30);Null(44,31);
   for(int x=0;x<MaxX;x++)for(int y=0;y<MaxY;y++)BaseSample(x,y);
   // ---- A: reveal (UpdateLighting on a fresh map) + colours ----
   for(int x=40;x<80;x++)for(int y=10;y<70;y++)UL(x,y,Light(x,y,0));
   Digest();for(int x=40;x<80;x++)for(int y=10;y<70;y++)Col(x,y);
   // ---- B: revisit: other light, zero light, same light ----
   for(int x=40;x<80;x+=3)for(int y=10;y<70;y+=2){UL(x,y,Light(x,y,1));UL(x,y,0);UL(x,y,(byte)G(M(MapT,"get_Item",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}),"Light"));}
   for(int x=40;x<80;x+=5)for(int y=10;y<70;y+=5)RV(x,y);RV(10,10);RV(119,259);
   Digest();
   // ---- C: queue / world edits / UpdateType / ConsumeUpdate, sections ----
   for(int x=44;x<62;x++)for(int y=20;y<40;y++){Qu(x,y);if((x+y)%3==0)Qu(x,y);}
   Qu(10,10);
   for(int x=45;x<50;x++)for(int y=25;y<30;y++)SetTile(x,y,0,false,wall:x==47?2:0); // dig dirt
   SetTile(50,30,1,true,paint:3);SetTile(44,30,2,true);
   Sections(false,true);for(int x=44;x<50;x++)for(int y=20;y<26;y++)UT(x,y);
   Sections(true,true);for(int x=44;x<62;x++)for(int y=20;y<40;y++)UT(x,y);
   for(int x=44;x<62;x+=2)for(int y=20;y<40;y++)CU(x,y);
   UT(10,10);Qu(45,26);UT(45,26);UT(45,26);
   Digest();for(int x=44;x<62;x++)for(int y=20;y<40;y++)Col(x,y);
   // ---- D: Update (unconditional), CreateMapTile with background option ----
   for(int x=40;x<80;x+=2)for(int y=10;y<70;y+=3)Up(x,y,Light(x,y,2));
   foreach(var y in new[]{5,19,20,21,39,40,41,59,60,61,200})foreach(var opt in new[]{0,1,7,9000})CM(70,y,77,opt);
   Digest();
   // ---- E: environments: remix, generating, snow scan (sceneArea excluding), snowiness edges, debug wall, fault ----
   Env(20,40,true,false,false,new Rectangle(0,0,MaxX,MaxY),0.5f);for(int y=8;y<22;y++)UL(41,y,200);
   foreach(var sn in new[]{0f,1f,2f,-1f,float.NaN,0.333f}){Env(20,40,false,false,false,new Rectangle(0,0,MaxX,MaxY),sn);for(int y=19;y<64;y+=4)Up(42,y,150);}
   Env(20,40,false,true,false,new Rectangle(0,0,10,10),0.9f);for(int y=19;y<64;y+=4)Up(43,y,150);
   Env(20,40,false,false,false,new Rectangle(0,0,10,10),0.9f);for(int x=70;x<84;x+=2)for(int y=39;y<56;y+=2)Up(x,y,180);
   Env(20,40,false,false,true,new Rectangle(0,0,MaxX,MaxY),0.5f);Up(60,22,99);Up(61,22,99);
   Env(20.5,40.25,false,false,false,new Rectangle(0,0,MaxX,MaxY),0.5f);for(int y=0;y<24;y++)Up(44,y,250);
   Env(20,40,false,false,false,new Rectangle(0,0,10,10),0.9f);Up(30,50,99);Up(50,30,99);UL(20,50,99);Up(100,90,99);Up(90,235,99);
   Digest();for(int x=40;x<80;x++)for(int y=10;y<70;y++)Col(x,y);
   // ---- F: same-light rewrites against the changed / queued bits (added after negatives-run1: update-conditional survived) ----
   Env(20,40,false,false,false,new Rectangle(0,0,MaxX,MaxY),0.5f);
   Func<int,int,int> cur=(x,y)=>(byte)G(M(MapT,"get_Item",typeof(int),typeof(int)).Invoke(map,new object[]{x,y}),"Light");
   for(int x=44;x<62;x+=3)for(int y=20;y<40;y+=3){CU(x,y);Up(x,y,cur(x,y));}
   for(int x=45;x<62;x+=3)for(int y=21;y<40;y+=3){Qu(x,y);Up(x,y,cur(x,y));UT(x,y);}
   for(int x=46;x<62;x+=3)for(int y=22;y<40;y+=3){Qu(x,y);UL(x,y,cur(x,y));UT(x,y);Qu(x,y);UL(x,y,Math.Min(255,cur(x,y)+7));UT(x,y);CU(x,y);UL(x,y,cur(x,y));}
   Digest();
   // ---- G: coverage for negatives-run1/run2 survivors ----
   for(int k=0;k<10;k++){SetTile(41+k,12,4,true,fy:22*k);SetTile(41+k,13,21,true,fx:36*k,fy:k%2==0?0:18);}
   SetTile(41,14,0,false,wall:21,wallPaint:5);SetTile(42,14,0,false,wall:90,wallPaint:5);SetTile(43,14,0,false,wall:168,wallPaint:5);SetTile(44,14,0,false,wall:241,wallPaint:5);
   SetTile(45,14,19,true,fy:864,flags3:128);SetTile(46,14,0,false,wall:367,fullbrightWall:true);
   SetTile(47,14,2,true,paint:5,flags3:128);SetTile(48,14,2,true,paint:29,flags3:128);SetTile(49,14,2,true,paint:30,flags3:128);
   SetTile(50,14,0,true,paint:29,flags3:128);SetTile(51,14,2,true,paint:5);SetTile(52,14,2,true,paint:29);SetTile(53,14,1,true,paint:29,flags3:128);
   for(int x=41;x<51;x++)for(int y=12;y<14;y++)BaseSample(x,y);
   for(int x=41;x<54;x++)for(int y=12;y<15;y++){UL(x,y,200);Col(x,y);UL(x,y,255);Col(x,y);}
   for(int x=50;x<56;x++)for(int y=30;y<36;y++)SetTile(x,y,0,false);
   for(int x=50;x<56;x++)for(int y=30;y<36;y++){UL(x,y,0);Col(x,y);}
   ST(41,16,1500,0,64);UT(41,16);ST(42,16,1500,90,64);UT(42,16);ST(43,16,1500,0,192);UT(43,16);Qu(43,16);
   Env(20,40,false,false,false,new Rectangle(0,0,MaxX,MaxY),1f);
   for(int x=40;x<44;x++)for(int y=20;y<60;y+=3){Qu(x,y);UT(x,y);}
   Env(30,40,false,false,false,new Rectangle(0,0,MaxX,MaxY),1f);
   for(int x=40;x<44;x++)for(int y=10;y<20;y+=2){Qu(x,y);UT(x,y);}
   Digest();
   // ---- H: fullbright tile/wall that still falls through to an underground background (light must be reset) ----
   SetTile(52,31,19,true,fy:864,flags3:128);SetTile(53,31,0,false,wall:367,fullbrightWall:true);SetTile(54,31,19,true,fy:864,flags3:128,wall:367,fullbrightWall:true);
   SetTile(52,45,19,true,fy:864,flags3:128);SetTile(53,45,0,false,wall:367,fullbrightWall:true);
   foreach(var c in new[]{new[]{52,31},new[]{53,31},new[]{54,31},new[]{52,45},new[]{53,45}}){UL(c[0],c[1],90);Col(c[0],c[1]);Up(c[0],c[1],40);CM(c[0],c[1],60,0);}
   Digest();
   w.WriteLine("Z");}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" is64="+Environment.Is64BitProcess+" terraria="+game.FullName);
 }
}
