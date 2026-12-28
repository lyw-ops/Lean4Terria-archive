using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class RefillPatch {
 static void Main(string[] args) {
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  var draw=module.GetType("Terraria.Main").Methods.Single(m=>m.Name=="DrawDust");
  if(draw.Body.Instructions.Single(i=>i.Offset==0x0cf4).Operand is not MethodReference shader||shader.Name!="get_pixelShader")throw new Exception("unexpected DrawDust image");
  // Only GPU shader-state restoration is skipped after SpriteBatch.End.
  // Every visibility, color, scale, rotation and SpriteBatch.Draw stays native.
  foreach(var i in draw.Body.Instructions.Where(i=>i.Offset>=0x0cf4&&i.Offset<0x0d0e)){i.OpCode=OpCodes.Nop;i.Operand=null;}
  using var probe=ModuleDefinition.ReadModule(args[2]);
  var lightHook=module.ImportReference(probe.GetType("RefillProbe").Methods.Single(m=>m.Name=="CaptureLight"));
  var addLight=module.GetType("Terraria.Lighting").Methods.Single(m=>m.Name=="AddLight"&&m.Parameters.Count==5&&m.Parameters[0].ParameterType.FullName=="System.Int32");
  var lightIl=addLight.Body.GetILProcessor();var lightEntry=addLight.Body.Instructions[0];
  for(int i=0;i<5;i++)lightIl.InsertBefore(lightEntry,Instruction.Create(OpCodes.Ldarg,addLight.Parameters[i]));
  lightIl.InsertBefore(lightEntry,Instruction.Create(OpCodes.Call,lightHook));
  var colorHook=module.ImportReference(probe.GetType("RefillProbe").Methods.Single(m=>m.Name=="FixtureLight"));
  foreach(var ins in draw.Body.Instructions)if(ins.Operand is MethodReference m&&m.DeclaringType.FullName=="Terraria.Lighting"&&m.Name=="GetColor"&&m.Parameters.Count==2&&m.Parameters[0].ParameterType.FullName=="System.Int32"){ins.OpCode=OpCodes.Call;ins.Operand=colorHook;}
  var soundHook=module.ImportReference(probe.GetType("RefillProbe").Methods.Single(m=>m.Name=="CaptureSound"));
  var sound=module.GetType("Terraria.Audio.SoundEngine").Methods.Single(m=>m.Name=="PlaySound"&&m.Parameters.Count==6&&m.Parameters[0].ParameterType.FullName=="System.Int32");
  var soundIl=sound.Body.GetILProcessor();var soundFirst=sound.Body.Instructions[0];
  soundIl.InsertBefore(soundFirst,Instruction.Create(OpCodes.Ldarg_0));soundIl.InsertBefore(soundFirst,Instruction.Create(OpCodes.Call,soundHook));
  foreach(var type in module.GetTypes())foreach(var m in type.Methods.Where(m=>m.HasBody&&
   ((type.FullName=="Terraria.Player"&&new[]{"UpdateManaRegen"}.Contains(m.Name))||
    (type.FullName=="Terraria.Dust"&&new[]{"NewDust","NewDustDirect","CloneDust","UpdateDust","GetAlpha","GetColor","GetVisualScale","GetVisualRotation"}.Contains(m.Name))||
    (type.FullName=="Terraria.Utils"&&new[]{"Remap","GetLerpValue"}.Contains(m.Name))))) {
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),type.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));
   w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
