using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class GrabPatch {
 static void Main(string[] args){
  using var game=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  var dir=Path.Combine(Path.GetDirectoryName(args[0]),"il");Directory.CreateDirectory(dir);
  foreach(var type in game.GetTypes())foreach(var method in type.Methods.Where(m=>m.HasBody&&
   type.FullName=="Terraria.Audio.SoundEngine"&&new[]{"PlaySound","get_IsAudioSupported"}.Contains(m.Name)||m.HasBody&&
   type.FullName=="Terraria.Audio.LegacySoundPlayer"&&new[]{"PlaySound","DoesSoundScaleWithAmbientVolume","LoadAll"}.Contains(m.Name)||m.HasBody&&
   type.FullName=="Terraria.Audio.SoundInstanceGarbageCollector"&&new[]{"Track","Update"}.Contains(m.Name))){
   using var w=new StreamWriter(Path.Combine(dir,type.Name+"."+method.Name+"-"+method.MetadataToken.ToInt32()+".il"));w.WriteLine(method.FullName);foreach(var i in method.Body.Instructions)w.WriteLine(i);
  }
  using var probe=ModuleDefinition.ReadModule(args[1]);var hooks=probe.GetType("GrabProbe");
  using var fna=ModuleDefinition.ReadModule(args[2],new ReaderParameters{InMemory=true});
  var inst=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffectInstance");
  inst.Fields.Add(new FieldDefinition("probeID",FieldAttributes.Public,fna.TypeSystem.Int32));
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
  var create=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffect").Methods.Single(m=>m.Name=="CreateInstance");
  create.Body=new MethodBody(create);create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,fna.ImportReference(hooks.Methods.Single(m=>m.Name=="AudioCreate"))));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  using var output=new FileStream(args[3],FileMode.CreateNew);fna.Write(output);
 }
}
