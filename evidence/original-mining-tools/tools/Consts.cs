using System;using System.Linq;using Mono.Cecil;
static class Consts{static void Main(string[] a){var m=ModuleDefinition.ReadModule(a[0]);foreach(var spec in a.Skip(1)){var p=spec.Split("::");var t=m.GetTypes().First(x=>x.FullName==p[0]);var f=t.Fields.First(x=>x.Name==p[1]);Console.WriteLine(spec+" = "+f.Constant);}}}
