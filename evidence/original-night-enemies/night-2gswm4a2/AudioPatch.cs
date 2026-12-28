using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class AudioPatch {
 static void Main(string[] args){
  using var probe=ModuleDefinition.ReadModule(args[0]);var hooks=probe.GetType("NightProbe");
  using var fna=ModuleDefinition.ReadModule(args[1],new ReaderParameters{InMemory=true});
  var inst=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffectInstance");
  inst.Fields.Add(new FieldDefinition("probeID",FieldAttributes.Public,fna.TypeSystem.Int32));
  inst.Fields.Add(new FieldDefinition("probeState",FieldAttributes.Public,inst.Module.TypeSystem.Int32));
  foreach(string prop in new[]{"Volume","Pan","Pitch"}){
   var field=new FieldDefinition("probe"+prop,FieldAttributes.Public,fna.TypeSystem.Single);inst.Fields.Add(field);
   foreach(var m in inst.Methods.Where(m=>m.Name=="get_"+prop||m.Name=="set_"+prop)){
    m.Body=new MethodBody(m);var il=m.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));
    if(m.Name.StartsWith("set_")){il.Append(Instruction.Create(OpCodes.Ldarg_1));il.Append(Instruction.Create(OpCodes.Stfld,field));}
    else il.Append(Instruction.Create(OpCodes.Ldfld,field));il.Append(Instruction.Create(OpCodes.Ret));
   }
  }
  foreach(var m in inst.Methods.Where(m=>new[]{"Play","Stop","Pause","Resume","Dispose"}.Contains(m.Name)&&m.ReturnType.FullName=="System.Void")){
   m.Body=new MethodBody(m);var il=m.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldstr,m.Name.ToLowerInvariant()));il.Append(Instruction.Create(OpCodes.Ldarg_0));il.Append(Instruction.Create(OpCodes.Call,fna.ImportReference(hooks.Methods.Single(h=>h.Name=="VoiceOp"))));il.Append(Instruction.Create(OpCodes.Ret));
  }
  var stateGetter=inst.Methods.Single(m=>m.Name=="get_State");stateGetter.Body=new MethodBody(stateGetter);var sg=stateGetter.Body.GetILProcessor();sg.Append(Instruction.Create(OpCodes.Ldarg_0));sg.Append(Instruction.Create(OpCodes.Ldfld,inst.Fields.Single(f=>f.Name=="probeState")));sg.Append(Instruction.Create(OpCodes.Ret));
  var create=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffect").Methods.Single(m=>m.Name=="CreateInstance");
  create.Body=new MethodBody(create);create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ldarg_0));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,fna.ImportReference(hooks.Methods.Single(m=>m.Name=="AudioCreate"))));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  using var output=new FileStream(args[2],FileMode.CreateNew);fna.Write(output);
 }
}
