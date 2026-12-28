using System;using System.IO;using System.Linq;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// Root review follow-up (root-review/REVIEW.md item 3): direct native coverage of the PUBLIC Lean functions
// `immuneAlpha` / `immuneAlphaPure`, including shadow (alphaReduction) > 0, which BoringSetup never exposes.
// Runs INSIDE the shipped bundled Mono (APFS clone of Terraria.bin.osx) on an unmodified clone of Terraria.exe and
// calls the REAL Player.GetImmuneAlpha(Color, float) and Player.GetImmuneAlphaPure(Color, float).
// Output: "I id immuneAlpha shimmerBits shadowBits r g b a | alpha r g b a | pure r g b a" (errors: "| ERR ...").
static class ImmuneProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Random gen;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static string X32(float f)=>BitConverter.ToUInt32(BitConverter.GetBytes(f),0).ToString("X8");
 static string C(Color c)=>c.R+" "+c.G+" "+c.B+" "+c.A;
 static float Pick(float[] edges,Func<float> rnd)=>gen.Next(3)==0?edges[gen.Next(edges.Length)]:rnd();
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var nm=new AssemblyName(e.Name).Name;var pth=Path.Combine(root,nm+".dll");if(File.Exists(pth))return Assembly.LoadFrom(pth);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+nm+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  var MainT=T("Terraria.Main");var PlayerT=T("Terraria.Player");var UR=T("Terraria.Utilities.UnifiedRandom");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var inst=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(inst);SS(MainT,"instance",inst);SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{42}));
  MainT.GetMethod("Initialize_TileAndNPCData1",F).Invoke(null,null);MainT.GetMethod("Initialize_TileAndNPCData2",F).Invoke(null,null);
  var mA=PlayerT.GetMethod("GetImmuneAlpha",F,null,new[]{typeof(Color),typeof(float)},null);
  var mP=PlayerT.GetMethod("GetImmuneAlphaPure",F,null,new[]{typeof(Color),typeof(float)},null);
  gen=new Random(int.Parse(args[1]));int n=int.Parse(args[2]);
  float[] shadowEdges={0f,1f,0.5f,1e-7f,-0.25f,1.25f,0.99999994f};
  float[] shimmerEdges={0f,0.8f,0.79999995f,0.8000001f,1f,1e-7f,-0.1f};
  int[] immuneEdges={0,1,124,125,126,127,254,255,-5,300};
  var p=Activator.CreateInstance(PlayerT);
  using(var w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("IMMUNECAP1");
   for(int i=0;i<n;i++){
    int ia=gen.Next(3)==0?immuneEdges[gen.Next(immuneEdges.Length)]:gen.Next(0,256);
    float shim=gen.Next(2)==0?0f:Pick(shimmerEdges,()=>(float)gen.NextDouble());
    // shadow > 0 in at least ~2/3 of the cases (the review gap)
    float shadow=gen.Next(3)==0?Pick(shadowEdges,()=>(float)gen.NextDouble()):(float)gen.NextDouble()*0.999f+0.0005f;
    var c=new Color(gen.Next(256),gen.Next(256),gen.Next(256),gen.Next(4)==0?gen.Next(256):255);
    S(p,"immuneAlpha",ia);S(p,"shimmerTransparency",shim);
    string ra,rp;
    try{ra=C((Color)mA.Invoke(p,new object[]{c,shadow}));}catch(Exception e){ra="ERR "+((e as TargetInvocationException)?.InnerException??e).GetType().Name;}
    try{rp=C((Color)mP.Invoke(p,new object[]{c,shadow}));}catch(Exception e){rp="ERR "+((e as TargetInvocationException)?.InnerException??e).GetType().Name;}
    w.WriteLine("I "+i+" "+ia+" "+X32(shim)+" "+X32(shadow)+" "+C(c)+" | "+ra+" | "+rp);
   }
   w.WriteLine("Z "+n);
  }
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured "+n+" cases; runtime="+(dn??"not-mono")+" arch="+IntPtr.Size);
 }
}
