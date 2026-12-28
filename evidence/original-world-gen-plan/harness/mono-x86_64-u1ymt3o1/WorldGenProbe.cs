using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;
// World-generation plan capture INSIDE the shipped Mono (physical copy of Terraria.bin.osx); reflection only on an
// unmodified physical copy of Terraria.exe. Real WorldGen.AddPasses / AddGenerationPass (3 overloads) /
// DisablePassesForSpecialSeeds, real WorldGenerator(.ctor, Append, GenerateWorld, RunPass), real Controller(null),
// real GenerationProgress, real UnifiedRandom, real PassLegacy weights. Pass BODIES are probe delegates (the
// terrain passes are out of scope): they log what they observe and perform declared actions. Text corpus:
//   N field value                       GenPassNameID static strings (declaration order)
//   W key bits                          PassLegacy._weightMap entries (enumeration order), Single bits
//   U seed n v1..vn                     new UnifiedRandom(seed).Next() x n
//   F sky dual  /  P i type name weightBits enabled lambda  /  Q i enabled      registry, then after DisablePasses
//   S name seed abortAtStart            execution scenario;  I init  Main.rand = new UnifiedRandom(init) right before GenerateWorld
//   M name skipped randNext             WorldGen.Manifest.GenPassResults prefilled (resumption)
//   X i overload name weightBits disabled draws throw abort reseed setValue    pass spec (overload: legacy|weighted|genpass)
//   B i cpwBits twBits twpBits valueBits configNull n v1..vn [tp bits]           body log
//   E ok | E ex Type                    GenerateWorld outcome;  R ret
//   T name skipped randNext hasHash hash   results;  G twBits twpBits cpwBits valueBits  progress;  A v1 v2  Main.rand after
static class WorldGenProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static object GS(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static MethodInfo M(Type t,string n,params Type[] p)=>t.GetMethod(n,F,null,p,null)??throw new MissingMethodException(t.FullName,n);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static uint U(float v)=>BitConverter.ToUInt32(BitConverter.GetBytes(v),0);static ulong UD(double v)=>BitConverter.ToUInt64(BitConverter.GetBytes(v),0);
 static Type WG,WGen,GP,PL,GPR,UR,Ctl,Main_,LegacyM,Prog,Man,Conf;
 static int Next(object r)=>(int)M(UR,"Next",Type.EmptyTypes).Invoke(r,null);
 static object NewRand(int s)=>N(UR,s);
 // ---------- registry ----------
 static void Registry(bool sky,bool dual){
  SS(WG,"skyblockWorldGen",sky);var ds=GS(T("Terraria.WorldGen+SecretSeed"),"dualDungeons");S(ds,"_enabled",dual);
  var gen=N(WGen,123,null,null,null);SS(WG,"_generator",gen);M(WG,"AddPasses").Invoke(null,null);
  var ps=(IList)G(gen,"_passes");w.WriteLine("F "+(sky?1:0)+" "+(dual?1:0));
  for(int i=0;i<ps.Count;i++){var p=ps[i];string lam="-";if(PL.IsInstanceOfType(p)){var d=(Delegate)G(p,"_method");lam=d.Method.Name;}
   w.WriteLine("P "+i+" "+p.GetType().Name+" "+((string)G(p,"Name")).Replace(' ','_')+" "+UD((double)G(p,"Weight"))+" "+((bool)M(GP,"get_Enabled").Invoke(p,null)?1:0)+" "+lam);}
  M(WG,"DisablePassesForSpecialSeeds",ps.GetType()).Invoke(null,new object[]{ps});
  for(int i=0;i<ps.Count;i++)w.WriteLine("Q "+i+" "+((bool)M(GP,"get_Enabled").Invoke(ps[i],null)?1:0));
  SS(WG,"skyblockWorldGen",false);S(ds,"_enabled",false);
 }
 // ---------- execution ----------
 class Spec{public int I;public string Over,Name;public double Weight;public bool Disabled,Throw,Abort;public int Draws,Reseed;public double SetValue;}
 class Body{public Spec s;public object ctl;
  public void Run(object progress,object config){
   var r=GS(Main_,"rand");var vals=new List<int>();for(int k=0;k<s.Draws;k++)vals.Add(Next(r));
   string line="B "+s.I+" "+UD((double)G(progress,"CurrentPassWeight"))+" "+UD((double)G(progress,"TotalWeight"))+" "+UD((double)G(progress,"_totalWeightedProgress"))+" "+UD((double)G(progress,"_value"))+" "+(config==null?1:0)+" "+vals.Count+(vals.Count>0?" "+string.Join(" ",vals):"");
   if(!double.IsNaN(s.SetValue)){
    if(s.SetValue<10)M(Prog,"Set",typeof(double)).Invoke(progress,new object[]{s.SetValue});else M(Prog,"Set",typeof(double),typeof(double),typeof(double)).Invoke(progress,new object[]{0.25,s.SetValue-10,s.SetValue-9});
    line+=" tp "+UD((double)M(Prog,"get_TotalProgress").Invoke(progress,null))+" "+UD((double)G(progress,"_value"));}
   w.WriteLine(line);
   if(s.Reseed!=0)SS(Main_,"rand",NewRand(s.Reseed));
   if(s.Abort)S(ctl,"<QueuedAbort>k__BackingField",true);
   if(s.Throw)throw new InvalidOperationException("probe pass "+s.I);
  }}
 static void Scenario(string name,int seed,bool abortAtStart,Spec[] specs,string[][] prefill){
  Console.Error.WriteLine("scenario "+name);w.WriteLine("S "+name+" "+seed+" "+(abortAtStart?1:0));
  var man=RuntimeHelpers.GetUninitializedObject(Man);var results=Activator.CreateInstance(typeof(List<>).MakeGenericType(GPR));S(man,"GenPassResults",results);SS(WG,"Manifest",man);
  foreach(var pr in prefill){var r=N(GPR);M(GPR,"set_Name",typeof(string)).Invoke(r,new object[]{pr[0]});M(GPR,"set_Skipped",typeof(bool)).Invoke(r,new object[]{pr[1]=="1"});M(GPR,"set_RandNext",typeof(int)).Invoke(r,new object[]{int.Parse(pr[2])});((IList)results).Add(r);w.WriteLine("M "+pr[0].Replace(' ','_')+" "+pr[1]+" "+pr[2]);}
  var ctl=N(Ctl,new object[]{null});if(abortAtStart)S(ctl,"<QueuedAbort>k__BackingField",true);
  var conf=M(Conf,"FromEmbeddedPath",typeof(string)).Invoke(null,new object[]{"Terraria.GameContent.WorldBuilding.Configuration.json"});
  var prog=N(Prog);var gen=N(WGen,seed,conf,prog,ctl);SS(WG,"_generator",gen);
  foreach(var s in specs){
   var b=new Body{s=s,ctl=ctl};var del=Delegate.CreateDelegate(LegacyM,b,typeof(Body).GetMethod("Run"));
   if(s.Over=="legacy")M(WG,"AddGenerationPass",typeof(string),LegacyM).Invoke(null,new object[]{s.Name,del});
   else if(s.Over=="weighted")M(WG,"AddGenerationPass",typeof(string),typeof(double),LegacyM).Invoke(null,new object[]{s.Name,s.Weight,del});
   else M(WG,"AddGenerationPass",GP).Invoke(null,new object[]{N(PL,s.Name,del,s.Weight)});
   var ps=(IList)G(gen,"_passes");var p=ps[ps.Count-1];if(s.Disabled)M(GP,"Disable").Invoke(p,null);
   w.WriteLine("X "+s.I+" "+s.Over+" "+s.Name.Replace(' ','_')+" "+UD((double)G(p,"Weight"))+" "+(s.Disabled?1:0)+" "+s.Draws+" "+(s.Throw?1:0)+" "+(s.Abort?1:0)+" "+s.Reseed+" "+UD(s.SetValue));}
  int init=seed^0x5A5A;SS(Main_,"rand",NewRand(init));w.WriteLine("I "+init); // declared Main.rand before GenerateWorld (added after the first replay: carried state was undeclared)
  try{var ret=(bool)M(WGen,"GenerateWorld").Invoke(gen,null);w.WriteLine("E ok");w.WriteLine("R "+(ret?1:0));}
  catch(TargetInvocationException e){w.WriteLine("E ex "+e.InnerException.GetType().FullName);}
  foreach(var r in (IList)results){var h=M(GPR,"get_Hash").Invoke(r,null);
   w.WriteLine("T "+((string)M(GPR,"get_Name").Invoke(r,null)).Replace(' ','_')+" "+((bool)M(GPR,"get_Skipped").Invoke(r,null)?1:0)+" "+M(GPR,"get_RandNext").Invoke(r,null)+" "+(h==null?"0 0":"1 "+h));}
  w.WriteLine("G "+UD((double)G(prog,"TotalWeight"))+" "+UD((double)G(prog,"_totalWeightedProgress"))+" "+UD((double)G(prog,"CurrentPassWeight"))+" "+UD((double)G(prog,"_value")));
  var mr=GS(Main_,"rand");w.WriteLine("A "+Next(mr)+" "+Next(mr));
 }
 static Spec P(int i,string over,string name,int draws,bool dis=false,bool thr=false,bool abort=false,int reseed=0,double weight=1,double setValue=double.NaN)=>
  new Spec{I=i,Over=over,Name=name,Draws=draws,Disabled=dis,Throw=thr,Abort=abort,Reseed=reseed,Weight=weight,SetValue=setValue};

 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  WG=T("Terraria.WorldGen");WGen=T("Terraria.WorldBuilding.WorldGenerator");GP=T("Terraria.WorldBuilding.GenPass");PL=T("Terraria.GameContent.Generation.PassLegacy");
  GPR=T("Terraria.WorldBuilding.GenPassResult");UR=T("Terraria.Utilities.UnifiedRandom");Ctl=T("Terraria.WorldBuilding.WorldGenerator+Controller");Main_=T("Terraria.Main");
  LegacyM=T("Terraria.GameContent.Generation.WorldGenLegacyMethod");Prog=T("Terraria.WorldBuilding.GenerationProgress");Man=T("Terraria.WorldBuilding.WorldManifest");Conf=T("Terraria.WorldBuilding.WorldGenConfiguration");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(Main_);GC.SuppressFinalize(instance);SS(Main_,"instance",instance);SS(Main_,"gameMenu",true);
  SS(Main_,"rand",NewRand(42));M(Main_,"Initialize_TileAndNPCData1").Invoke(null,null);
  SS(Main_,"maxTilesX",24);SS(Main_,"maxTilesY",16);var tiles=Array.CreateInstance(T("Terraria.Tile"),24,16);for(int x=0;x<24;x++)for(int y=0;y<16;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);SS(Main_,"tile",tiles);
  SS(Main_,"ActiveWorldFileData",RuntimeHelpers.GetUninitializedObject(T("Terraria.IO.WorldFileData")));
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   var nid=T("Terraria.ID.GenPassNameID");foreach(var f in nid.GetFields(BindingFlags.Public|BindingFlags.Static).Where(f=>f.FieldType==typeof(string)))w.WriteLine("N "+f.Name+" "+((string)f.GetValue(null)).Replace(' ','_'));
   foreach(DictionaryEntry de in (IDictionary)GS(PL,"_weightMap"))w.WriteLine("W "+((string)de.Key).Replace(' ','_')+" "+U((float)de.Value));
   foreach(var s in new[]{0,1,-1,42,123,12345,999999,int.MaxValue,int.MinValue,-2147483647,161803398,-161803398}){var r=NewRand(s);var v=new List<int>();for(int k=0;k<70;k++)v.Add(Next(r));w.WriteLine("U "+s+" "+v.Count+" "+string.Join(" ",v));}
   Registry(false,false);Registry(true,false);Registry(false,true);Registry(true,true);
   var none=new string[0][];
   Scenario("basic",12345,false,new[]{P(0,"legacy","Terrain",3),P(1,"legacy","Tunnels",0),P(2,"legacy","Dunes",5,dis:true),P(3,"weighted","Custom A",2,weight:17.25),
     P(4,"genpass","Custom B",1,weight:0.5),P(5,"legacy","Not In Weight Map",4,setValue:0.4),P(6,"legacy","Mount Caves",2,thr:true),P(7,"legacy","Jungle",1,setValue:12.5),P(8,"legacy","Final Cleanup",0)},none);
   Scenario("reseed-in-pass",-7,false,new[]{P(0,"legacy","Grass",2,reseed:999),P(1,"legacy","Silt",1),P(2,"legacy","Webs",0,reseed:5),P(3,"legacy","Lakes",3,setValue:-2)},none);
   Scenario("min-seed-abort",int.MinValue,false,new[]{P(0,"legacy","Clay",1),P(1,"legacy","Gems",2),P(2,"legacy","Shimmer",1,abort:true),P(3,"legacy","Oasis",1),P(4,"legacy","Traps",1)},none);
   Scenario("abort-at-start",1,true,new[]{P(0,"legacy","Clay",1),P(1,"legacy","Gems",1)},none);
   Scenario("all-disabled",77,false,new[]{P(0,"legacy","Clay",1,dis:true),P(1,"weighted","X",1,dis:true,weight:3),P(2,"legacy","Gems",1,dis:true)},none);
   Scenario("resume",2024,false,new[]{P(0,"legacy","Terrain",1),P(1,"legacy","Tunnels",1),P(2,"legacy","Dunes",2),P(3,"legacy","Clay",1,thr:true),P(4,"legacy","Gems",0)},
     new[]{new[]{"Terrain","0","5"},new[]{"Tunnels","1","0"}});
   Scenario("results-exceed-passes",3,false,new[]{P(0,"legacy","Clay",1)},new[]{new[]{"A","0","1"},new[]{"B","0","2"}});
   Scenario("empty",5,false,new Spec[0],none);
   w.WriteLine("Z");}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured; runtime="+(dn??"not-mono")+" is64="+Environment.Is64BitProcess+" terraria="+game.FullName);
 }
}
