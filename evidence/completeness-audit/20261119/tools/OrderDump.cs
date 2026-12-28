using System;using System.IO;using System.Linq;using Mono.Cecil;
class OrderDump {
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);Directory.CreateDirectory(a[1]);
 foreach(var t in m.GetTypes().Where(t=>new[]{"Terraria.Player","Terraria.UI.ItemSlot","Terraria.Item"}.Contains(t.FullName))){
  foreach(var x in t.Methods.Where(x=>x.HasBody&&(t.Name=="Player"?new[]{"Update","UpdateEquips","ResetEffects","RefreshMechanicalAccsFromItemType","DropSelectedItem","dropItemCheck"}.Contains(x.Name):(t.Name=="ItemSlot"||x.Name=="TurnToAir"))))
   File.WriteAllLines(Path.Combine(a[1],t.Name+"."+x.Name+"-"+x.MetadataToken.RID+".il"),new[]{x.FullName}.Concat(x.Body.Instructions.Select(i=>i.ToString())).Concat(x.Body.ExceptionHandlers.Select(e=>"EH "+e.HandlerType+" try:"+e.TryStart+".."+e.TryEnd+" handler:"+e.HandlerStart+".."+e.HandlerEnd)));
 }
 }
}
