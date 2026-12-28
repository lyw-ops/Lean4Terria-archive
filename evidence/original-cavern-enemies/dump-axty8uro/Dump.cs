using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: exe outDir. Dumps every method body of Terraria.NPC, Terraria.Collision, Terraria.GameContent.ItemDropRules.*,
// Terraria.GameContent.Bestiary.* is skipped. Plus a field list per dumped type.
static class Dump{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});var dir=a[1];Directory.CreateDirectory(dir);
 void D(TypeDefinition t,MethodDefinition md){var n=t.Name.Replace('/','_')+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il";using var w=new StreamWriter(Path.Combine(dir,n));w.WriteLine(md.FullName);foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in md.Body.Instructions)w.WriteLine(i);}
 foreach(var t in m.GetTypes()){
  bool all=t.FullName=="Terraria.NPC"||t.FullName=="Terraria.Collision"||t.FullName.StartsWith("Terraria.GameContent.ItemDropRules")||t.FullName=="Terraria.Dust"||t.FullName=="Terraria.Gore"||t.FullName=="Terraria.CombatText"||t.FullName=="Terraria.Item"||t.FullName=="Terraria.Main";
  if(!all)continue;
  foreach(var md in t.Methods.Where(x=>x.HasBody))D(t,md);
  using var w=new StreamWriter(Path.Combine(dir,t.Name+".fields"));foreach(var f in t.Fields)w.WriteLine(f.FullName);}
}}
