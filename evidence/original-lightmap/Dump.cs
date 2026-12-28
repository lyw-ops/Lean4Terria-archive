using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: Terraria.exe FNA.dll outDir
// Dumps every method (locals + IL + EH) of the LightMap family, FastRandom, FastParallel, and the FNA
// Vector3/Rectangle members they call, with metadata tokens; plus a census of every LightMap caller.
static class Dump{
 static void D(string dir,TypeDefinition t,MethodDefinition md){if(!md.HasBody)return;using var w=new StreamWriter(Path.Combine(dir,t.Name+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il"));w.WriteLine(md.FullName);w.WriteLine("RVA "+md.RVA+" ATTR "+md.Attributes+" IMPL "+md.ImplAttributes);foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in md.Body.Instructions)w.WriteLine(i);foreach(var e in md.Body.ExceptionHandlers)w.WriteLine($"EH {e.HandlerType} {e.CatchType} {e.TryStart?.Offset} {e.TryEnd?.Offset} {e.HandlerStart?.Offset} {e.HandlerEnd?.Offset}");}
 static void Fields(string dir,TypeDefinition t){using var w=new StreamWriter(Path.Combine(dir,t.Name+".fields"));w.WriteLine("TYPE "+t.FullName+" "+t.Attributes+" token "+t.MetadataToken.ToInt32());foreach(var f in t.Fields)w.WriteLine("FIELD "+f.FullName+(f.HasConstant?" = "+f.Constant:""));foreach(var m in t.Methods)w.WriteLine("METHOD "+m.FullName+" token "+m.MetadataToken.ToInt32());foreach(var n in t.NestedTypes){w.WriteLine("NESTED "+n.FullName);foreach(var f in n.Fields)w.WriteLine("  FIELD "+f.FullName);}}
 static void Main(string[] a){var dir=a[2];Directory.CreateDirectory(dir);
  using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});
  string[] whole={"Terraria.Graphics.Light.LightMap","Terraria.Graphics.Light.LightMaskMode","Terraria.Utilities.FastRandom","Terraria.Utilities.FastParallel","Terraria.Graphics.Light.LightingEngine","Terraria.Graphics.Light.TileLightScanner","Terraria.Graphics.Light.LightMode","Terraria.Graphics.Light.ILightingEngine"};
  foreach(var t in m.GetTypes()){bool all=whole.Any(n=>t.FullName==n||t.FullName.StartsWith(n+"/"));if(!all)continue;Fields(dir,t);foreach(var md in t.Methods)D(dir,t,md);}
  using(var c=new StreamWriter(Path.Combine(dir,"census.txt")))foreach(var t in m.GetTypes())foreach(var md in t.Methods.Where(x=>x.HasBody))foreach(var i in md.Body.Instructions){
   if(i.Operand is MethodReference r&&(r.DeclaringType.FullName=="Terraria.Graphics.Light.LightMap"||r.DeclaringType.FullName=="Terraria.Utilities.FastRandom"))c.WriteLine("call "+md.FullName+" "+i);
   if(i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Graphics.Light.LightMap")c.WriteLine("field "+md.FullName+" "+i);}
  using var fna=ModuleDefinition.ReadModule(a[1],new ReaderParameters{InMemory=true});var fdir=Path.Combine(dir,"fna");Directory.CreateDirectory(fdir);
  foreach(var t in fna.GetTypes().Where(t=>t.FullName=="Microsoft.Xna.Framework.Vector3"||t.FullName=="Microsoft.Xna.Framework.Rectangle")){Fields(fdir,t);foreach(var md in t.Methods)D(fdir,t,md);}
 }}
