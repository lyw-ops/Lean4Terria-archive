using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using System.Collections.Generic;
// Recording seams for the wiring capture. Every hook only reads state and appends an event;
// no vanilla instruction is removed. args: vanilla.exe patched.exe MiningProbe.dll vanilla-FNA.dll recording-FNA.dll
static class WiringPatch {
 static ModuleDefinition module; static TypeDefinition hooks;
 static MethodReference Hook(string n)=>module.ImportReference(hooks.Methods.Single(m=>m.Name==n));
 static HashSet<MethodDefinition> touched=new();
 static void Long(MethodDefinition m){if(!touched.Add(m))return;foreach(var i in m.Body.Instructions)i.OpCode=i.OpCode.Code switch{
  Code.Br_S=>OpCodes.Br,Code.Brfalse_S=>OpCodes.Brfalse,Code.Brtrue_S=>OpCodes.Brtrue,Code.Beq_S=>OpCodes.Beq,Code.Bge_S=>OpCodes.Bge,Code.Bgt_S=>OpCodes.Bgt,Code.Ble_S=>OpCodes.Ble,Code.Blt_S=>OpCodes.Blt,
  Code.Bne_Un_S=>OpCodes.Bne_Un,Code.Bge_Un_S=>OpCodes.Bge_Un,Code.Bgt_Un_S=>OpCodes.Bgt_Un,Code.Ble_Un_S=>OpCodes.Ble_Un,Code.Blt_Un_S=>OpCodes.Blt_Un,Code.Leave_S=>OpCodes.Leave,_=>i.OpCode};}
 static void Enter(MethodDefinition method,string name,bool withThis=false){Long(method);var il=method.Body.GetILProcessor();var first=method.Body.Instructions[0];
  if(withThis)il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg_0));
  foreach(var p in method.Parameters.Where(p=>!p.ParameterType.IsByReference))il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg,p));il.InsertBefore(first,Instruction.Create(OpCodes.Call,Hook(name)));}
 // Insert a hook before every ret and retarget branches that jumped to that ret.
 static void Exit(MethodDefinition method,string name,bool passReturn){Long(method);var il=method.Body.GetILProcessor();
  foreach(var ret in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   Instruction head;if(passReturn){head=Instruction.Create(OpCodes.Dup);il.InsertBefore(ret,head);il.InsertBefore(ret,Instruction.Create(OpCodes.Call,Hook(name)));}
   else{head=Instruction.Create(OpCodes.Call,Hook(name));il.InsertBefore(ret,head);}
   foreach(var i in method.Body.Instructions){if(i.Operand==ret&&i!=head)i.Operand=head;else if(i.Operand is Instruction[] t)for(int k=0;k<t.Length;k++)if(t[k]==ret)t[k]=head;}
   foreach(var h in method.Body.ExceptionHandlers){if(h.HandlerEnd==ret)h.HandlerEnd=head;if(h.TryEnd==ret)h.TryEnd=head;}
  }}
 static MethodDefinition One(string type,string name,Func<MethodDefinition,bool> pick=null)=>module.GetType(type).Methods.Single(m=>m.Name==name&&(pick==null||pick(m)));
 static void Main(string[] args){ // args: vanilla.exe patched.exe WiringProbe.dll vanilla-FNA.dll recording-FNA.dll
  module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  using var probe=ModuleDefinition.ReadModule(args[2]);hooks=probe.GetType("WiringProbe");
  var wiring="Terraria.Wiring";
  Enter(One(wiring,"HitSwitch"),"HitSwitchEntry");
  Enter(One(wiring,"TripWire"),"TripWireEntry");
  Enter(One(wiring,"HitWire"),"HitWireEntry");
  Enter(One(wiring,"HitWireSingle"),"VisitEntry");
  Enter(One(wiring,"ActuateForced"),"ActuateForcedEntry");
  Enter(One(wiring,"Actuate"),"ActuateEntry");
  Enter(One(wiring,"ReActive"),"ReActiveEntry");
  Enter(One(wiring,"DeActive"),"DeActiveEntry");
  Enter(One(wiring,"SkipWire",m=>m.Parameters.Count==2),"SkipEntry");
  Enter(One("Terraria.WorldGen","SquareTileFrame"),"SquareEntry");
  Enter(One("Terraria.WorldGen","TileFrame"),"TileFrameEntry");
  Enter(One("Terraria.WorldGen","KillTile"),"KillEntry");
  Enter(One("Terraria.Liquid","AddWater"),"AddWaterEntry");
  var se="Terraria.Audio.SoundEngine";
  var sound=One(se,"PlaySound",m=>m.Parameters.Count==6&&m.Parameters[0].ParameterType.FullName=="System.Int32");Enter(sound,"SoundEntry");Exit(sound,"SoundReturned",true);
  using(var output=new FileStream(args[1],FileMode.CreateNew))module.Write(output);
  // Recording-only audio seam (as in original-tile-hit-effects): instances keep volume/pan/pitch in fields; playback is a no-op.
  using var fna=ModuleDefinition.ReadModule(args[3],new ReaderParameters{InMemory=true});
  var inst=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffectInstance");
  foreach(string prop in new[]{"Volume","Pan","Pitch"}){
   var field=new FieldDefinition("probe"+prop,FieldAttributes.Public,fna.TypeSystem.Single);inst.Fields.Add(field);
   foreach(var m in inst.Methods.Where(m=>m.Name=="get_"+prop||m.Name=="set_"+prop)){
    m.Body=new MethodBody(m);var il=m.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));
    if(m.Name.StartsWith("set_")){il.Append(Instruction.Create(OpCodes.Ldarg_1));il.Append(Instruction.Create(OpCodes.Stfld,field));}
    else il.Append(Instruction.Create(OpCodes.Ldfld,field));il.Append(Instruction.Create(OpCodes.Ret));}}
  foreach(var m in inst.Methods.Where(m=>new[]{"Play","Stop","Pause","Resume","Dispose"}.Contains(m.Name)&&m.ReturnType.FullName=="System.Void")){m.Body=new MethodBody(m);m.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));}
  // the previous instance is treated as finished between presses (State == Stopped = 2)
  var state=inst.Methods.Single(m=>m.Name=="get_State");state.Body=new MethodBody(state);state.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ldc_I4_2));state.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  var create=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffect").Methods.Single(m=>m.Name=="CreateInstance");
  create.Body=new MethodBody(create);create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,fna.ImportReference(hooks.Methods.Single(m=>m.Name=="AudioCreate"))));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
  using var audio=new FileStream(args[4],FileMode.CreateNew);fna.Write(audio);
  // IL listing of the patched methods for the record.
  var dir=Path.Combine(Path.GetDirectoryName(args[1]),"patched-il");Directory.CreateDirectory(dir);
  foreach(var m in new[]{sound}){using var w=new StreamWriter(Path.Combine(dir,m.DeclaringType.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}
 }
}
