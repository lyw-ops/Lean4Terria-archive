using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
static class CursorPatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody)){
   bool caller=t.FullName=="Terraria.GameContent.FakeCursorItem"||m.Name=="SetupDrawInterfaceLayers"||m.Name=="get_MouseDisplayItem"||m.Name=="LoadItem"||m.Name=="GetDrawHitbox"||m.Name=="DrawItemIcon"||m.Name=="DrawItem_GetColorAndScale"||m.Name=="get_MouseScreen"||m.Name=="DoUpdate_AnimateCursorColors"||m.Body.Instructions.Any(i=>i.Operand is MethodReference rr&&new[]{"DrawInterface_40_InteractItemIcon","DrawInterface_36_Cursor","ItemIconCacheUpdate","ItemIconCacheVerification","get_MouseDisplayItem"}.Contains(rr.Name));
   if(!caller&&!(m.Name.Contains("Cursor")&&t.FullName=="Terraria.Main")&&
      !m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&new[]{"cursorItemIconEnabled","cursorItemIconID","cursorItemIconReversed","cursorItemIconPush","_itemIconCacheTime","_itemIconCacheSelectedItemID"}.Contains(f.Name)))continue;
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
