using System;using System.IO;using System.Linq;using System.Collections.Generic;using Mono.Cecil;using Mono.Cecil.Cil;
// main B (args "m:Type::Method" also list callers and dump that method): list every IL instruction that reads/writes the given fields (Type::field) and dump the full IL of each
// method that WRITES one. Read-only on a physical copy of Terraria.exe.  FieldScan EXE OUTDIR Type::field...
static class FieldScan {
 static IEnumerable<TypeDefinition> All(IEnumerable<TypeDefinition> ts){foreach(var t in ts){yield return t;foreach(var n in All(t.NestedTypes))yield return n;}}
 static void Main(string[] a){
  var m=ModuleDefinition.ReadModule(a[0]);var outDir=a[1];Directory.CreateDirectory(outDir);var want=new HashSet<string>(a.Skip(2));
  var refs=new List<string>();var writers=new HashSet<MethodDefinition>();
  foreach(var t in All(m.Types))foreach(var md in t.Methods){if(!md.HasBody)continue;
   if(want.Contains("m:"+md.DeclaringType.FullName+"::"+md.Name))writers.Add(md);
   foreach(var ins in md.Body.Instructions){var mr=ins.Operand as MethodReference;if(mr!=null&&want.Contains("m:"+mr.DeclaringType.FullName+"::"+mr.Name))
     refs.Add(md.DeclaringType.FullName+"::"+md.Name+" token "+md.MetadataToken.ToUInt32()+" IL_"+ins.Offset.ToString("x4")+" "+ins.OpCode.Name+" "+mr.FullName);
    var f=ins.Operand as FieldReference;if(f==null)continue;var key=f.DeclaringType.FullName+"::"+f.Name;if(!want.Contains(key))continue;
    refs.Add(md.DeclaringType.FullName+"::"+md.Name+" token "+md.MetadataToken.ToUInt32()+" IL_"+ins.Offset.ToString("x4")+" "+ins.OpCode.Name+" "+key);
    if(ins.OpCode.Code==Code.Stsfld||ins.OpCode.Code==Code.Stfld||ins.OpCode.Code==Code.Ldsflda||ins.OpCode.Code==Code.Ldflda)writers.Add(md);}}
  File.WriteAllLines(Path.Combine(outDir,"refs.txt"),refs);
  foreach(var md in writers){var name=(md.DeclaringType.FullName+"."+md.Name+"-"+md.MetadataToken.ToUInt32()).Replace("/","+").Replace("<","_").Replace(">","_");
   File.WriteAllLines(Path.Combine(outDir,name+".il"),new[]{md.FullName}.Concat(md.Body.Instructions.Select(i=>i.ToString())));}
  Console.WriteLine(refs.Count+" refs, "+writers.Count+" writer methods");
 }
}
