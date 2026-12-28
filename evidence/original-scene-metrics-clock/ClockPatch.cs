using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class ClockPatch {
 static void Slice(ModuleDefinition module,MethodDefinition source,string name,int start,int finish,int[] external){
  var result=new MethodDefinition(name,MethodAttributes.Public,module.TypeSystem.Void);source.DeclaringType.Methods.Add(result);
  result.Body.InitLocals=true;result.Body.MaxStackSize=source.Body.MaxStackSize;
  foreach(var v in source.Body.Variables)result.Body.Variables.Add(new VariableDefinition(v.VariableType));
  var input=source.Body.Instructions.Where(i=>start<=i.Offset&&i.Offset<finish).ToArray();
  var copied=input.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  foreach(var i in input){var d=copied[i];d.OpCode=i.OpCode;d.Operand=i.Operand switch {
   Instruction t=>copied.TryGetValue(t,out var target)?target:external.Contains(t.Offset)?end:throw new Exception("external branch "+t),
   VariableDefinition v=>result.Body.Variables[v.Index],ParameterDefinition a=>throw new Exception("unexpected parameter"),_=>i.Operand};result.Body.GetILProcessor().Append(d);}
  result.Body.GetILProcessor().Append(end);
 }
 static void Count(ModuleDefinition module,MethodDefinition method,string fieldName){
  var field=new FieldDefinition(fieldName,FieldAttributes.Public|FieldAttributes.Static,module.TypeSystem.Int32);method.DeclaringType.Fields.Add(field);
  var il=method.Body.GetILProcessor();var first=method.Body.Instructions[0];
  foreach(var i in new[]{Instruction.Create(OpCodes.Ldsfld,field),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Add),Instruction.Create(OpCodes.Stsfld,field)})il.InsertBefore(first,i);
 }
 static void Main(string[] args) {
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes()) foreach(var m in t.Methods.Where(m=>m.HasBody)) {
   bool own=t.FullName=="Terraria.Graphics.Light.LightingEngine"||t.FullName=="Terraria.Lighting"||t.FullName=="Terraria.Graphics.Capture.CaptureManager"||t.FullName=="Terraria.Graphics.Capture.CaptureCamera"||t.FullName=="Terraria.Graphics.Camera"||m.Name=="GetAreaToLight"||m.Name=="get_BlackFadeDist";
   bool calls=m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&
    ((r.Name=="ProcessArea"&&r.DeclaringType.Name.Contains("Light"))||r.Name=="UpdateSceneMetrics"||r.Name=="LightTiles"||r.Name=="BlackFadeCameraTeleport"));
   if(!own&&!calls)continue;
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));
   w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var metadata=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),"fields.txt"));
  foreach(var name in new[]{"Terraria.Graphics.Light.LightingEngine","Terraria.Graphics.Capture.CaptureManager","Terraria.Graphics.Capture.CaptureCamera"}){
   var t=module.GetType(name);metadata.WriteLine(name);foreach(var f in t.Fields)metadata.WriteLine(f.FullName);
  }
  var main=module.GetType("Terraria.Main");var draw=main.Methods.Single(m=>m.Name=="DoDraw");
  Slice(module,draw,"ProbeForcedLighting",0x0390,0x03bf,new[]{0x03bf});
  Slice(module,draw,"ProbeOrdinaryLighting",0x0eac,0x0eb6,Array.Empty<int>());
  var weather=main.Methods.Single(m=>m.Name=="UpdateWeather");
  Slice(module,weather,"ProbeRisingLightning",0x00ba,0x010f,new[]{0x010f,0x0314});
  Slice(module,weather,"ProbeFadingLightning",0x010f,0x0144,new[]{0x0144,0x0314});
  var engine=module.GetType("Terraria.Graphics.Light.LightingEngine");
  foreach(var name in new[]{"ProcessArea","ProcessScan","ProcessBlur","Present","ExportToMiniMap","Clear","Rebuild"})Count(module,engine.Methods.Single(m=>m.Name==name),"Probe"+name+"Calls");
  Count(module,module.GetType("Terraria.Main").Methods.Single(m=>m.Name=="UpdateSceneMetrics"),"ProbeMetricsCalls");
  Count(module,module.GetType("Terraria.SceneMetrics").Methods.Single(m=>m.Name=="Scan"),"ProbeScanCalls");
  Count(module,module.GetType("Terraria.SceneMetrics").Methods.Single(m=>m.Name=="ScanTiles"),"ProbeScanTilesCalls");
  Count(module,module.GetType("Terraria.SceneMetrics").Methods.Single(m=>m.Name=="AddPlayerEffects"),"ProbePlayerEffectsCalls");
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
