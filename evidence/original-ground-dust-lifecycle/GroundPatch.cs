using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
static class GroundPatch {
 static void Main(string[] args){using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody&&((t.FullName=="Terraria.Dust"&&new[]{"NewDust","UpdateDust","GetAlpha","GetColor","GetVisualScale","GetVisualRotation"}.Contains(m.Name))||(t.FullName=="Terraria.Main"&&new[]{"DrawDust","get_pixelShader"}.Contains(m.Name))||(t.FullName=="Terraria.Graphics.Light.LightingEngine"&&m.Name=="GetColor")||(t.FullName=="Terraria.Graphics.Light.LightMap"&&new[]{"SetSize","Resize","get_Item","set_Item"}.Contains(m.Name))))){using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}
  foreach(var t in module.GetTypes().Where(t=>new[]{"LightingEngine","LightMap"}.Contains(t.Name))){using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+".fields"));foreach(var f in t.Fields)w.WriteLine(f.FullName);foreach(var m in t.Methods)w.WriteLine(m.FullName);}
  var fp=Path.Combine(Path.GetDirectoryName(args[1]),"FNA.dll");using var fna=ModuleDefinition.ReadModule(fp,new ReaderParameters{InMemory=true});
  foreach(var t in fna.GetTypes().Where(t=>new[]{"Effect","EffectTechnique","EffectTechniqueCollection","EffectPass","EffectPassCollection"}.Contains(t.Name))){using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),"fna-"+t.Name+".metadata"));w.WriteLine(t.FullName);foreach(var f in t.Fields)w.WriteLine("FIELD "+f.FullName);foreach(var m in t.Methods.Where(m=>m.HasBody&&(m.Name==".ctor"||m.Name=="Apply"||m.Name.Contains("CurrentTechnique")))){w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}}
  var pass=fna.GetType("Microsoft.Xna.Framework.Graphics.EffectPass");var apply=pass.Methods.Single(m=>m.Name=="Apply"&&m.Parameters.Count==0);
  var counter=new FieldDefinition("ProbeGpuApplyCalls",FieldAttributes.Public|FieldAttributes.Static,fna.TypeSystem.Int32);pass.Fields.Add(counter);
  apply.Body=new MethodBody(apply);var ai=apply.Body.GetILProcessor();ai.Append(Instruction.Create(OpCodes.Ldsfld,counter));ai.Append(Instruction.Create(OpCodes.Ldc_I4_1));ai.Append(Instruction.Create(OpCodes.Add));ai.Append(Instruction.Create(OpCodes.Stsfld,counter));ai.Append(Instruction.Create(OpCodes.Ret));
  using(var destination=new FileStream(args[2],FileMode.CreateNew))fna.Write(destination);
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
