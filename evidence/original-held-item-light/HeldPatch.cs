using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Private-copy patch of the desktop Terraria.exe 1.4.5.8. It only INSERTS recording calls at the entry of the
// five static Lighting.AddLight overloads (their own instructions stay and run afterwards), and writes IL listings
// of the methods under test for the record. No instruction of Player / Dust / Item is changed.
static class HeldPatch {
 static void Main(string[] args) {
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  using var probe=ModuleDefinition.ReadModule(args[2]);
  var probeType=probe.GetType("HeldProbe");
  var lighting=module.GetType("Terraria.Lighting");
  int hooked=0;
  foreach(var m in lighting.Methods.Where(m=>m.Name=="AddLight"&&m.IsStatic)) {
   string sig=string.Join(",",m.Parameters.Select(p=>p.ParameterType.Name));
   string hook=sig switch {
    "Vector2,Vector3"=>"LightVV3","Vector2,Single,Single,Single"=>"LightV","Int32,Int32,Int32,Single"=>"LightTorch",
    "Vector2,Int32"=>"LightVTorch","Int32,Int32,Single,Single,Single"=>"LightI",_=>throw new Exception("unexpected AddLight "+sig)};
   var target=module.ImportReference(probeType.Methods.Single(x=>x.Name==hook));
   var il=m.Body.GetILProcessor();var entry=m.Body.Instructions[0];
   foreach(var p in m.Parameters)il.InsertBefore(entry,Instruction.Create(OpCodes.Ldarg,p));
   il.InsertBefore(entry,Instruction.Create(OpCodes.Call,target));hooked++;
  }
  if(hooked!=5)throw new Exception("expected five AddLight overloads, found "+hooked);
  var dir=Path.Combine(Path.GetDirectoryName(args[1]),"il");Directory.CreateDirectory(dir);
  foreach(var type in module.GetTypes())foreach(var m in type.Methods.Where(m=>m.HasBody&&
   ((type.FullName=="Terraria.Player"&&new[]{"ItemCheck_EmitHeldItemLight","ItemCheck_ApplyHoldStyle","ItemCheck_ApplyUseStyle","RotatedRelativePoint","BiomeTorchHoldStyle","CanVisuallyHoldItem","AnimatePlayerAndGetItemFrame","get_HandPosition","ApplyItemPositionOffsetFromMount"}.Contains(m.Name))||
    (type.FullName=="Terraria.Dust"&&new[]{"NewDust","NewDustPerfect","UpdateDust","GetAlpha"}.Contains(m.Name))||
    (type.FullName=="Terraria.Item"&&new[]{"GetDrawHitbox"}.Contains(m.Name))||
    (type.FullName=="Terraria.ID.TorchID")))) {
   using var w=new StreamWriter(Path.Combine(dir,type.Name+"."+m.Name.Replace(".","_")+"-"+m.MetadataToken.ToInt32()+".il"));
   w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
