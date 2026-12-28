using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
// args: exe outDir. Dumps every method of the listed types plus selected Player/NPC/Main methods,
// and a census of every caller of the Luck roll helpers and every writer of Player.luck.
static class Dump{static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{InMemory=true});var dir=a[1];Directory.CreateDirectory(dir);
 void D(TypeDefinition t,MethodDefinition md){using var w=new StreamWriter(Path.Combine(dir,t.Name+"."+md.Name+"-"+md.MetadataToken.ToInt32()+".il"));w.WriteLine(md.FullName);foreach(var v in md.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType.FullName);foreach(var i in md.Body.Instructions)w.WriteLine(i);}
 foreach(var t in m.GetTypes()){
  bool all=t.FullName=="Terraria.GameContent.Luck"||t.FullName.Contains("Spawner");
  foreach(var md in t.Methods.Where(x=>x.HasBody)){
   if(all||(t.FullName=="Terraria.Player"&&(md.Name.Contains("Luck")||md.Name=="UpdateEquips"||md.Name=="ResetEffects"||md.Name=="ApplyEquipFunctional"||md.Name=="Update"))||(t.FullName=="Terraria.NPC"&&(md.Name=="SpawnNPC"||md.Name=="NewNPC"||md.Name=="NewNPCInstanceInSlot"||md.Name=="CountNPCS"||md.Name=="AnyHelpfulFairies"||md.Name=="get_TooWindyForButterflies"||md.Name=="ResetNPCSlotData"))||(t.FullName=="Terraria.Utils"&&md.Name=="NextFloat"))D(t,md);}
  if(all){using var w=new StreamWriter(Path.Combine(dir,t.Name+".fields"));foreach(var f in t.Fields)w.WriteLine(f.FullName);}}
 using var c=new StreamWriter(Path.Combine(dir,"census.txt"));
 foreach(var t in m.GetTypes())foreach(var md in t.Methods.Where(x=>x.HasBody))foreach(var i in md.Body.Instructions){
  if(i.Operand is MethodReference r&&r.DeclaringType.FullName=="Terraria.GameContent.Luck")c.WriteLine("luck-call "+md.FullName+" "+i);
  if(i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Player"&&(f.Name=="luck"||f.Name.Contains("Luck")||f.Name.Contains("luck"))&&(i.OpCode==OpCodes.Stfld||i.OpCode==OpCodes.Ldflda))c.WriteLine("luck-write "+md.FullName+" "+i);
  if(i.Operand is FieldReference g&&g.DeclaringType.FullName=="Terraria.Player"&&(g.Name=="hasLuck_LuckyHorseshoe"||g.Name=="equipmentBasedLuckBonus"||g.Name=="luck")&&i.OpCode==OpCodes.Ldfld)c.WriteLine("luck-read "+md.FullName+" "+i);}
}}
