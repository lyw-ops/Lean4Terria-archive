using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// Runs INSIDE the shipped bundled Mono (physical copy of Terraria.bin.osx launching this assembly), on an unmodified
// physical copy of Terraria.exe. Calls the real private TileLightScanner methods by reflection and writes a text corpus:
//   H <name> <len> <hex bits/bytes>          static tables (once; verified unchanged at the end)
//   C <id> <method> <family> | ctx | grid | input | output      one native call per line
// Floats are raw IEEE bits in hex. Methods: T ApplyTileLight, W ApplyWallLight, S ApplySurfaceLight,
// H ApplyHellLight, L ApplyLiquidLight, G GetTileLight, U Update.
static class SourcesProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;static Random gen;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object GS(Type t,string n)=>Field(t,n).GetValue(null);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static string X32(float f)=>BitConverter.ToUInt32(BitConverter.GetBytes(f),0).ToString("X8");
 static string X64(double d)=>BitConverter.DoubleToInt64Bits(d).ToString("X16");
 static float F32(uint u)=>BitConverter.ToSingle(BitConverter.GetBytes(u),0);
 static Type MainT,TileT,ScanT,FRT,URT,Sets;static object scanner;static Array grid;const int GW=100,GH=400;
 static MethodInfo mT,mW,mS,mH,mL,mG,mU;

 // ---------- context ----------
 class Ctx{public byte mouse;public int dr,dg,db;public float demon,gtwh;public double tfve;public bool day;public double time;public bool rain;
  public int sun,moon;public float darken;public int net,player;public double ws;public int mx,my;public byte tr,tg,tb;public bool drawInv;public int cage;public float alpha13;}
 static float RF(float lo,float hi)=>lo+(float)gen.NextDouble()*(hi-lo);
 static Ctx RandCtx(){var c=new Ctx();c.mouse=(byte)(gen.Next(3)==0?gen.Next(256):190+gen.Next(66));c.dr=gen.Next(256);c.dg=gen.Next(256);c.db=gen.Next(256);
  c.demon=gen.Next(8)==0?(gen.Next(2)==0?0f:1f):(float)gen.NextDouble();c.gtwh=gen.Next(6)==0?F32((uint)gen.Next()):RF(0f,3600f);if(float.IsNaN(c.gtwh)||float.IsInfinity(c.gtwh)||Math.Abs(c.gtwh)>1e6f)c.gtwh=RF(0f,3600f);
  c.tfve=gen.NextDouble()*1e6;c.day=gen.Next(2)==0;c.time=gen.NextDouble()*54000;c.rain=gen.Next(3)==0;c.sun=gen.Next(3)==0?0:gen.Next(-2,9);c.moon=gen.Next(3)==0?0:gen.Next(-2,9);
  c.darken=gen.Next(3)==0?0f:(float)gen.NextDouble();c.net=gen.Next(3)==0?gen.Next(1,3):0;c.player=gen.Next(256);c.ws=200+gen.NextDouble()*100;c.mx=GW;c.my=1200;
  c.tr=(byte)gen.Next(256);c.tg=(byte)gen.Next(256);c.tb=(byte)gen.Next(256);c.drawInv=gen.Next(4)==0;c.cage=(int)GS(MainT,"cageFrames");c.alpha13=gen.Next(3)==0?0f:(float)gen.NextDouble();return c;}
 static float[] liquidAlpha;
 static void Apply(Ctx c){SS(MainT,"mouseTextColor",c.mouse);SS(MainT,"DiscoR",c.dr);SS(MainT,"DiscoG",c.dg);SS(MainT,"DiscoB",c.db);SS(MainT,"demonTorch",c.demon);
  SS(MainT,"GlobalTimeWrappedHourly",c.gtwh);SS(MainT,"timeForVisualEffects",c.tfve);SS(MainT,"dayTime",c.day);SS(MainT,"time",c.time);SS(MainT,"raining",c.rain);
  SS(MainT,"sundialCooldown",c.sun);SS(MainT,"moondialCooldown",c.moon);SS(MainT,"shimmerDarken",c.darken);SS(MainT,"netMode",c.net);SS(MainT,"myPlayer",c.player);
  SS(MainT,"worldSurface",c.ws);SS(MainT,"maxTilesX",c.mx);SS(MainT,"maxTilesY",c.my);SS(MainT,"tileColor",new Color(c.tr,c.tg,c.tb));S(scanner,"_drawInvisibleWalls",c.drawInv);
  SS(MainT,"cageFrames",c.cage);liquidAlpha[13]=c.alpha13;}
 static string CtxStr(Ctx c)=>string.Join(" ",new object[]{c.mouse,c.dr,c.dg,c.db,X32(c.demon),X32(c.gtwh),X64(c.tfve),c.day?1:0,X64(c.time),c.rain?1:0,c.sun,c.moon,X32(c.darken),c.net,c.player,X64(c.ws),c.mx,c.my,c.tr,c.tg,c.tb,c.drawInv?1:0,c.cage,X32(c.alpha13)});

 // ---------- tiles ----------
 static object NewTile(int type,int wall,int liquid,int s,int b,int b2,int b3,int fx,int fy){var t=Activator.CreateInstance(TileT);
  S(t,"type",(ushort)type);S(t,"wall",(ushort)wall);S(t,"liquid",(byte)liquid);S(t,"sTileHeader",(ushort)s);S(t,"bTileHeader",(byte)b);S(t,"bTileHeader2",(byte)b2);S(t,"bTileHeader3",(byte)b3);
  S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);return t;}
 static string TileStr(object t)=>t==null?"-":string.Join(" ",new object[]{(ushort)G(t,"type"),(ushort)G(t,"wall"),(byte)G(t,"liquid"),(ushort)G(t,"sTileHeader"),(byte)G(t,"bTileHeader"),(byte)G(t,"bTileHeader2"),(byte)G(t,"bTileHeader3"),(short)G(t,"frameX"),(short)G(t,"frameY")});
 static List<(int x,int y)> placed=new List<(int,int)>();
 static void Place(int x,int y,object t){if(x<0||y<0||x>=GW||y>=GH)return;grid.SetValue(t,x,y);placed.Add((x,y));}
 static void ClearGrid(){foreach(var (x,y) in placed)grid.SetValue(null,x,y);placed.Clear();}
 static string GridStr(){var cells=placed.Distinct().Where(p=>grid.GetValue(p.x,p.y)!=null).ToList();return GW+" "+GH+" "+cells.Count+(cells.Count>0?" ":"")+string.Join(" ",cells.Select(p=>p.x+" "+p.y+" "+TileStr(grid.GetValue(p.x,p.y))));}
 static int RandFrame(int[] steps,int max){int k=gen.Next(10);if(k==0)return gen.Next(-32768,32768);if(k==1)return -gen.Next(1,200);int st=steps[gen.Next(steps.Length)];return st*gen.Next(0,max/st+1)+(gen.Next(8)==0?gen.Next(1,st):0);}
 static int RandHeaderS(bool active){int s=gen.Next(65536);if(gen.Next(2)==0)s&=~0x7400;s=active?(s|32):(s&~32);if(gen.Next(3)==0)s&=~31;return s;}
 static int RandLiquid(){switch(gen.Next(8)){case 0:return 0;case 1:return 255;case 2:return 200;case 3:return 199;case 4:return 254;case 5:return 1;default:return gen.Next(256);}}
 static object RandTile(int type,int wall,bool active){int fx=RandFrame(new[]{18,22,36,54,108,2,10},2200),fy=RandFrame(new[]{18,22,36,54,90,2},4000);
  return NewTile(type,wall,gen.Next(3)==0?0:RandLiquid(),RandHeaderS(active),gen.Next(256),gen.Next(256),gen.Next(256),fx,fy);}

 // ---------- FastRandom / UnifiedRandom ----------
 static object FR(ulong s){var r=Activator.CreateInstance(FRT);FRT.GetMethod("set_Seed",F).Invoke(r,new object[]{s});return r;}
 static ulong Seed(object r)=>(ulong)FRT.GetMethod("get_Seed",F).Invoke(r,null);
 static ulong R64()=>((ulong)(uint)gen.Next()<<33)^((ulong)(uint)gen.Next()<<11)^(ulong)(uint)gen.Next();
 static object SetMainRand(int? seed){object r=seed==null?null:Activator.CreateInstance(URT,new object[]{seed.Value});SS(MainT,"rand",r);return r;}
 static string RandAfter(){var r=GS(MainT,"rand");return r==null?"N":X64((double)URT.GetMethod("NextDouble",F,null,Type.EmptyTypes,null).Invoke(r,null));}

 // ---------- one call ----------
 static int nextId=0;
 static void Emit(char method,string family,Ctx c,int x,int y,object tile,Vector3 light,ulong rseed,int? mainSeed,ulong scanSeed){
  Apply(c);S(scanner,"_random",FR(scanSeed));SetMainRand(mainSeed);
  string head="C "+(nextId++)+" "+method+" "+family+" | "+CtxStr(c)+" | "+GridStr()+" | "+x+" "+y+" "+TileStr(tile)+" "+X32(light.X)+" "+X32(light.Y)+" "+X32(light.Z)+" "+rseed.ToString("X16")+" "+(mainSeed==null?"N":mainSeed.Value.ToString())+" "+scanSeed.ToString("X16")+" | ";
  string outp;
  try{
   object[] a;Vector3 res;ulong rAfter=rseed;
   switch(method){
    case 'T':a=new object[]{tile,x,y,FR(rseed),light};mT.Invoke(scanner,a);res=(Vector3)a[4];rAfter=Seed(a[3]);break;
    case 'W':a=new object[]{tile,x,y,FR(rseed),light};mW.Invoke(scanner,a);res=(Vector3)a[4];rAfter=Seed(a[3]);break;
    case 'S':a=new object[]{tile,x,y,light};mS.Invoke(scanner,a);res=(Vector3)a[3];break;
    case 'H':a=new object[]{tile,x,y,light};mH.Invoke(scanner,a);res=(Vector3)a[3];break;
    case 'L':a=new object[]{tile,light};mL.Invoke(scanner,a);res=(Vector3)a[1];break;
    case 'G':a=new object[]{x,y,light};mG.Invoke(scanner,a);res=(Vector3)a[2];break;
    default:mU.Invoke(scanner,null);res=light;break;}
   outp="ok "+X32(res.X)+" "+X32(res.Y)+" "+X32(res.Z)+" "+rAfter.ToString("X16")+" "+RandAfter()+" "+Seed(G(scanner,"_random")).ToString("X16");
  }catch(TargetInvocationException e){outp="err "+e.InnerException.GetType().FullName+" "+RandAfter()+" "+Seed(G(scanner,"_random")).ToString("X16");}
  w.WriteLine(head+outp);ClearGrid();
 }
 static float Z(){switch(gen.Next(4)){case 0:return -0.0f;case 1:return 0f;case 2:return RF(0f,0.1f);default:return RF(0f,1.6f);}}
 static Vector3 RandLight(){int k=gen.Next(7);if(k==0)return Vector3.Zero;if(k==6)return new Vector3(Z(),Z(),Z());if(k==1)return new Vector3(F32((uint)gen.Next()),F32((uint)gen.Next()),F32((uint)gen.Next()));
  return new Vector3(RF(0f,1.6f),RF(0f,1.6f),RF(0f,1.6f));}

 static bool[] tileLighted;
 // ---------- families ----------
 static void Tiles(){
  int n=tileLighted.Length;
  for(int type=0;type<n+3;type++){
   bool lit=type<n&&tileLighted[type];int reps=lit?160:(type<n?2:4);
   for(int k=0;k<reps;k++){var c=RandCtx();int x=gen.Next(2,GW-2),y=gen.Next(2,GH-2);var t=RandTile(type,gen.Next(400),true);
    if(gen.Next(5)==0)S(t,"frameX",(short)0);
    if(type==171&&gen.Next(3)!=0){int fx=gen.Next(0,10),fy=gen.Next(0,y+3);S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);Place(x-fx,y-fy,RandTile(171,0,true));}
    if(type==718&&gen.Next(2)==0)Place(x,y-1,RandTile(gen.Next(700),0,gen.Next(2)==0));
    if(type>=316&&type<=318&&gen.Next(6)==0)c.cage=gen.Next(3)==0?0:gen.Next(-3,30);
    if(type==719&&gen.Next(20)==0)c.gtwh=F32((uint)gen.Next());
    if(type==350&&gen.Next(20)==0)c.tfve=gen.Next(2)==0?double.NaN:1e300;
    Place(x,y,t);Emit('T',lit?"tile-lit":"tile-unlit",c,x,y,t,RandLight(),R64(),null,R64());}}
 }
 static void Walls(){
  int nw=((bool[])GS(MainT,"wallLight")).Length;int[] lit={33,44,137,153,154,155,156,164,165,166,174,175,176,182,341,342,343,344,345,346,357};
  for(int wall=0;wall<nw+3;wall++){int reps=lit.Contains(wall)?80:2;
   for(int k=0;k<reps;k++){var c=RandCtx();int x=gen.Next(2,GW-2),y=gen.Next(2,GH-2);
    int type=gen.Next(3)==0?gen.Next(n0):(gen.Next(2)==0?1:0);var t=RandTile(type,wall,gen.Next(3)!=0);Place(x,y,t);
    Emit('W',"wall",c,x,y,t,RandLight(),R64(),null,R64());}}
 }

 // every switch index of the frame-selected families (gating satisfied), plus out-of-range indices
 static void FrameCase(int type,int fx,int fy,int k){var c=RandCtx();int x=gen.Next(2,GW-2),y=gen.Next(2,GH-2);var t=RandTile(type,gen.Next(400),true);
  S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);int s=(ushort)G(t,"sTileHeader");s&=~31;if(k%3==2)s|=gen.Next(1,32);if(k%5==4)s|=gen.Next(26,28);S(t,"sTileHeader",(ushort)s);
  Place(x,y,t);Emit('T',"frames",c,x,y,t,RandLight(),R64(),null,R64());}
 static void Frames(){
  for(int k=0;k<4;k++){
   for(int i=-2;i<=72;i++){FrameCase(93,0,54*(i+1)+gen.Next(54),k);FrameCase(33,0,22*i+gen.Next(22),k);FrameCase(42,0,36*i+gen.Next(36),k);
    FrameCase(gen.Next(2)==0?100:173,18*gen.Next(2),36*(i+1)+gen.Next(36),k);
    int m=i>=30?1:0;if(i>=67)m=2;FrameCase(34,108*m+gen.Next(3)*18,54*(i+7-37*m)+gen.Next(54),k);}
   for(int i=-1;i<=26;i++){FrameCase(4,22*gen.Next(3),22*i+gen.Next(22),k);FrameCase(658,0,54*i,k);}
   for(int i=-1;i<=17;i++){FrameCase(597,54*i,0,k);FrameCase(572,0,36*i,k);FrameCase(405,54*i-54*gen.Next(2),0,k);FrameCase(215,54*i,18*gen.Next(3),k);
    FrameCase(129,18*i,0,k);FrameCase(149,18*i,0,k);FrameCase(84,18*i,0,k);FrameCase(83,18*i,0,k);FrameCase(429,18*i,0,k);FrameCase(20,18*(i+20),0,k);}
   foreach(var fx in new[]{0,18,36,54,90,110,132,144,154,176,198,220,234,252,306,324,-18})foreach(var ty in new[]{184,209,61,703,83,26,31,695,696,349,564,96,98,92,592,593,594,548,372,646,174,35,95,49,519,27,171})FrameCase(ty,fx,gen.Next(3)==0?90:18*gen.Next(4),k);
  }
 }
 static int n0;
 static int SkyType(){bool[] ns=(bool[])GS(MainT,"tileNoSunLight");bool[] aw=(bool[])GS(Sets,"AllowLightInWater");
  int k=gen.Next(4);for(int i=0;i<50;i++){int t=gen.Next(ns.Length);if(k==0&&ns[t])return t;if(k==1&&aw[t])return t;if(k==2&&!ns[t])return t;}return gen.Next(ns.Length);}
 static int SkyWall(){int k=gen.Next(6);if(k==0)return 73;if(k==1)return 227;if(k==2)return 88+gen.Next(6);if(k==3)return 241;bool[] wl=(bool[])GS(MainT,"wallLight");return gen.Next(wl.Length);}
 static object SkyTile(int x,int y,bool forHell){int type=SkyType();var t=NewTile(type,SkyWall(),RandLiquid(),RandHeaderS(gen.Next(4)!=0),gen.Next(256),gen.Next(256),gen.Next(256),gen.Next(-40,400),gen.Next(-40,400));
  Place(x,y,t);foreach(var (dx,dy) in new[]{(0,-1),(0,1),(-1,0),(1,0)}){if(gen.Next(8)==0)continue;Place(x+dx,y+dy,NewTile(gen.Next(700),0,gen.Next(3)==0?RandLiquid():0,RandHeaderS(gen.Next(2)==0),gen.Next(256),0,0,0,0));}return t;}
 static void Sky(){
  for(int k=0;k<9000;k++){var c=RandCtx();int x=gen.Next(1,GW-1),y=gen.Next(1,GH-1);if(gen.Next(30)==0){x=gen.Next(2)==0?0:GW-1;}var t=SkyTile(x,y,false);
   int? seed=gen.Next(25)==0?(int?)null:gen.Next();Emit('S',"surface",c,x,y,t,RandLight(),0,seed,R64());}
  for(int k=0;k<6000;k++){var c=RandCtx();int x=gen.Next(1,GW-1),y=gen.Next(1,GH-1);if(gen.Next(30)==0){y=gen.Next(2)==0?0:GH-1;}var t=SkyTile(x,y,true);
   Emit('H',"hell",c,x,y,t,RandLight(),0,null,R64());}
 }
 static void Liquids(){
  for(int k=0;k<4000;k++){var c=RandCtx();int b=gen.Next(256);if(gen.Next(2)==0)b=(b&~96)|(gen.Next(4)<<5);var t=NewTile(gen.Next(700),0,RandLiquid(),RandHeaderS(true),b,0,0,0,0);
   Emit('L',"liquid",c,0,0,t,RandLight(),0,null,R64());}
 }
 static void Full(){
  bool[] lit=tileLighted;var litTypes=Enumerable.Range(0,lit.Length).Where(i=>lit[i]).ToArray();
  for(int k=0;k<12000;k++){var c=RandCtx();int regime=gen.Next(3);int x=gen.Next(1,GW-1),y=gen.Next(1,GH-1);
   if(regime==0)c.ws=y+gen.Next(0,40);else if(regime==1){c.ws=y-gen.Next(1,40);c.my=y+200+gen.Next(0,40);}else{c.ws=y-gen.Next(1,40);c.my=y+200-gen.Next(1,40);}
   object t=null;if(gen.Next(40)!=0){int type=gen.Next(3)==0?gen.Next(lit.Length):litTypes[gen.Next(litTypes.Length)];
    t=NewTile(type,SkyWall(),gen.Next(3)==0?RandLiquid():0,RandHeaderS(gen.Next(5)!=0),gen.Next(256),gen.Next(256),gen.Next(256),RandFrame(new[]{18,22,36,54,108},2200),RandFrame(new[]{18,22,36,54,90},4000));
    Place(x,y,t);foreach(var (dx,dy) in new[]{(0,-1),(0,1),(-1,0),(1,0)}){if(gen.Next(6)==0)continue;Place(x+dx,y+dy,NewTile(gen.Next(700),0,gen.Next(3)==0?RandLiquid():0,RandHeaderS(gen.Next(2)==0),gen.Next(256),0,0,0,0));}
    if(type==171){int fx=gen.Next(0,12),fy=gen.Next(0,y+2);S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);Place(x-fx,y-fy,RandTile(171,0,true));}}
   if(gen.Next(60)==0){x=gen.Next(2)==0?-1:GW;}
   int? seed=gen.Next(25)==0?(int?)null:gen.Next();Emit('G',"get-tile-light",c,x,y,null,Vector3.Zero,0,seed,R64());}
  for(int k=0;k<40;k++){var c=RandCtx();Emit('U',"update",c,0,0,null,Vector3.Zero,0,null,R64());}
 }

 static string Bits(bool[] a)=>new string(a.Select(b=>b?'1':'0').ToArray());
 static void Header(){
  void HB(string n,bool[] a)=>w.WriteLine("H "+n+" "+a.Length+" "+Bits(a));
  HB("tileLighted",(bool[])GS(MainT,"tileLighted"));HB("tileNoSunLight",(bool[])GS(MainT,"tileNoSunLight"));HB("wallLight",(bool[])GS(MainT,"wallLight"));
  HB("allowLightInWater",(bool[])GS(Sets,"AllowLightInWater"));HB("tileSolid",(bool[])GS(MainT,"tileSolid"));HB("tileSolidTop",(bool[])GS(MainT,"tileSolidTop"));
  HB("tileBlockLight",(bool[])GS(MainT,"tileBlockLight"));HB("crackedBricks",(bool[])GS(Sets,"CrackedBricks"));
  w.WriteLine("H liquidAlpha "+liquidAlpha.Length+" "+string.Join(",",liquidAlpha.Select(X32)));
  var jm=(byte[,])GS(MainT,"jellyfishCageMode");var flat=new List<string>();for(int i=0;i<jm.GetLength(0);i++)for(int j=0;j<jm.GetLength(1);j++)flat.Add(jm[i,j].ToString());
  w.WriteLine("H jellyfishCageMode "+jm.GetLength(0)+"x"+jm.GetLength(1)+" "+string.Join(",",flat));
 }

 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var nm=new AssemblyName(e.Name).Name;var p=Path.Combine(root,nm+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+nm+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");TileT=T("Terraria.Tile");ScanT=T("Terraria.Graphics.Light.TileLightScanner");FRT=T("Terraria.Utilities.FastRandom");URT=T("Terraria.Utilities.UnifiedRandom");Sets=T("Terraria.ID.TileID+Sets");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var inst=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(inst);SS(MainT,"instance",inst);SetMainRand(42);
  MainT.GetMethod("Initialize_TileAndNPCData1",F).Invoke(null,null);MainT.GetMethod("Initialize_TileAndNPCData2",F).Invoke(null,null);
  var torch=T("Terraria.ID.TorchID");bool torchWasNull=GS(torch,"_lights")==null;if(torchWasNull)torch.GetMethod("Initialize",F).Invoke(null,null);
  if(GS(MainT,"jellyfishCageMode")==null)throw new Exception("jellyfishCageMode null");
  scanner=Activator.CreateInstance(ScanT,true);
  mT=ScanT.GetMethod("ApplyTileLight",F);mW=ScanT.GetMethod("ApplyWallLight",F);mS=ScanT.GetMethod("ApplySurfaceLight",F);mH=ScanT.GetMethod("ApplyHellLight",F);
  mL=ScanT.GetMethod("ApplyLiquidLight",F);mG=ScanT.GetMethod("GetTileLight",F);mU=ScanT.GetMethod("Update",F);
  grid=Array.CreateInstance(TileT,GW,GH);SS(MainT,"tile",grid);
  liquidAlpha=(float[])GS(MainT,"liquidAlpha");tileLighted=(bool[])GS(MainT,"tileLighted");n0=tileLighted.Length;
  gen=new Random(int.Parse(args[1]));
  {var jm=(byte[,])GS(MainT,"jellyfishCageMode");for(int i=0;i<jm.GetLength(0);i++)for(int j=0;j<jm.GetLength(1);j++)jm[i,j]=(byte)gen.Next(4);}
  for(int i=0;i<liquidAlpha.Length;i++)if(i!=13)liquidAlpha[i]=(float)gen.NextDouble();
  var before=new[]{"tileLighted","tileNoSunLight","wallLight","tileSolid","tileSolidTop","tileBlockLight"}.Select(n=>Bits((bool[])GS(MainT,n))).ToArray();
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("SOURCESCAP1 torchInitializeCalled="+(torchWasNull?1:0)+" cageFrames="+GS(MainT,"cageFrames"));
   Header();var parts=args.Length>2?args[2]:"tiles,frames,walls,sky,liquids,full";
   if(parts.Contains("tiles"))Tiles();if(parts.Contains("frames"))Frames();if(parts.Contains("walls"))Walls();if(parts.Contains("sky"))Sky();if(parts.Contains("liquids"))Liquids();if(parts.Contains("full"))Full();
   var after=new[]{"tileLighted","tileNoSunLight","wallLight","tileSolid","tileSolidTop","tileBlockLight"}.Select(n=>Bits((bool[])GS(MainT,n))).ToArray();
   if(!before.SequenceEqual(after))throw new Exception("static tables changed");
   w.WriteLine("Z "+nextId);}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  var ri=Type.GetType("System.Runtime.InteropServices.RuntimeInformation");var pa=ri?.GetProperty("ProcessArchitecture")?.GetValue(null,null);
  Console.WriteLine("captured "+nextId+" calls; runtime="+(dn??"not-mono")+" arch="+(pa??"unknown")+" intptr="+IntPtr.Size+" monoEnv='"+Environment.GetEnvironmentVariable("MONO_ENV_OPTIONS")+"' terraria="+game.FullName);
 }
}
