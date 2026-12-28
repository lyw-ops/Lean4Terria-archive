using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: assembly out.txt TypeFullName[::Method] ... — every ldc.r4/ldc.r8/ldc.i8 operand with exact bits.
static class Consts{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});using var w=new StreamWriter(a[1]);
 foreach(var sel in a.Skip(2)){var p=sel.Split("::");foreach(var t in m.GetTypes().Where(t=>t.FullName==p[0]))foreach(var md in t.Methods.Where(x=>x.HasBody&&(p.Length==1||x.Name==p[1])))foreach(var i in md.Body.Instructions){
  if(i.OpCode==OpCodes.Ldc_R4)w.WriteLine($"{md.FullName} IL_{i.Offset:x4} r4 {(float)i.Operand:R} 0x{BitConverter.SingleToUInt32Bits((float)i.Operand):X8}");
  if(i.OpCode==OpCodes.Ldc_R8)w.WriteLine($"{md.FullName} IL_{i.Offset:x4} r8 {(double)i.Operand:R} 0x{BitConverter.DoubleToUInt64Bits((double)i.Operand):X16}");
  if(i.OpCode==OpCodes.Ldc_I8)w.WriteLine($"{md.FullName} IL_{i.Offset:x4} i8 {(long)i.Operand}");}}}}
