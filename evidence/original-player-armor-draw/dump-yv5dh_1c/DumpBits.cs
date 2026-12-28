using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: assembly outDir Type::Method [...] — every overload; ldc.r4/ldc.r8 operands also printed as raw IEEE bits.
static class DumpBits{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});Directory.CreateDirectory(a[1]);
 foreach(var sel in a.Skip(2)){var p=sel.Split("::");int n=0;if(sel.StartsWith("#writes=")){var fld=sel.Substring(8);foreach(var t in m.GetTypes())foreach(var md in t.Methods.Where(x=>x.HasBody))foreach(var i in md.Body.Instructions)if((i.OpCode==OpCodes.Stfld||i.OpCode==OpCodes.Stsfld)&&i.Operand.ToString().EndsWith(fld))Console.WriteLine("WRITE "+fld+" in "+md.FullName+" token "+md.MetadataToken.ToInt32()+" at "+i.Offset.ToString("x4"));continue;}if(p[1]=="#fields"){foreach(var t in m.GetTypes().Where(t=>t.FullName==p[0]))foreach(var f in t.Fields)Console.WriteLine("FIELD "+f.FullName+(f.IsStatic?" static":"")+(f.HasConstant?" const="+f.Constant:""));continue;}foreach(var t in m.GetTypes().Where(t=>p[0].EndsWith("*")?t.FullName.StartsWith(p[0].TrimEnd('*')):t.FullName==p[0]))foreach(var md in t.Methods.Where(x=>(p[1]=="*"||x.Name==p[1])&&x.HasBody)){n++;
  using var w=new StreamWriter(Path.Combine(a[1],t.FullName.Replace("/","+").Split('.').Last()+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il"));w.WriteLine(md.FullName);w.WriteLine("TOKEN "+md.MetadataToken.ToInt32());
  foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);
  foreach(var i in md.Body.Instructions){var s=i.ToString();
   if(i.OpCode==OpCodes.Ldc_R4)s+=" #f32="+BitConverter.SingleToInt32Bits((float)i.Operand).ToString("X8");
   if(i.OpCode==OpCodes.Ldc_R8)s+=" #f64="+BitConverter.DoubleToInt64Bits((double)i.Operand).ToString("X16");
   w.WriteLine(s);}
  foreach(var h in md.Body.ExceptionHandlers)w.WriteLine("HANDLER "+h.HandlerType+" try "+h.TryStart.Offset+"-"+(h.TryEnd?.Offset)+" handler "+h.HandlerStart.Offset);}
  if(n==0)Console.WriteLine("MISSING "+sel);}}}
