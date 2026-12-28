using System;using System.IO;using System.Linq;using System.Collections.Generic;using Mono.Cecil;using Mono.Cecil.Cil;
// args: originalExe patchedExeOut fnaIn fnaOut probeDll ilDir
// 1. Dumps the exact CIL of every method this delivery reads (no change to them).
// 2. Writes a census of every writer of Dust.dCount and of the Dust fields.
// 3. Declared recording seams only: Lighting.AddLight(int,int,float,float,float) gets an entry call
//    to the probe (the original body still runs); FNA EffectPass.Apply (GPU restore after DrawDust)
//    becomes a counter. No Dust/Rain/Collision/Main.DrawDust body is modified.
static class WaterDustPatch {
 static readonly (string type,string[] names)[] Wanted={
  ("Terraria.Dust",new[]{"NewDust","dustWater","UpdateDust","GetAlpha","GetColor","GetVisualScale","GetVisualRotation",".ctor"}),
  ("Terraria.Main",new[]{"DrawDust","get_pixelShader"}),
  ("Terraria.Rain",new[]{"Update","NewRain"}),
  ("Terraria.Collision",new[]{"SolidCollision","WetCollision"}),
  ("Terraria.GameContent.ChildSafety",new[]{"DangerousDust",".cctor"}),
  ("Terraria.Graphics.Light.LightingEngine",new[]{"GetColor"}),
  ("Terraria.Lighting",new[]{"GetColor"}),
  ("Terraria.Utilities.UnifiedRandom",new[]{"Next","Sample","InternalSample"}),
 };
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});var dir=args[5];Directory.CreateDirectory(dir);
  foreach(var (tn,names) in Wanted){var t=module.GetType(tn);foreach(var m in t.Methods.Where(m=>m.HasBody&&names.Contains(m.Name))){
   using var w=new StreamWriter(Path.Combine(dir,t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var v in m.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}}
  using(var w=new StreamWriter(Path.Combine(dir,"Dust.fields"))){foreach(var f in module.GetType("Terraria.Dust").Fields)w.WriteLine(f.FullName+(f.HasConstant?" = "+f.Constant:""));}
  using(var w=new StreamWriter(Path.Combine(dir,"census.txt"))){
   foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody))foreach(var i in m.Body.Instructions){
    if(i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Dust"&&f.Name=="dCount"&&(i.OpCode==OpCodes.Stsfld||i.OpCode==OpCodes.Ldsflda))w.WriteLine("dCount-writer "+m.FullName+" "+i);
    if(i.Operand is FieldReference g&&g.DeclaringType.FullName=="Terraria.Main"&&g.Name=="maxDustToDraw"&&i.OpCode==OpCodes.Stsfld)w.WriteLine("maxDustToDraw-writer "+m.FullName+" "+i);
    if(i.Operand is FieldReference h&&h.DeclaringType.FullName=="Terraria.Main"&&h.Name=="NoPooling"&&i.OpCode==OpCodes.Stsfld)w.WriteLine("NoPooling-writer "+m.FullName+" "+i);
    if(i.Operand is MethodReference c&&c.DeclaringType.FullName=="Terraria.Dust"&&c.Name=="dustWater")w.WriteLine("dustWater-caller "+m.FullName+" "+i);
   }}
  using var fna=ModuleDefinition.ReadModule(args[2],new ReaderParameters{InMemory=true});
  var pass=fna.GetType("Microsoft.Xna.Framework.Graphics.EffectPass");var apply=pass.Methods.Single(m=>m.Name=="Apply"&&m.Parameters.Count==0);
  var counter=new FieldDefinition("ProbeGpuApplyCalls",FieldAttributes.Public|FieldAttributes.Static,fna.TypeSystem.Int32);pass.Fields.Add(counter);
  apply.Body=new MethodBody(apply);var ai=apply.Body.GetILProcessor();ai.Append(Instruction.Create(OpCodes.Ldsfld,counter));ai.Append(Instruction.Create(OpCodes.Ldc_I4_1));ai.Append(Instruction.Create(OpCodes.Add));ai.Append(Instruction.Create(OpCodes.Stsfld,counter));ai.Append(Instruction.Create(OpCodes.Ret));
  using(var destination=new FileStream(args[3],FileMode.CreateNew))fna.Write(destination);
  using var probe=ModuleDefinition.ReadModule(args[4]);var hook=module.ImportReference(probe.GetType("WaterDustProbe").Methods.Single(m=>m.Name=="LightEntry"));
  foreach(var addLight in module.GetType("Terraria.Lighting").Methods.Where(m=>m.Name=="AddLight"&&m.Parameters.Count==5&&m.Parameters[0].ParameterType.FullName=="System.Int32").ToArray()){var il=addLight.Body.GetILProcessor();var first=addLight.Body.Instructions[0];foreach(var p in addLight.Parameters)il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg,p));il.InsertBefore(first,Instruction.Create(OpCodes.Call,hook));}
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
