using System;using System.IO;using System.Linq;using Mono.Cecil;
static class Dump {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);var dir=a[1];foreach(var t in m.GetTypes())foreach(var method in t.Methods.Where(x=>x.HasBody&&((t.FullName=="Terraria.NPC"&&new[]{"StrikeNPC_Inner","StrikeNPC","StrikeNPCNoInteraction","HitEffect","checkDead","BeHurtByOtherNPC","GetHurtByOtherNPCs"}.Contains(x.Name))||(t.FullName=="Terraria.Main"&&new[]{"DamageVar","CalculateDamageNPCsTake"}.Contains(x.Name))))){using var w=new StreamWriter(Path.Combine(dir,t.Name+"."+method.Name+"-"+method.MetadataToken.ToInt32()+".il"));w.WriteLine(method.FullName);foreach(var p in method.Parameters)w.WriteLine("PARAM "+p.Name+" "+p.ParameterType);foreach(var v in method.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in method.Body.Instructions)w.WriteLine(i);}
 Console.WriteLine("dumped original desktop NPC strike callers");}
}
