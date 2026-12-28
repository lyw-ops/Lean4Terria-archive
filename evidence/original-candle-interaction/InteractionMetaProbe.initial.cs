using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Loader;
using System.Text.Json;
static class InteractionMetaProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  var game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));var main=game.GetType("Terraria.Main");
  var fields=game.GetType("Terraria.DataStructures.TileReachCheckSettings").GetFields(F).Select(f=>new{name=f.Name,type=f.FieldType.FullName});
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{sha256=args[1],fields});
 }
}
