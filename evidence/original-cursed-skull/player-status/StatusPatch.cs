using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class StatusPatch {
 static void CloneSlice(ModuleDefinition module,MethodDefinition source,string name,int start,int finish) {
  var result=new MethodDefinition(name,MethodAttributes.Public,module.TypeSystem.Void);
  source.DeclaringType.Methods.Add(result);result.Body.InitLocals=true;result.Body.MaxStackSize=source.Body.MaxStackSize;
  foreach(var local in source.Body.Variables)result.Body.Variables.Add(new VariableDefinition(local.VariableType));
  var original=source.Body.Instructions.Where(i=>start<=i.Offset&&i.Offset<finish).ToArray();
  if(original.Length==0||original[0].Offset!=start)throw new Exception("Unknown native slice");
  var copies=original.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  foreach(var i in original){var d=copies[i];d.OpCode=i.OpCode;d.Operand=i.Operand switch{
    Instruction target=>copies.TryGetValue(target,out var inside)?inside:end,
    Instruction[] targets=>targets.Select(t=>copies.TryGetValue(t,out var inside)?inside:end).ToArray(),
    VariableDefinition local=>result.Body.Variables[local.Index],_=>i.Operand};
   if(i.Operand is Instruction branch&&!copies.ContainsKey(branch)&&branch.Offset!=finish)throw new Exception("External branch "+i);
   result.Body.GetILProcessor().Append(d);
  }result.Body.GetILProcessor().Append(end);
 }
 static void Main(string[] args) {
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters {InMemory=true});
  var player=module.GetType("Terraria.Player");
  using(var writer=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(args[1]),"achievements.txt"),FileMode.CreateNew))){
   foreach(var f in module.GetType("Terraria.Main").Fields.Where(f=>f.Name.ToLower().Contains("achievement")))writer.WriteLine(f.FullName);
   foreach(var type in module.Types.Where(t=>t.FullName.Contains("Achievement")))foreach(var m in type.Methods.Where(m=>m.Name=="HandleMining"||m.Name=="Load"||m.Name=="Initialize")){writer.WriteLine(m.FullName);if(m.HasBody)foreach(var i in m.Body.Instructions)writer.WriteLine(i);}
  }

  using(var writer=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(args[1]),"map-metadata.txt"),FileMode.CreateNew)))
   foreach(var typeName in new[]{"Terraria.Map.MapUpdateQueue","Terraria.Map.WorldMap"}){var type=module.GetType(typeName);foreach(var field in type.Fields)writer.WriteLine(field.FullName);foreach(var m in type.Methods){writer.WriteLine(m.FullName);if(m.HasBody&&(m.Name=="Add"||m.IsConstructor))foreach(var i in m.Body.Instructions)writer.WriteLine(i);}}

  var names=new[]{"Update","UpdateBuffs","ResetEffects","UpdateDead","ItemCheck","ItemCheck_TryStartUse","ItemCheck_CheckCanUse_Inner","QuickGrapple","QuickHeal","QuickMana","QuickBuff","LookForTileInteractions","TileInteractionsUse","TileInteractionsCheck","ItemCheck_UseMiningTools","QuickGrapple_GetItemToUse","get_CanBeTalkedTo","SetTalkNPC","DelBuff"};
  foreach(var m in player.Methods.Where(m=>names.Contains(m.Name))) {
   using var writer=new StreamWriter(new FileStream(Path.Combine(Path.GetDirectoryName(args[1]),m.Name+".il"),FileMode.CreateNew));
   writer.WriteLine(m.FullName);if(m.HasBody)foreach(var i in m.Body.Instructions)writer.WriteLine(i);
  }
  CloneSlice(module,player.Methods.Single(m=>m.Name=="Update"),"ProbeExpireBuffs",0x23d2,0x2406);
  CloneSlice(module,player.Methods.Single(m=>m.Name=="Update"),"ProbeImmuneBuffs",0x3361,0x33a7);
  CloneSlice(module,player.Methods.Single(m=>m.Name=="UpdateDead"),"ProbeDeadBuffs",0x023f,0x027c);
  CloneSlice(module,player.Methods.Single(m=>m.Name=="Update"),"ProbeBeginItem",0x0a54,0x0a7a);
  using var probe=ModuleDefinition.ReadModule(args[2]);
  var record=module.ImportReference(probe.GetType("StatusProbe").Methods.Single(m=>m.Name=="Event"));
  var watched=new[]{"ItemCheck_StartActualUse","ItemCheck_Shoot","ItemCheck_MeleeHitNPCs","ItemCheck_UseMiningTools_ActuallyUseMiningTool","PickTile","ItemCheck_TryStartUse"};
  foreach(var method in player.Methods.Where(m=>watched.Contains(m.Name))) {
   var il=method.Body.GetILProcessor();var head=method.Body.Instructions[0];
   il.InsertBefore(head,Instruction.Create(OpCodes.Ldstr,method.Name));il.InsertBefore(head,Instruction.Create(OpCodes.Call,record));
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
