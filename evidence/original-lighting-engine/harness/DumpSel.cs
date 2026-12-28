using System;using System.IO;using System.Linq;using Mono.Cecil;
// args: assembly outDir Type::Method [...]  — dumps every overload of each named method
static class DumpSel{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});Directory.CreateDirectory(a[1]);
 foreach(var sel in a.Skip(2)){var p=sel.Split("::");foreach(var t in m.GetTypes().Where(t=>t.FullName==p[0]))foreach(var md in t.Methods.Where(x=>x.Name==p[1]&&x.HasBody)){
  using var w=new StreamWriter(Path.Combine(a[1],Path.GetFileName(a[0])+"."+t.Name+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il"));w.WriteLine(md.FullName);foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in md.Body.Instructions)w.WriteLine(i);}}}}
