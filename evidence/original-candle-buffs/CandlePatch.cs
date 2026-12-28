using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class CandlePatch {
 static void Slice(ModuleDefinition module,MethodDefinition source,string name,int start,int finish,int[] external,bool parameters=false){
  var result=new MethodDefinition(name,MethodAttributes.Public,module.TypeSystem.Void);source.DeclaringType.Methods.Add(result);
  if(parameters)foreach(var parameter in source.Parameters)result.Parameters.Add(new ParameterDefinition(parameter.Name,parameter.Attributes,parameter.ParameterType));
  result.Body.InitLocals=true;result.Body.MaxStackSize=source.Body.MaxStackSize;
  foreach(var v in source.Body.Variables)result.Body.Variables.Add(new VariableDefinition(v.VariableType));
  var input=source.Body.Instructions.Where(i=>start<=i.Offset&&i.Offset<finish).ToArray();
  var copied=input.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  foreach(var i in input){var d=copied[i];d.OpCode=i.OpCode;d.Operand=i.Operand switch {
   Instruction t=>copied.TryGetValue(t,out var target)?target:external.Contains(t.Offset)?end:throw new Exception("external branch "+t),
   VariableDefinition v=>result.Body.Variables[v.Index],ParameterDefinition a=>result.Parameters[a.Index],_=>i.Operand};result.Body.GetILProcessor().Append(d);}
  result.Body.GetILProcessor().Append(end);
 }
 static bool HasCandleConstant(MethodDefinition m)=>m.HasBody&&m.Body.Instructions.Any(i=>(i.OpCode==OpCodes.Ldc_I4||i.OpCode==OpCodes.Ldc_I4_S)&&new[]{86,157,350}.Contains(Convert.ToInt32(i.Operand)));
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  var p=module.GetType("Terraria.Player");var update=p.Methods.Single(m=>m.Name=="Update"&&m.Parameters.Count==1);
  if(update.Body.Instructions.Single(i=>i.Offset==0x216a).Operand is not FieldReference flag||flag.Name!="ZoneWaterCandle")throw new Exception("unexpected Update image");
  Slice(module,update,"ProbeCandleBuffs",0x2155,0x21ad,new[]{0x21ad,0x225a});
  Slice(module,update,"ProbeClearExpiredBuffs",0x23c5,0x2406,new[]{0x2406});
  var spawner=module.GetType("Terraria.NPC").NestedTypes.Single(t=>t.Name=="Spawner");
  var rates=spawner.Methods.Single(m=>m.Name=="GetSpawnRate");
  Slice(module,rates,"ProbeCandleRateFactors",0x0892,0x08e4,new[]{0x08e4},true);
  Slice(module,rates,"ProbeCandleSkyFactor",0x08e4,0x091f,new[]{0x091f},true);
  Slice(module,spawner.Methods.Single(m=>m.Name=="SetSpawnFlags"),"ProbeShadowFlags",0x03c2,0x03df,new[]{0x03df});
  Slice(module,spawner.Methods.Single(m=>m.Name=="SetSpawnFlagsForChosenTile"),"ProbeGroundFlags",0,0x17,new[]{0x17});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody&&
   (m.Name.StartsWith("AddBuff")||m.Name=="DelBuff"||m.Name=="get_SceneMetrics"||m.Name=="get_PlayerSceneMetrics"||t.Name=="SelectedItemState"||m.Name=="get_selectedItem"||m.Name=="get_HeldItem"||m.Name=="get_GameUpdateCount"||m.Name=="UpdateSceneMetrics"||m.Body.Instructions.Any(i=>i.Operand is MethodReference sm&&(sm.Name=="UpdateSceneMetrics"||sm.DeclaringType.Name=="SelectedItemState"))||
    (HasCandleConstant(m)&&m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&r.Name=="AddBuff"))||m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&new[]{"ZoneWaterCandle","ZonePeaceCandle","ZoneShadowCandle","noWorms","noGroundWorms"}.Contains(f.Name))||
    (t.FullName=="Terraria.SceneMetrics"&&(m.Name=="Scan"||m.Name=="CalculateZones"||m.Name=="ScanTiles"))))) {
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
