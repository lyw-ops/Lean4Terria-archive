using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
static class SelectPatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody&&
   (t.Name=="SelectedItemState"||m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Main"&&new[]{"blockMouse","mouseItem"}.Contains(f.Name))||new[]{"SmartSelectLookup","PickItemSelectionOverride","get_selectedItem","get_HeldItem","get_UsingOrReusingItem","get_ItemTimeIsZero"}.Contains(m.Name)||
    m.Body.Instructions.Any(i=>i.Operand is MethodReference r&&(r.DeclaringType.Name=="SelectedItemState"||r.Name=="PickItemSelectionOverride"))|| (m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&f.Name=="mouseItem")&&m.Body.Instructions.Any(i=>(i.OpCode==OpCodes.Ldc_I4||i.OpCode==OpCodes.Ldc_I4_S)&&Convert.ToInt32(i.Operand)==58))))) {
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  var player=module.GetType("Terraria.Player");var selected=player.NestedTypes.Single(t=>t.Name=="SelectedItemState");var field=player.Fields.Single(f=>f.Name=="selectedItemState");
  foreach(var name in new[]{"Select","Update"}){
   var wrapper=new MethodDefinition("ProbeSelected"+name,MethodAttributes.Public,module.TypeSystem.Void);player.Methods.Add(wrapper);
   if(name=="Select")wrapper.Parameters.Add(new ParameterDefinition("slot",ParameterAttributes.None,module.TypeSystem.Int32));
   var il=wrapper.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));il.Append(Instruction.Create(OpCodes.Ldflda,field));
   if(name=="Select")il.Append(Instruction.Create(OpCodes.Ldarg_1));il.Append(Instruction.Create(OpCodes.Call,selected.Methods.Single(m=>m.Name==name)));il.Append(Instruction.Create(OpCodes.Ret));
  }
  var triggers=module.GetType("Terraria.GameInput.TriggersSet");var original=triggers.Methods.Single(m=>m.Name=="CopyInto");
  var gate=new MethodDefinition("ProbeMouseGate",MethodAttributes.Public,module.TypeSystem.Void);triggers.Methods.Add(gate);gate.Parameters.Add(new ParameterDefinition("player",ParameterAttributes.None,player));
  var input=original.Body.Instructions.Where(i=>i.Offset>=0x01c9&&i.Offset<0x01ef).ToArray();var copies=input.ToDictionary(i=>i,_=>Instruction.Create(OpCodes.Nop));var end=Instruction.Create(OpCodes.Ret);
  foreach(var i in input){var d=copies[i];d.OpCode=i.OpCode;d.Operand=i.Operand switch{Instruction target=>copies.TryGetValue(target,out var c)?c:target.Offset==0x01ef?end:throw new Exception("mouse gate external branch"),ParameterDefinition a=>gate.Parameters[a.Index],_=>i.Operand};gate.Body.GetILProcessor().Append(d);}gate.Body.GetILProcessor().Append(end);
  using var probe=ModuleDefinition.ReadModule(args[2]);var sound=module.ImportReference(probe.GetType("SelectProbe").Methods.Single(m=>m.Name=="CaptureSound"));
  foreach(var i in module.GetType("Terraria.Player").NestedTypes.Single(t=>t.Name=="SelectedItemState").Methods.Single(m=>m.Name=="Select").Body.Instructions)
   if(i.Operand is MethodReference r&&r.DeclaringType.FullName=="Terraria.Audio.SoundEngine"&&r.Name=="PlaySound"){i.OpCode=OpCodes.Call;i.Operand=sound;}
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
