using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
static class Observe {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);using var h=ModuleDefinition.ReadModule(a[1]);var probe=h.GetType("WeatherProbe");var before=m.ImportReference(probe.Methods.Single(x=>x.Name=="BeforeCall"));var after=m.ImportReference(probe.Methods.Single(x=>x.Name=="AfterCall"));int count=0;
 foreach(var type in m.GetTypes())foreach(var method in type.Methods.Where(x=>x.HasBody)){
  bool chosen=type.FullName=="Terraria.NPC"&&new[]{"SpawnOnPlayer","SpawnMechQueen","NewNPC"}.Contains(method.Name)||type.FullName=="Terraria.WorldGen"&&new[]{"dropMeteor","QuickFindHome"}.Contains(method.Name)||type.Name=="AmbienceServer"&&method.Name=="ForceEntitySpawn"||type.FullName=="Terraria.Main"&&new[]{"GetBestiaryProgressReport","StartInvasion","UpdateTimeRate"}.Contains(method.Name);
  if(!chosen)continue;count++;var il=method.Body.GetILProcessor();var first=method.Body.Instructions[0];il.InsertBefore(first,Instruction.Create(OpCodes.Ldstr,method.FullName));il.InsertBefore(first,Instruction.Create(OpCodes.Call,before));
  foreach(var ret in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   var start=Instruction.Create(method.ReturnType.FullName=="System.Void"?OpCodes.Ldnull:OpCodes.Dup);foreach(var i in method.Body.Instructions){if(i.Operand==ret)i.Operand=start;else if(i.Operand is Instruction[] ts)for(int k=0;k<ts.Length;k++)if(ts[k]==ret)ts[k]=start;}
   il.InsertBefore(ret,start);if(method.ReturnType.IsValueType&&method.ReturnType.FullName!="System.Void")il.InsertBefore(ret,Instruction.Create(OpCodes.Box,method.ReturnType));il.InsertBefore(ret,Instruction.Create(OpCodes.Ldstr,method.FullName));il.InsertBefore(ret,Instruction.Create(OpCodes.Call,after));
  }
  foreach(var i in method.Body.Instructions)if(i.OpCode.OperandType==OperandType.ShortInlineBrTarget)i.OpCode=typeof(OpCodes).GetFields().Select(f=>f.GetValue(null)).OfType<OpCode>().Single(op=>op.Name==i.OpCode.Name.Substring(0,i.OpCode.Name.Length-2));
 }
 m.Write(a[2]);Console.WriteLine("added read-only callee entry/return observers: "+count);
 }
}
