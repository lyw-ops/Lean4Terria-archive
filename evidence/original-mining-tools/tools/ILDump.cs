using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
static class ILDump{static void Main(string[] a){var m=ModuleDefinition.ReadModule(a[0]);var outDir=a[1];Directory.CreateDirectory(outDir);
 foreach(var spec in a.Skip(2)){var parts=spec.Split("::");var type=m.GetTypes().FirstOrDefault(t=>t.FullName==parts[0]);if(type==null){Console.WriteLine("missing type "+parts[0]);continue;}
  int n=0;foreach(var me in type.Methods.Where(x=>x.Name==parts[1]&&x.HasBody)){n++;using var w=new StreamWriter(Path.Combine(outDir,type.Name+"."+me.Name+"-"+me.MetadataToken.ToInt32()+".il"));w.WriteLine(me.FullName);
   foreach(var v in me.Body.Variables)w.WriteLine("  .local "+v.Index+" "+v.VariableType.FullName);
   foreach(var h in me.Body.ExceptionHandlers)w.WriteLine("  .try "+h.TryStart.Offset.ToString("x4")+"-"+h.TryEnd?.Offset.ToString("x4")+" "+h.HandlerType+" "+h.HandlerStart.Offset.ToString("x4"));
   foreach(var i in me.Body.Instructions){string op=i.Operand switch{Instruction t=>"IL_"+t.Offset.ToString("x4"),Instruction[] ts=>string.Join(",",ts.Select(t=>"IL_"+t.Offset.ToString("x4"))),null=>"",var o=>o.ToString()};w.WriteLine("  IL_"+i.Offset.ToString("x4")+" "+i.OpCode.Name+" "+op);}}
  if(n==0)Console.WriteLine("missing method "+spec);}}}
