using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;
// Terrain / TileRunner capture INSIDE the shipped Mono (physical clone of Terraria.bin.osx); reflection only on an
// unmodified clone of Terraria.exe. Real TerrainPass.ApplyPass (after the real WorldGen.Reset), real
// GenerateWorldSurfaceOffset, real WorldGen.TileRunner. Fixtures (world contents, flags, GenVars) are reflection writes and
// are all written to the corpus. Text corpus:
//   SET name n bits                         tile-property tables (0/1 string)
//   T name seed maxX maxY flags... | inputs leftBeachEnd rightBeachStart pad beachDistance   terrain run
//   W x n run;run;...  (run = count,type,wall,liquid,sTH,bTH,bTH2,bTH3,frameX,frameY)   whole world, per column RLE
//   O <TerrainOut fields as double bits / ints>     ;  G progressValueBits ;  Q inext seedFNV next1 next2   rand state
//   F seed feature flags... result bits inext seedFNV    GenerateWorldSurfaceOffset direct
//   R name seed width height flags... | genvars ...  runner session;  I digest of the initial world (generated from UnifiedRandom(seed*31+5)); per call:
//   C i j strengthBits steps type addTile speedXBits speedYBits noYChange overRide ignore | ok|ex Type | digest inext seedFNV
static class TerrainProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object GS(Type t,string n)=>Field(t,n).GetValue(null);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static MethodInfo M(Type t,string n,params Type[] p)=>t.GetMethod(n,F,null,p,null)??throw new MissingMethodException(t.FullName,n);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static ulong UD(double v)=>BitConverter.ToUInt64(BitConverter.GetBytes(v),0);
 static Type Main_,WG,TileT,UR,GV,SecretT,TP;static FieldInfo[] tf;static ConstructorInfo tileCtor;
 static Array tiles;static int MX,MY;static string dumpAt="";
 static void NewWorld(int mx,int my){MX=mx;MY=my;tiles=Array.CreateInstance(TileT,mx,my);for(int x=0;x<mx;x++)for(int y=0;y<my;y++)tiles.SetValue(tileCtor.Invoke(null),x,y);
  SS(Main_,"tile",tiles);SS(Main_,"maxTilesX",mx);SS(Main_,"maxTilesY",my);}
 static long[] Fields(object t){var v=new long[tf.Length];for(int i=0;i<tf.Length;i++)v[i]=Convert.ToInt64(tf[i].GetValue(t));return v;}
 static void DumpWorld(){
  for(int x=0;x<MX;x++){var sb=new System.Text.StringBuilder();long[] prev=null;int n=0;int runs=0;
   for(int y=0;y<=MY;y++){long[] cur=y<MY?Fields(tiles.GetValue(x,y)):null;
    if(prev!=null&&(cur==null||!cur.SequenceEqual(prev))){sb.Append(n).Append(',').Append(string.Join(",",prev)).Append(';');runs++;n=0;}
    if(cur!=null){prev=cur;n++;}}
   w.WriteLine("W "+x+" "+runs+" "+sb);}}
 const ulong P=1099511628211UL;
 static ulong Digest(){ulong h=14695981039346656037UL;unchecked{for(int x=0;x<MX;x++)for(int y=0;y<MY;y++){var t=tiles.GetValue(x,y);foreach(var f in tf)h=(h^(ulong)Convert.ToInt64(f.GetValue(t)))*P;}}return h;}
 static string RandState(object r){var a=(int[])G(r,"SeedArray");ulong h=14695981039346656037UL;unchecked{foreach(var v in a)h=(h^(ulong)(uint)v)*P;}return G(r,"inext")+" "+h;}
 static int Next(object r)=>(int)M(UR,"Next",Type.EmptyTypes).Invoke(r,null);
 static object Rand=>GS(Main_,"rand");
 // flags: drunk remix getGood notTheBees dontStarve tenth noSurface surfaceInSpace
 static void Flags(bool[] f){SS(WG,"drunkWorldGen",f[0]);SS(WG,"remixWorldGen",f[1]);SS(WG,"getGoodWorldGen",f[2]);SS(WG,"notTheBees",f[3]);SS(WG,"dontStarveWorldGen",f[4]);SS(WG,"tenthAnniversaryWorldGen",f[5]);
  S(GS(SecretT,"noSurface"),"_enabled",f[6]);S(GS(SecretT,"surfaceIsInSpace"),"_enabled",f[7]);S(GS(SecretT,"dualDungeons"),"_enabled",false);}
 static string FS(bool[] f)=>string.Join(" ",f.Select(b=>b?1:0));
 static void Terrain(string name,int seed,int mx,int my,bool[] fl,int[] beaches=null){
  Console.Error.WriteLine("terrain "+name);NewWorld(mx,my);Flags(fl);SS(Main_,"rand",N(UR,seed));
  var man=RuntimeHelpers.GetUninitializedObject(T("Terraria.WorldBuilding.WorldManifest"));S(man,"GenPassResults",Activator.CreateInstance(typeof(List<>).MakeGenericType(T("Terraria.WorldBuilding.GenPassResult"))));SS(WG,"Manifest",man);
  string reset="ok";try{M(WG,"Reset").Invoke(null,null);}catch(TargetInvocationException e){reset="ex "+e.InnerException.GetType().Name;Console.Error.WriteLine("Reset: "+e.InnerException);}
  if(beaches!=null){SS(GV,"leftBeachEnd",beaches[0]);SS(GV,"rightBeachStart",beaches[1]);} // declared test input
  if(fl.Any(b=>b))Flags(fl); // declared injection: Reset clears the world-seed flags, so variant flags are re-applied after it
  var conf=M(T("Terraria.WorldBuilding.WorldGenConfiguration"),"FromEmbeddedPath",typeof(string)).Invoke(null,new object[]{"Terraria.GameContent.WorldBuilding.Configuration.json"});
  var pc=M(conf.GetType(),"GetPassConfiguration",typeof(string)).Invoke(conf,new object[]{"Terrain"});
  int pad=(int)pc.GetType().GetMethod("Get").MakeGenericMethod(typeof(int)).Invoke(pc,new object[]{"FlatBeachPadding"});
  var act=new[]{(bool)GS(WG,"drunkWorldGen"),(bool)GS(WG,"remixWorldGen"),(bool)GS(WG,"getGoodWorldGen"),(bool)GS(WG,"notTheBees"),(bool)GS(WG,"dontStarveWorldGen"),(bool)GS(WG,"tenthAnniversaryWorldGen"),(bool)G(GS(SecretT,"noSurface"),"_enabled"),(bool)G(GS(SecretT,"surfaceIsInSpace"),"_enabled")}; // flags as they are after Reset
  w.WriteLine("T "+name+" "+seed+" "+mx+" "+my+" "+FS(act)+" | "+GS(GV,"leftBeachEnd")+" "+GS(GV,"rightBeachStart")+" "+pad+" "+GS(WG,"beachDistance")+" "+reset);
  // what RunPass does before Apply: Main.rand = new UnifiedRandom(seed); progress.Start(weight)
  SS(Main_,"rand",N(UR,seed));var prog=N(T("Terraria.WorldBuilding.GenerationProgress"));
  var pass=N(TP);M(TP,"ApplyPass",prog.GetType(),pc.GetType()).Invoke(pass,new object[]{prog,pc});
  DumpWorld();
  string D(string n)=>UD((double)GS(GV,n)).ToString();string I(string n)=>GS(GV,n).ToString();
  w.WriteLine("O "+UD((double)GS(Main_,"worldSurface"))+" "+UD((double)GS(Main_,"rockLayer"))+" "+D("rockLayer")+" "+D("rockLayerHigh")+" "+D("rockLayerLow")+" "+D("worldSurface")+" "+D("worldSurfaceHigh")+" "+D("worldSurfaceLow")
   +" "+I("waterLine")+" "+I("lavaLine")+" "+I("remixMushroomLayerLow")+" "+I("remixMushroomLayerHigh")+" "+I("remixSurfaceLayerLow")+" "+I("remixSurfaceLayerHigh"));
  w.WriteLine("G "+UD((double)G(prog,"_value")));var r=Rand;w.WriteLine("Q "+RandState(r)+" "+Next(r)+" "+Next(r));
 }
 static void Offsets(){var gen=M(TP,"GenerateWorldSurfaceOffset",T("Terraria.GameContent.Biomes.TerrainPass+TerrainFeatureType"));var ft=T("Terraria.GameContent.Biomes.TerrainPass+TerrainFeatureType");
  foreach(var fl in new[]{new bool[8],new[]{true,false,false,false,false,false,false,false},new[]{false,true,false,false,false,false,false,false},new[]{false,false,true,false,false,false,false,false}}){
   Flags(fl);int seed=fl.Count(b=>b)*1000+7;SS(Main_,"rand",N(UR,seed));
   for(int k=0;k<120;k++){int feat=k%7;var d=(double)gen.Invoke(null,new object[]{Enum.ToObject(ft,feat)});w.WriteLine("F "+seed+" "+feat+" "+FS(fl)+" "+UD(d)+" "+RandState(Rand));}}}
 static readonly int[] Types={0,1,2,53,59,147,45,189,190,196,460,717,367,368,396,397,40,57,5,4,12,6,7,9,25,23,60,151,191,3,24,61,73,63,130,566};
 static void Runner(string name,int seed,int mx,int my,bool[] fl,bool mudWall,int calls,Random g,bool safe,int lavaOverride=-1,int beachOverride=-1,int biasType=int.MinValue,int[] wallsOverride=null,bool wallFrameOnly=false,bool tenthFocus=false){
  Console.Error.WriteLine("runner "+name);NewWorld(mx,my);Flags(fl);
  SS(GV,"mudWall",mudWall);SS(GV,"waterLine",my/2+g.Next(-20,20));SS(GV,"lavaLine",my*3/4+g.Next(-20,20));if(lavaOverride>=0)SS(GV,"lavaLine",lavaOverride);
  var rect=Field(GV,"UndergroundDesertLocation").FieldType;SS(GV,"UndergroundDesertLocation",N(rect,mx/3,my/3,mx/4,my/4));
  SS(Main_,"worldSurface",(double)(my/4)+0.5);SS(Main_,"rockLayer",(double)(my/3)+0.25);g.Next(5,40); // (draw kept for a stable parameter stream) WorldGen.beachDistance is static readonly (InitOnly): never written; its .cctor constant is recorded
  Field(WG,"isGeneratingOrLoadingWorld").SetValue(null,true);
  // initial world from UnifiedRandom(seed * 31 + 5), x-major, so the replay regenerates it (only its digest is recorded)
  var gr=N(UR,seed*31+5);Func<int,int> nx=m=>(int)M(UR,"Next",typeof(int)).Invoke(gr,new object[]{m});Func<int,int,int> nr=(a,b)=>(int)M(UR,"Next",typeof(int),typeof(int)).Invoke(gr,new object[]{a,b});
  var walls=wallsOverride??new[]{0,0,0,2,15,64,1};
  for(int x=0;x<mx;x++)for(int y=0;y<my;y++){var t=tiles.GetValue(x,y);if(nx(5)==0)continue;
   S(t,"type",(ushort)Types[nx(Types.Length)]);S(t,"wall",(ushort)walls[nx(7)]);S(t,"liquid",(byte)(nx(3)==0?nx(256):0));
   S(t,"sTileHeader",(ushort)nx(65536));S(t,"bTileHeader",(byte)nx(256));S(t,"bTileHeader3",(byte)nx(256));S(t,"frameX",(short)(nx(4)==0?nr(-2,400):0));S(t,"frameY",(short)(nx(4)==0?nr(-2,400):0));}
  if(wallsOverride!=null)w.WriteLine("WV "+string.Join(",",wallsOverride));
  w.WriteLine("R "+name+" "+seed+" "+mx+" "+my+" "+FS(fl)+" | "+(mudWall?1:0)+" "+GS(GV,"waterLine")+" "+GS(GV,"lavaLine")+" "+(mx/3)+" "+(my/3)+" "+(mx/4)+" "+(my/4)+" "+UD((double)GS(Main_,"worldSurface"))+" "+UD((double)GS(Main_,"rockLayer"))+" "+GS(WG,"beachDistance"));
  w.WriteLine("I "+Digest());SS(Main_,"rand",N(UR,seed));
  if(wallFrameOnly){ // direct Framing.WallFrame calls (walls listed in the header's WV line)
   var wf=M(T("Terraria.Framing"),"WallFrame",typeof(int),typeof(int),typeof(bool));
   for(int c=0;c<calls;c++){int i=g.Next(-2,mx+2),j=g.Next(-2,my+2);bool reset=g.Next(3)!=0;string res;
    try{wf.Invoke(null,new object[]{i,j,reset});res="ok";}catch(TargetInvocationException e){res="ex "+e.InnerException.GetType().FullName;}
    w.WriteLine("V "+i+" "+j+" "+(reset?1:0)+" | "+res+" | "+Digest()+" "+RandState(Rand));}
   return;}
  var tr=M(WG,"TileRunner",typeof(int),typeof(int),typeof(double),typeof(int),typeof(int),typeof(bool),typeof(double),typeof(double),typeof(bool),typeof(bool),typeof(int));
  int[] rtypes=safe?Types.Concat(new[]{-1,-2}).Where(t=>t!=367&&t!=368).ToArray():Types.Concat(new[]{-1,-2}).ToArray();
  for(int c=0;c<calls;c++){
   int i=g.Next(-10,mx+10),j=g.Next(-10,my+10);double st=g.Next(2)==0?g.Next(1,40):g.NextDouble()*80;int steps=g.Next(4)==0?g.Next(-3,3):g.Next(1,120);int type=rtypes[g.Next(rtypes.Length)];if(biasType!=int.MinValue&&g.Next(2)==0)type=biasType;
   bool add=g.Next(3)==0;double sx=g.Next(3)==0?(g.NextDouble()*4-2):0, sy=g.Next(3)==0?(g.NextDouble()*4-2):0;bool noY=g.Next(3)==0,over=g.Next(4)!=0;int ign=g.Next(4)==0?Types[g.Next(Types.Length)]:-1;
   if(c%25==24){st=g.Next(150,400);steps=g.Next(5,40);} // large strength: speed-up chain levels
   if(tenthFocus){i=g.Next(560,760);j=g.Next(5,55);type=-2;st=g.Next(5,40);steps=g.Next(5,60);} // tenth-anniversary num3 reset band (supplement)
   bool dbg=dumpAt==name+":"+(c+1);if(dbg){w.WriteLine("DBG before");DumpWorld();}
   string res;try{tr.Invoke(null,new object[]{i,j,st,steps,type,add,sx,sy,noY,over,ign});res="ok";}catch(TargetInvocationException e){res="ex "+e.InnerException.GetType().FullName;}
   if(dbg){w.WriteLine("DBG after");DumpWorld();}
   w.WriteLine("C "+i+" "+j+" "+UD(st)+" "+steps+" "+type+" "+(add?1:0)+" "+UD(sx)+" "+UD(sy)+" "+(noY?1:0)+" "+(over?1:0)+" "+ign+" | "+res+" | "+Digest()+" "+RandState(Rand));}
 }
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  Main_=T("Terraria.Main");WG=T("Terraria.WorldGen");TileT=T("Terraria.Tile");UR=T("Terraria.Utilities.UnifiedRandom");GV=T("Terraria.WorldBuilding.GenVars");SecretT=T("Terraria.WorldGen+SecretSeed");TP=T("Terraria.GameContent.Biomes.TerrainPass");
  tf=new[]{"type","wall","liquid","sTileHeader","bTileHeader","bTileHeader2","bTileHeader3","frameX","frameY"}.Select(n=>Field(TileT,n)).ToArray();tileCtor=TileT.GetConstructor(Type.EmptyTypes);
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(Main_);GC.SuppressFinalize(instance);SS(Main_,"instance",instance);SS(Main_,"gameMenu",true);SS(Main_,"dedServ",true);
  SS(Main_,"rand",N(UR,42));M(Main_,"Initialize_TileAndNPCData1").Invoke(null,null);
  try{M(Main_,"Initialize_TileAndNPCData2").Invoke(null,null);}catch(TargetInvocationException e){Console.Error.WriteLine("Data2: "+e.InnerException.GetType().Name+" "+e.InnerException.Message);}
  M(T("Terraria.ID.TileID+Sets"),"PostSetupContent").Invoke(null,null); // the only writer of Sets.SaveSlopes (FieldScan)
  {var ltT=T("Terraria.Localization.LocalizedText");var gen=(Array)GS(T("Terraria.Lang"),"gen");for(int k=0;k<gen.Length;k++)if(gen.GetValue(k)==null)gen.SetValue(N(ltT,"WorldGeneration.gen"+k,""),k);} // Lang.gen[] (localization not loaded in this host; text only feeds progress.Message)
  SS(Main_,"ActiveWorldFileData",RuntimeHelpers.GetUninitializedObject(T("Terraria.IO.WorldFileData")));
  var only=args.Length>1?args[1]:"all";if(args.Length>2)dumpAt=args[2];
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   var sets=T("Terraria.ID.TileID+Sets");
   foreach(var na in new object[][]{new object[]{"tileStone",GS(Main_,"tileStone")},new object[]{"tileFrameImportant",GS(Main_,"tileFrameImportant")},new object[]{"tileCut",GS(Main_,"tileCut")},
     new object[]{"saveSlopes",GS(sets,"SaveSlopes")},new object[]{"ore",GS(sets,"Ore")},new object[]{"canBeClearedDuringGeneration",GS(sets,"CanBeClearedDuringGeneration")}}){var n=(string)na[0];var a=(bool[])na[1];
    w.WriteLine("SET "+n+" "+a.Length+" "+new string(a.Select(b=>b?'1':'0').ToArray()));}
   // WallFrame data (Framing.Initialize lookups, TruncatesWalls, wallLargeFrames, WallID.Count, ShouldShowInvisibleBlocksAndWalls)
   var fr=T("Terraria.Framing");try{M(fr,"Initialize").Invoke(null,null);}catch(TargetInvocationException e){Console.Error.WriteLine("Framing.Initialize: "+e.InnerException.Message);}
   string Jag(object o){var outer=(Array)o;var parts=new List<string>();foreach(var row in outer){var a=(Array)row;var cells=new List<string>();foreach(var v in a){var vt=v.GetType();cells.Add(vt.IsPrimitive?v.ToString():G(v,"X")+":"+G(v,"Y"));}parts.Add(string.Join(",",cells));}return string.Join("/",parts);}
   w.WriteLine("WF count "+GS(T("Terraria.ID.WallID"),"Count"));
   w.WriteLine("WF truncates "+new string(((bool[])GS(sets,"TruncatesWalls")).Select(b=>b?'1':'0').ToArray()));
   w.WriteLine("WF large "+string.Join(",",(byte[])GS(Main_,"wallLargeFrames")));
   foreach(var n in new[]{"phlebasTileFrameNumberLookup","lazureTileFrameNumberLookup","centerWallFrameLookup","wallFrameLookup"})w.WriteLine("WF "+n+" "+Jag(GS(fr,n)));
   string show;try{show=((bool)M(Main_,"ShouldShowInvisibleBlocksAndWalls").Invoke(null,null))?"1":"0";}catch(TargetInvocationException e){show="ex "+e.InnerException.GetType().Name;}
   w.WriteLine("WF show "+show);
   if(only=="all"||only=="offsets")Offsets();
   var g=new Random(20261119);
   if(only=="all"||only=="runner"){
    Runner("plain",11,240,160,new bool[8],false,250,g,true);
    Runner("drunk",12,240,160,new[]{true,false,false,false,false,false,false,false},false,150,g,true);
    Runner("remix",13,240,160,new[]{false,true,false,false,false,false,false,false},false,150,g,true);
    Runner("getgood",14,240,160,new[]{false,false,true,false,false,false,false,false},false,150,g,true);
    Runner("bees-starve",15,240,160,new[]{false,false,false,true,true,false,false,false},false,150,g,true);
    Runner("drunk-tenth-remix",16,240,160,new[]{true,true,false,false,false,true,false,false},false,150,g,true);
    Runner("getgood-tenth",17,240,160,new[]{false,false,true,false,false,true,false,false},false,150,g,true);
    Runner("mud-walls",18,240,400,new bool[8],true,150,g,false);
    Runner("mud-drunk",19,240,400,new[]{true,false,false,false,false,false,false,false},true,100,g,false);
    Runner("walls-367-368",20,240,160,new bool[8],false,150,g,false);
    // coverage added after negatives-run1 (10 survivors): liquid kinds away from the beach band, mud wall 15 band,
    // tall jungle world (vertical rules), cuttable frame-important and stone placement types, direct WallFrame
    Runner("liquid-getgood",21,1200,240,new[]{false,false,true,false,false,false,false,false},false,150,g,true,-1,5,-2);
    Runner("liquid-bees",22,1200,240,new[]{false,false,false,true,true,false,false,false},false,150,g,true,-1,5,-2);
    Runner("liquid-drunk-tenth-remix",23,1200,240,new[]{true,true,false,false,false,true,false,false},false,150,g,true,-1,5,-2);
    Runner("liquid-plain-lavaline",24,1200,240,new bool[8],false,150,g,true,120,5,-2);
    Runner("liquid-getgood-tenth",28,1200,240,new[]{false,false,true,false,false,true,false,false},false,150,g,true,-1,5,-2);
    Runner("mud-15-and-64",25,240,400,new bool[8],true,150,g,false,200);
    Runner("jungle-tall",26,300,700,new bool[8],false,100,g,true,-1,-1,59);
    var large=(byte[])GS(Main_,"wallLargeFrames");int l1=Array.IndexOf(large,(byte)1),l2=Array.IndexOf(large,(byte)2);
    Runner("wallframe-direct",27,200,150,new bool[8],false,400,g,true,-1,-1,int.MinValue,new[]{0,21,21,l1,l2,2,15,64,400,1},true);}
   if(only=="tenth") // supplement after negatives-run3: tr-tenth-reset-removed survived (band never hit)
    Runner("tenth-reset-band",29,1200,240,new[]{false,false,true,false,false,true,false,false},false,200,g,true,-1,5,-2,null,false,true);
   if(only=="all"||only=="terrain"){
    var n8=new bool[8];
    Terrain("seed42",42,4200,1200,n8);Terrain("seed123456",123456,4200,1200,n8);Terrain("seed-777",-777,4200,1200,n8);
    Terrain("drunk",2024,4200,1200,new[]{true,false,false,false,false,false,false,false});
    Terrain("remix",31,4200,1200,new[]{false,true,false,false,false,false,false,false});
    Terrain("getgood",9,4200,1200,new[]{false,false,true,false,false,false,false,false});
    Terrain("nosurface",5,4200,1200,new[]{false,false,false,false,false,false,true,false});
    Terrain("space",6,4200,1200,new[]{false,false,false,false,false,false,false,true});
    Terrain("beaches",7,4200,1200,n8,new[]{380,3820});
    Terrain("beaches-drunk",8,4200,1200,new[]{true,false,false,false,false,false,false,false},new[]{380,3820});
    Terrain("nosurface-integral-rock",24,4200,1200,new[]{false,false,false,false,false,false,true,false});
    Terrain("gap-rule-1",1,4200,1200,n8);Terrain("gap-rule-5",5,4200,1200,n8); // seeds selected by harness/SearchSeeds.lean
    }
   w.WriteLine("Z");}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" is64="+Environment.Is64BitProcess+" terraria="+game.FullName);
 }
}
