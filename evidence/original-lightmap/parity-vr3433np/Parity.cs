using System;using System.IO;using System.Linq;using System.Security.Cryptography;using System.Text;using Mono.Cecil;
// args: desktop.exe server.exe out.txt — per-method body hash (locals+IL+EH) for the transcribed types, both executables.
static class Parity{
 static string Body(MethodDefinition m)=>!m.HasBody?"NO_BODY":string.Join("\n",m.Body.Variables.Select(v=>"VAR "+v.VariableType.FullName).Concat(m.Body.Instructions.Select(i=>i.ToString())).Concat(m.Body.ExceptionHandlers.Select(e=>$"EH {e.HandlerType} {e.TryStart?.Offset} {e.HandlerStart?.Offset}")));
 static string H(string s)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
 static void Main(string[] a){string[] types={"Terraria.Graphics.Light.LightMap","Terraria.Utilities.FastRandom","Terraria.Graphics.Light.LightingEngine","Terraria.Graphics.Light.LightMaskMode"};
  using var d=ModuleDefinition.ReadModule(a[0]);using var s=ModuleDefinition.ReadModule(a[1]);using var w=new StreamWriter(a[2]);
  foreach(var tn in types){var dt=d.GetType(tn);var st=s.GetType(tn);foreach(var m in dt.Methods){var sm=st?.Methods.FirstOrDefault(x=>x.FullName==m.FullName);
   w.WriteLine($"{(sm!=null&&Body(sm)==Body(m)?"SAME":"DIFF")} desktop-token {m.MetadataToken.ToInt32()} server-token {sm?.MetadataToken.ToInt32()} {H(Body(m))} {m.FullName}");}}
  foreach(var tn in new[]{"Terraria.Lighting"}){var dt=d.GetType(tn);var st=s.GetType(tn);foreach(var m in dt.Methods.Where(x=>x.Name=="GetColor")){var sm=st?.Methods.FirstOrDefault(x=>x.FullName==m.FullName);w.WriteLine($"{(sm!=null&&Body(sm)==Body(m)?"SAME":"DIFF")} desktop-token {m.MetadataToken.ToInt32()} server-token {sm?.MetadataToken.ToInt32()} {H(Body(m))} {m.FullName}");}}}}
