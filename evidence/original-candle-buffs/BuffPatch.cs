using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class BuffPatch {
 static void InventorySlice(ModuleDefinition module,MethodDefinition source){
  var result=new MethodDefinition("ProbeInventoryBuffs",MethodAttributes.Public,module.TypeSystem.Void);source.DeclaringType.Methods.Add(result);
  result.Body.InitLocals=true;result.Body.MaxStackSize=source.Body.MaxStackSize;
  foreach(var v in source.Body.Variables)result.Body.Variables.Add(new VariableDefinition(v.VariableType));
  var input=source.Body.Instructions.Where(i=>(i.Offset>=0x067c&&i.Offset<0x06d7)||(i.Offset>=0x0760&&i.Offset<0x076b)||(i.Offset>=0x07bb&&i.Offset<0x07c9)||(i.Offset>=0x0c39&&i.Offset<0x0e08)).ToArray();
  var copies=input.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  Instruction Target(Instruction target){if(copies.TryGetValue(target,out var inside))return inside;if(target.Offset==0x06d7)return copies[input.Single(i=>i.Offset==0x0760)];if(target.Offset==0x1648||target.Offset==0x0e0d)return end;throw new Exception("External inventory branch "+target);}
  foreach(var i in input){var d=copies[i];d.OpCode=i.OpCode;d.Operand=i.Operand switch{Instruction target=>Target(target),VariableDefinition v=>result.Body.Variables[v.Index],_=>i.Operand};result.Body.GetILProcessor().Append(d);}result.Body.GetILProcessor().Append(end);
 }
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});var main=module.GetType("Terraria.Main");
  foreach(var m in main.Methods.Where(m=>m.Name.Contains("Buff")||m.Name=="DrawInventory"||m.Name=="MouseTextInner"||m.Name=="get_ThickMouse"||m.Name=="MouseTextHackZoom")){
   using var writer=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(args[1]),m.Name+"-"+m.MetadataToken.ToInt32()+".il"),FileMode.CreateNew));writer.WriteLine(m.FullName);if(m.HasBody)foreach(var i in m.Body.Instructions)writer.WriteLine(i);
  }
  foreach(var type in module.GetTypes())foreach(var m in type.Methods.Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.Name=="DrawInterface_Resources_Buffs"))){
   using var writer=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(args[1]),"buff-layer-caller-"+m.MetadataToken.ToInt32()+".il"),FileMode.CreateNew));writer.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)writer.WriteLine(i);
  }
  InventorySlice(module,main.Methods.Single(m=>m.Name=="DrawInventory"));
  using var probe=ModuleDefinition.ReadModule(args[2]);var hook=module.ImportReference(probe.GetType("BuffProbe").Methods.Single(m=>m.Name=="CaptureText"));
  var shadowHook=module.ImportReference(probe.GetType("BuffProbe").Methods.Single(m=>m.Name=="CaptureShadow"));
  var vectorHook=module.ImportReference(probe.GetType("BuffProbe").Methods.Single(m=>m.Name=="CaptureTextVector"));
  foreach(var m in module.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody))foreach(var i in m.Body.Instructions)
   if(i.Operand is MethodReference r&&r.DeclaringType.FullName=="ReLogic.Graphics.DynamicSpriteFontExtensionMethods"&&r.Name=="DrawString"&&r.Parameters.Count==12&&r.Parameters[2].ParameterType.FullName=="System.String"){i.OpCode=OpCodes.Call;i.Operand=hook;}
   else if(i.Operand is MethodReference rr&&rr.DeclaringType.FullName=="ReLogic.Graphics.DynamicSpriteFont"&&rr.Name=="DrawString"&&rr.Parameters.Count==11&&rr.Parameters[1].ParameterType.FullName=="System.String"){i.OpCode=OpCodes.Call;i.Operand=vectorHook;}
   else if(i.Operand is MethodReference shadow&&shadow.DeclaringType.FullName=="Terraria.UI.Chat.ChatManager"&&shadow.Name=="DrawColorCodedStringWithShadow"&&shadow.Parameters.Count==10){i.OpCode=OpCodes.Call;i.Operand=shadowHook;}
  var soundHook=module.ImportReference(probe.GetType("BuffProbe").Methods.Single(m=>m.Name=="CaptureSound"));
  foreach(var i in main.Methods.Single(m=>m.Name=="TryRemovingBuff").Body.Instructions)
   if(i.Operand is MethodReference r&&r.DeclaringType.FullName=="Terraria.Audio.SoundEngine"&&r.Name=="PlaySound"&&r.Parameters.Count==6){i.OpCode=OpCodes.Call;i.Operand=soundHook;}
  var remove=module.GetType("Terraria.Player").Methods.Single(m=>m.Name=="DelBuff");var il=remove.Body.GetILProcessor();var first=remove.Body.Instructions[0];
  il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg_1));il.InsertBefore(first,Instruction.Create(OpCodes.Call,module.ImportReference(probe.GetType("BuffProbe").Methods.Single(m=>m.Name=="CaptureRemoval"))));
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
