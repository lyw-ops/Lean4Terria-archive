using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
static class Observe {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);using var h=ModuleDefinition.ReadModule(a[1]);var probe=h.GetType("WeatherProbe");var before=m.ImportReference(probe.Methods.Single(x=>x.Name=="BeforeCall"));var after=m.ImportReference(probe.Methods.Single(x=>x.Name=="AfterCall"));int count=0;
 foreach(var method in m.GetType("Terraria.Main").Methods.Where(x=>x.HasBody&&new[]{"ProbeWorldTimePhase","UpdateTime_StartNight","UpdateTime_StartDay","HandleMeteorFall","UpdateTime_SpawnTownNPCs"}.Contains(x.Name))){
  var il=method.Body.GetILProcessor();foreach(var call in method.Body.Instructions.Where(i=>i.Operand is MethodReference).ToArray()){
   var callee=(MethodReference)call.Operand;bool chosen=callee.DeclaringType.FullName=="Terraria.NPC"&&new[]{"SpawnOnPlayer","SpawnMechQueen","NewNPC"}.Contains(callee.Name)||callee.DeclaringType.FullName=="Terraria.WorldGen"&&new[]{"dropMeteor","QuickFindHome"}.Contains(callee.Name)||callee.DeclaringType.Name=="AmbienceServer"&&callee.Name=="ForceEntitySpawn"||callee.DeclaringType.FullName=="Terraria.Main"&&new[]{"GetBestiaryProgressReport","StartInvasion","UpdateTimeRate"}.Contains(callee.Name);if(!chosen)continue;count++;
   var first=Instruction.Create(OpCodes.Ldstr,callee.FullName);foreach(var i in method.Body.Instructions){if(i.Operand==call)i.Operand=first;else if(i.Operand is Instruction[] ts)for(int k=0;k<ts.Length;k++)if(ts[k]==call)ts[k]=first;}
   il.InsertBefore(call,first);il.InsertBefore(call,Instruction.Create(OpCodes.Call,before));
   var cursor=call;void Add(Instruction ins){il.InsertAfter(cursor,ins);cursor=ins;}
   Add(Instruction.Create(callee.ReturnType.FullName=="System.Void"?OpCodes.Ldnull:OpCodes.Dup));if(callee.ReturnType.IsValueType&&callee.ReturnType.FullName!="System.Void")Add(Instruction.Create(OpCodes.Box,callee.ReturnType));Add(Instruction.Create(OpCodes.Ldstr,callee.FullName));Add(Instruction.Create(OpCodes.Call,after));
  }
  foreach(var i in method.Body.Instructions)if(i.OpCode.OperandType==OperandType.ShortInlineBrTarget)i.OpCode=typeof(OpCodes).GetFields().Select(f=>f.GetValue(null)).OfType<OpCode>().Single(op=>op.Name==i.OpCode.Name.Substring(0,i.OpCode.Name.Length-2));
 }
 m.Write(a[2]);Console.WriteLine("added read-only caller-boundary observers: "+count+"; actual callees unchanged");
 }
}
