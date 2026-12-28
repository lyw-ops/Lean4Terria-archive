using System;using System.IO;using System.Linq;using Mono.Cecil;
static class PhaseAudit {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);foreach(var t in m.GetTypes())foreach(var method in t.Methods.Where(x=>x.HasBody&&((new[]{"DoUpdateInWorld_Inner","UpdateWorld_WorldGenAndInvasion","UpdateWorld_ServerOrClient"}.Contains(x.Name))||(t.FullName=="Terraria.WorldGen"&&x.Name=="UpdateWorld")||x.Body.Instructions.Any(i=>i.Operand is MethodReference mr&&mr.Name=="UpdateWorld_FloatingText")))){var p=Path.Combine(a[1],t.Name+"."+method.Name+".il");using var w=new StreamWriter(p);w.WriteLine(method.FullName);foreach(var i in method.Body.Instructions)w.WriteLine(i);Console.WriteLine(p);}}
}
