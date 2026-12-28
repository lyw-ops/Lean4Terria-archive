using System;using System.IO;using System.Linq;using System.Collections.Generic;using Mono.Cecil;using Mono.Cecil.Cil;
static class PhaseSlice {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);var main=m.GetType("Terraria.Main");var source=main.Methods.Single(x=>x.Name=="UpdateTime");
 var selected=source.Body.Instructions.Where(i=>i.Offset>=0x758).ToArray();if(selected[0].OpCode!=OpCodes.Call||!((MethodReference)selected[0].Operand).Name.Contains("ShouldNormalEvents"))throw new Exception("source offset contract changed");
 var target=new MethodDefinition("ProbeWorldTimePhase",MethodAttributes.Public|MethodAttributes.Static,m.TypeSystem.Void);target.Parameters.Add(new ParameterDefinition("entryTime",ParameterAttributes.None,m.TypeSystem.Double));target.Body.InitLocals=true;foreach(var v in source.Body.Variables)target.Body.Variables.Add(new VariableDefinition(v.VariableType));
 var il=target.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));il.Append(Instruction.Create(OpCodes.Stloc,target.Body.Variables[1]));
 var map=selected.ToDictionary(i=>i,i=>Instruction.Create(OpCodes.Nop));foreach(var old in selected){var n=map[old];n.OpCode=old.OpCode;n.Operand=old.Operand;if(n.Operand is VariableDefinition v)n.Operand=target.Body.Variables[v.Index];if(n.Operand is Instruction t)n.Operand=map[t];if(n.Operand is Instruction[] ts)n.Operand=ts.Select(t=>map[t]).ToArray();il.Append(n);}
 main.Methods.Add(target);m.Write(a[1]);Console.WriteLine("copied exact UpdateTime IL0758..end; only local1 initialized from declared entryTime parameter; original methods unchanged");
 }
}
