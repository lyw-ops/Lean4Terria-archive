using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class RemovalPatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  using var probe=ModuleDefinition.ReadModule(args[2]);var hooks=probe.GetType("RemovalProbe");
  MethodReference Hook(string n)=>module.ImportReference(hooks.Methods.Single(m=>m.Name==n));
  void Enter(MethodDefinition method,string name){var il=method.Body.GetILProcessor();var first=method.Body.Instructions[0];foreach(var p in method.Parameters)il.InsertBefore(first,Instruction.Create(OpCodes.Ldarg,p));il.InsertBefore(first,Instruction.Create(OpCodes.Call,Hook(name)));}
  var wg=module.GetType("Terraria.WorldGen");Enter(wg.Methods.Single(m=>m.Name=="KillTile"),"KillEntry");
  var dust=module.GetType("Terraria.Dust").Methods.Single(m=>m.Name=="NewDust"&&m.Parameters.Count==9);Enter(dust,"DustEntry");
  foreach(var ret in dust.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   var il=dust.Body.GetILProcessor();il.InsertBefore(ret,Instruction.Create(OpCodes.Dup));il.InsertBefore(ret,Instruction.Create(OpCodes.Call,Hook("DustReturned")));
  }
  var newItem=wg.Methods.Single(m=>m.Name=="KillTile_DropItems").Body.Instructions.Select(i=>i.Operand).OfType<MethodReference>().First(m=>m.DeclaringType.FullName=="Terraria.Item"&&m.Name=="NewItem").Resolve();
  foreach(var ret in newItem.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
   var il=newItem.Body.GetILProcessor();il.InsertBefore(ret,Instruction.Create(OpCodes.Dup));il.InsertBefore(ret,Instruction.Create(OpCodes.Call,Hook("ItemReturned")));
  }
  foreach(var method in new[]{dust,newItem})foreach(var i in method.Body.Instructions)i.OpCode=i.OpCode.Code switch{
   Code.Br_S=>OpCodes.Br,Code.Brfalse_S=>OpCodes.Brfalse,Code.Brtrue_S=>OpCodes.Brtrue,Code.Beq_S=>OpCodes.Beq,Code.Bge_S=>OpCodes.Bge,Code.Bgt_S=>OpCodes.Bgt,Code.Ble_S=>OpCodes.Ble,Code.Blt_S=>OpCodes.Blt,Code.Bne_Un_S=>OpCodes.Bne_Un,Code.Bge_Un_S=>OpCodes.Bge_Un,Code.Bgt_Un_S=>OpCodes.Bgt_Un,Code.Ble_Un_S=>OpCodes.Ble_Un,Code.Blt_Un_S=>OpCodes.Blt_Un,_=>i.OpCode};
  var addLight=module.GetType("Terraria.Lighting").Methods.Single(m=>m.Name=="AddLight"&&m.Parameters.Count==5&&m.Parameters[0].ParameterType.FullName=="System.Int32");Enter(addLight,"LightEntry");
  Enter(module.GetType("Terraria.Lighting").Methods.Single(m=>m.Name=="AddLight"&&m.Parameters.Count==4&&m.Parameters[0].ParameterType.FullName=="System.Int32"),"LightTorch");
  var dir=Path.Combine(Path.GetDirectoryName(args[1]),"il");Directory.CreateDirectory(dir);
  foreach(var type in module.GetTypes())foreach(var method in type.Methods.Where(m=>m.HasBody&&
   (type.FullName=="Terraria.WorldGen"&&new[]{"KillTile","KillTile_DropItems","KillTile_GetItemDrops","KillTile_MakeTileDust","KillTile_GetTileDustAmount","CheckOnTable1x1","SquareTileFrame","Check2x1","get_genRand"}.Contains(m.Name)||
    type.FullName=="Terraria.Player"&&new[]{"PickTile","PickTile_DetermineDamage","ClearMiningCacheAt"}.Contains(m.Name)||
    type.FullName=="Terraria.Main"&&m.Name=="DrawDust"||type.FullName=="Terraria.HitTile"||type.Name=="HitTileObject"||
    type.FullName=="Terraria.Dust"&&new[]{"NewDust","UpdateDust","GetAlpha","GetVisualScale","GetVisualRotation"}.Contains(m.Name)))){
   using var w=new StreamWriter(Path.Combine(dir,type.Name+"."+method.Name+"-"+method.MetadataToken.ToInt32()+".il"));w.WriteLine(method.FullName);foreach(var i in method.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
