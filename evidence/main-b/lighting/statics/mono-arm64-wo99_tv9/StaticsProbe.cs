using System;using System.IO;using System.Linq;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;
// main B: real Main.DoUpdate_AnimateTileGlows and SceneState.UpdateShimmer in the shipped Mono (reflection only, unmodified
// physical copy of Terraria.exe). Lines: G step demonTorchBits dir | S step inputs... | alphaBits darkenBits delayBits
static class StaticsProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static uint U(float v)=>BitConverter.ToUInt32(BitConverter.GetBytes(v),0);
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var n=new AssemblyName(e.Name).Name;var p=Path.Combine(root,n+".dll");if(File.Exists(p))return Assembly.LoadFrom(p);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+n+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  Field(T("Terraria.Program"),"SavePath").SetValue(null,Path.Combine(Path.GetDirectoryName(args[0]),"save"));
  var MainT=T("Terraria.Main");
  using(var w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   // demonTorch from its .cctor value
   w.WriteLine("I "+U((float)Field(MainT,"demonTorch").GetValue(null))+" "+Field(MainT,"demonTorchDir").GetValue(null));
   var glows=MainT.GetMethod("DoUpdate_AnimateTileGlows",F);
   for(int i=1;i<=520;i++){glows.Invoke(null,null);w.WriteLine("G "+i+" "+U((float)Field(MainT,"demonTorch").GetValue(null))+" "+Field(MainT,"demonTorchDir").GetValue(null));}
   // shimmer: one SceneState, a real SceneMetrics and a real Player as PerspectivePlayer
   var ssT=T("Terraria.SceneState");var ss=Activator.CreateInstance(ssT,true);
   var smT=T("Terraria.SceneMetrics");var sm=RuntimeHelpers.GetUninitializedObject(smT);
   var pl=RuntimeHelpers.GetUninitializedObject(T("Terraria.Player"));
   Field(smT,"<PerspectivePlayer>k__BackingField").SetValue(sm,pl);
   var mono=smT.GetProperty("ShimmerMonolithState",F);var monoField=smT.GetFields(F).First(f=>f.Name.Contains("ShimmerMonolithState"));
   var upd=ssT.GetMethod("UpdateShimmer",F);var rng=new Random(20261120);
   Field(MainT,"shimmerAlpha").SetValue(null,0f);Field(MainT,"shimmerDarken").SetValue(null,0f);
   for(int i=1;i<=900;i++){
    // runs of the same inputs so the values actually travel; occasional skipTransitions
    if(i%37==1||i==1){int ms=rng.Next(4)==0?rng.Next(3):0;bool z=rng.Next(3)==0,sh=rng.Next(6)==0,sg=rng.Next(2)==0,ug=rng.Next(2)==0,skip=rng.Next(9)==0;
     monoField.SetValue(sm,ms);Field(smT,"ZoneShimmer").SetValue(sm,z);Field(smT,"UndergroundForShimmering").SetValue(sm,ug);
     Field(pl.GetType(),"shimmerMonolithShader").SetValue(pl,sh);Field(pl.GetType(),"shimmering").SetValue(pl,sg);Field(ssT,"skipTransitions").SetValue(ss,skip);}
    else Field(ssT,"skipTransitions").SetValue(ss,false);
    var inputs=monoField.GetValue(sm)+" "+((bool)Field(smT,"ZoneShimmer").GetValue(sm)?1:0)+" "+((bool)Field(pl.GetType(),"shimmerMonolithShader").GetValue(pl)?1:0)+" "
      +((bool)Field(pl.GetType(),"shimmering").GetValue(pl)?1:0)+" "+((bool)Field(smT,"UndergroundForShimmering").GetValue(sm)?1:0)+" "+((bool)Field(ssT,"skipTransitions").GetValue(ss)?1:0);
    upd.Invoke(ss,new object[]{sm});
    w.WriteLine("S "+i+" "+inputs+" | "+U((float)Field(MainT,"shimmerAlpha").GetValue(null))+" "+U((float)Field(MainT,"shimmerDarken").GetValue(null))+" "+U((float)Field(ssT,"_shimmerBrightenDelay").GetValue(ss)));
   }
   w.WriteLine("Z");}
  Console.WriteLine("captured statics; runtime="+Type.GetType("Mono.Runtime")?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null));
 }
}
