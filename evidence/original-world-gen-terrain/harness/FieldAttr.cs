using System;using System.Linq;using Mono.Cecil;
static class FieldAttr{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});
 foreach(var sel in a.Skip(2)){var p=sel.Split("::");var t=m.GetTypes().First(x=>x.FullName==p[0]);var f=t.Fields.First(x=>x.Name==p[1]);System.IO.File.AppendAllText(a[1],sel+" "+f.Attributes+" initonly="+f.IsInitOnly+"\n");}}}
