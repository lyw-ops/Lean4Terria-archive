using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: assembly outDir Type[::Method] ... — dumps the named methods (or whole types) of one assembly.
static class Dump2{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});var dir=a[1];Directory.CreateDirectory(dir);
 foreach(var spec in a.Skip(2).Where(x=>x.StartsWith("find:"))){var fld=spec.Substring(5);using var w=new StreamWriter(Path.Combine(dir,"find-"+fld+".txt"));foreach(var t in m.GetTypes())foreach(var md in t.Methods.Where(x=>x.HasBody))foreach(var i in md.Body.Instructions)if((i.OpCode.Code==Code.Stsfld||i.OpCode.Code==Code.Stfld)&&i.Operand is FieldReference fr&&fr.Name==fld)w.WriteLine(md.FullName+" "+i);}
 foreach(var spec in a.Skip(2).Where(x=>!x.StartsWith("find:"))){var p=spec.Split("::");var t=m.GetTypes().First(x=>x.FullName==p[0]);
  foreach(var md in t.Methods.Where(x=>x.HasBody&&(p.Length==1||x.Name==p[1]))){var n=t.Name.Replace('/','_')+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il";using var w=new StreamWriter(Path.Combine(dir,n));w.WriteLine(md.FullName);foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in md.Body.Instructions)w.WriteLine(i);}}
}}
