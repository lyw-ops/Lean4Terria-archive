using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: assembly out.txt Type::Field [...] — lists every method that stores (stsfld/stfld) or loads each field
static class FieldScan{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});using var w=new StreamWriter(a[1]);
 foreach(var t in m.GetTypes())foreach(var md in t.Methods.Where(x=>x.HasBody))foreach(var i in md.Body.Instructions)
  if(i.Operand is FieldReference f)foreach(var sel in a.Skip(2)){var p=sel.Split("::");if(f.DeclaringType.FullName==p[0]&&f.Name==p[1])w.WriteLine(i.OpCode.Name+" "+sel+" in "+md.FullName+" token "+md.MetadataToken.ToInt32());}}}
