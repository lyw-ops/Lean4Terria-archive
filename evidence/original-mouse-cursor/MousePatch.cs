using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
static class MousePatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody)){
   bool colorField=m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&new[]{"mouseColor","MouseBorderColor","cursorColor","cursorAlpha","cursorScale","currentNPCShowingChatBubble","HasInteractableObjectThatIsNotATile"}.Contains(f.Name));
   bool method=new[]{"DrawCursor","DrawThickCursor","CursorColor","get_ThickMouse","get_IsCameraTrackingObject","get_ShowGamepadCursor","DrawInterface_36_Cursor","DrawInterface_33_MouseText"}.Contains(m.Name);
   bool caller=m.Body.Instructions.Any(i=>i.Operand is MethodReference c&&new[]{"HoverOverNPCs","DrawMouseOver","MouseOversClear"}.Contains(c.Name));
   if(!colorField&&!method&&!caller)continue;
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using(var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),"field-writes.txt")))
   foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody))foreach(var i in m.Body.Instructions)
    if((i.OpCode.Name=="stfld"||i.OpCode.Name=="stsfld")&&i.Operand is FieldReference f&&new[]{"mouseColor","MouseBorderColor","currentNPCShowingChatBubble","HasInteractableObjectThatIsNotATile"}.Contains(f.Name))w.WriteLine(m.FullName+" :: "+i);
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
