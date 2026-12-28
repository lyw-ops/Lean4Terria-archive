using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
static class InteractionMetaPatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody)){
   bool own=(t.FullName=="Terraria.Player"&&new[]{"LookForTileInteractions","TileInteractionsCheck","TileInteractionsCheckLongDistance","TileInteractionsMouseOver","TileInteractionsUse","IsInTileInteractionRange","GamepadEnableGrappleCooldown","ItemCheck_ManageRightClickFeatures","dropItemCheck","Update"}.Contains(m.Name))||t.FullName=="Terraria.DataStructures.TileReachCheckSettings"||t.FullName=="Terraria.GameContent.UI.WiresUI"||m.Name=="get_UsingGamepad";
   bool fields=m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&
    (new[]{"releaseUseTile","tileInteractionHappened","tileInteractAttempted"}.Contains(f.Name)||
      ((i.OpCode.Code==Mono.Cecil.Cil.Code.Stfld||i.OpCode.Code==Mono.Cecil.Cil.Code.Stsfld)&&new[]{"cursorItemIconEnabled","cursorItemIconID","noThrow"}.Contains(f.Name))));
   if(t.FullName=="Terraria.GameInput.TriggersSet"&&(m.Name=="CopyInto"||m.Name=="ShouldLockTileUsage"))fields=true;
   if(m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.Name=="MouseOversClear"))fields=true;
   if(!own&&!fields)continue;
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  var main=module.GetType("Terraria.Main");var sound=new FieldDefinition("ProbeCandleUseSoundCalls",FieldAttributes.Public|FieldAttributes.Static,module.TypeSystem.Int32);main.Fields.Add(sound);
  var use=module.GetType("Terraria.Player").Methods.Single(m=>m.Name=="TileInteractionsUse");
  foreach(var call in use.Body.Instructions.Where(i=>i.Operand is MethodReference r&&r.DeclaringType.FullName=="Terraria.Audio.SoundEngine"&&r.Name=="PlaySound").ToArray()){
   var il=use.Body.GetILProcessor();foreach(var i in new[]{Mono.Cecil.Cil.Instruction.Create(Mono.Cecil.Cil.OpCodes.Ldsfld,sound),Mono.Cecil.Cil.Instruction.Create(Mono.Cecil.Cil.OpCodes.Ldc_I4_1),Mono.Cecil.Cil.Instruction.Create(Mono.Cecil.Cil.OpCodes.Add),Mono.Cecil.Cil.Instruction.Create(Mono.Cecil.Cil.OpCodes.Stsfld,sound)})il.InsertBefore(call,i);
  }
  foreach(var i in use.Body.Instructions)i.OpCode=i.OpCode.Code switch{Mono.Cecil.Cil.Code.Br_S=>Mono.Cecil.Cil.OpCodes.Br,Mono.Cecil.Cil.Code.Brfalse_S=>Mono.Cecil.Cil.OpCodes.Brfalse,Mono.Cecil.Cil.Code.Brtrue_S=>Mono.Cecil.Cil.OpCodes.Brtrue,Mono.Cecil.Cil.Code.Beq_S=>Mono.Cecil.Cil.OpCodes.Beq,Mono.Cecil.Cil.Code.Bne_Un_S=>Mono.Cecil.Cil.OpCodes.Bne_Un,Mono.Cecil.Cil.Code.Ble_S=>Mono.Cecil.Cil.OpCodes.Ble,Mono.Cecil.Cil.Code.Ble_Un_S=>Mono.Cecil.Cil.OpCodes.Ble_Un,Mono.Cecil.Cil.Code.Bge_S=>Mono.Cecil.Cil.OpCodes.Bge,Mono.Cecil.Cil.Code.Bge_Un_S=>Mono.Cecil.Cil.OpCodes.Bge_Un,Mono.Cecil.Cil.Code.Blt_S=>Mono.Cecil.Cil.OpCodes.Blt,Mono.Cecil.Cil.Code.Blt_Un_S=>Mono.Cecil.Cil.OpCodes.Blt_Un,Mono.Cecil.Cil.Code.Bgt_S=>Mono.Cecil.Cil.OpCodes.Bgt,Mono.Cecil.Cil.Code.Bgt_Un_S=>Mono.Cecil.Cil.OpCodes.Bgt_Un,_=>i.OpCode};
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
