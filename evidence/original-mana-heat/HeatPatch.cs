using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class HeatPatch {
 static void Main(string[] args) {
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  var player=module.GetType("Terraria.Player");var source=player.Methods.Single(m=>m.Name=="Update"&&m.Parameters.Count==1);
  if(source.Body.Instructions.Single(i=>i.Offset==0x0747).Operand is not FieldReference heat||heat.Name!="manaHeat")throw new Exception("unexpected Update image");
  var result=new MethodDefinition("ProbeManaHeatVisuals",MethodAttributes.Public,module.TypeSystem.Void);
  result.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));player.Methods.Add(result);
  result.Body.InitLocals=true;result.Body.MaxStackSize=source.Body.MaxStackSize;
  foreach(var v in source.Body.Variables)result.Body.Variables.Add(new VariableDefinition(v.VariableType));
  var input=source.Body.Instructions.Where(i=>i.Offset>=0x0746&&i.Offset<0x0904).ToArray();
  var copies=input.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  foreach(var i in input) {
   var d=copies[i];d.OpCode=i.OpCode;
   d.Operand=i.Operand switch {
    Instruction target=>copies.TryGetValue(target,out var inside)?inside:target.Offset==0x0904?end:throw new Exception("external branch "+target),
    VariableDefinition v=>result.Body.Variables[v.Index],
    _=>i.Operand};
   result.Body.GetILProcessor().Append(d);
  }
  result.Body.GetILProcessor().Append(end);
  var draw=module.GetType("Terraria.Main").Methods.Single(m=>m.Name=="DrawDust");
  if(draw.Body.Instructions.Single(i=>i.Offset==0x0cf4).Operand is not MethodReference shader||shader.Name!="get_pixelShader")throw new Exception("unexpected DrawDust image");
  // Only GPU shader-state restoration is skipped after SpriteBatch.End.
  // Every visibility, color, scale, rotation and SpriteBatch.Draw stays native.
  foreach(var i in draw.Body.Instructions.Where(i=>i.Offset>=0x0cf4&&i.Offset<0x0d0e)){i.OpCode=OpCodes.Nop;i.Operand=null;}
  using var probe=ModuleDefinition.ReadModule(args[2]);
  var lightHook=module.ImportReference(probe.GetType("HeatProbe").Methods.Single(m=>m.Name=="CaptureLight"));
  var addLight=module.GetType("Terraria.Lighting").Methods.Single(m=>m.Name=="AddLight"&&m.Parameters.Count==5&&m.Parameters[0].ParameterType.FullName=="System.Int32");
  var lightIl=addLight.Body.GetILProcessor();var lightEntry=addLight.Body.Instructions[0];
  for(int i=0;i<5;i++)lightIl.InsertBefore(lightEntry,Instruction.Create(OpCodes.Ldarg,addLight.Parameters[i]));
  lightIl.InsertBefore(lightEntry,Instruction.Create(OpCodes.Call,lightHook));
  foreach(var type in module.GetTypes())foreach(var m in type.Methods.Where(m=>m.HasBody&&
   ((type.FullName=="Terraria.Player"&&new[]{"TryApplyManaHeat","ResetEffects","UpdateBuffs","AddBuff","DelBuff"}.Contains(m.Name))||
    (type.FullName=="Terraria.Dust"&&new[]{"NewDust","NewDustDirect","CloneDust","UpdateDust","GetAlpha","GetColor","GetVisualScale","GetVisualRotation"}.Contains(m.Name))||
    (type.FullName=="Terraria.Utils"&&new[]{"Remap","GetLerpValue"}.Contains(m.Name))))) {
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),type.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));
   w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
