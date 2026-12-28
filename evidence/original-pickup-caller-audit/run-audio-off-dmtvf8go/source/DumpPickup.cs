using System;using System.IO;using System.Linq;using Mono.Cecil;
class DumpPickup {
 static bool Wanted(TypeDefinition t,MethodDefinition x){
  if(!x.HasBody)return false;
  switch(t.Name){
   case "Player":return x.Name.Contains("GetItem")||x.Name.Contains("GrabItems")||x.Name.Contains("PickupItem")||new[]{"FillAmmo","Heal","HealEffect","ManaEffect","CanAcceptItemIntoInventory","CanPullItem","CanVoidVaultAccept","get_IsVoidVaultEnabled","ItemSpace","DoCoins"}.Contains(x.Name);
   case "WorldItem":return x.Name.Contains("SetDefaults")||x.IsConstructor;
   case "GetItemSettings":return x.IsConstructor;
   case "CombatText":return true;
   case "PopupText":return x.Name=="NewText";
   default:return x.Name=="PlaySound";
  }
 }
 static void Dump(MethodDefinition x,string path){File.WriteAllLines(path,new[]{x.FullName}.Concat(x.Body.Instructions.Select(i=>i.ToString())).Concat(x.Body.ExceptionHandlers.Select(e=>"EH "+e.HandlerType+" try:"+e.TryStart+".."+e.TryEnd+" handler:"+e.HandlerStart+".."+e.HandlerEnd)));}
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);Directory.CreateDirectory(a[1]);
 File.WriteAllLines(Path.Combine(a[1],"EncumberingIds.metadata"),m.GetType("Terraria.ID.ItemID").Fields.Where(f=>f.Name.ToLower().Contains("cumber")).Select(f=>f.FullName+"="+f.Constant));
 foreach(var x in m.GetTypes().SelectMany(t=>t.Methods).Where(x=>x.HasBody&&x.Body.Instructions.Any(i=>i.Operand is FieldReference f&&f.Name=="preventAllItemPickups")))Dump(x,Path.Combine(a[1],"Encumbering_"+x.DeclaringType.Name+"_"+x.Name+"_"+x.MetadataToken.RID+".il"));
 foreach(var x in m.GetTypes().SelectMany(t=>t.Methods).Where(x=>x.HasBody&&x.Body.Instructions.Any(i=>i.Operand is MethodReference c&&c.Name=="RefreshMechanicalAccsFromItemType")))Dump(x,Path.Combine(a[1],"MechanicalCaller_"+x.DeclaringType.Name+"_"+x.Name+"_"+x.MetadataToken.RID+".il"));
 foreach(var t in m.GetTypes().Where(t=>new[]{"Terraria.Player","Terraria.WorldItem","Terraria.GetItemSettings","Terraria.CombatText","Terraria.Audio.LegacySoundPlayer","Terraria.PopupText"}.Contains(t.FullName))){
  File.WriteAllLines(Path.Combine(a[1],t.Name+".metadata"),t.Fields.Select(f=>f.FullName+"|"+f.Attributes+"|"+(f.HasConstant?f.Constant:"" )).Concat(t.Properties.Select(p=>p.FullName)).Concat(t.Methods.Select(x=>x.FullName)));
  foreach(var x in t.Methods.Where(x=>Wanted(t,x)))Dump(x,Path.Combine(a[1],x.Name+"-"+x.MetadataToken.RID+".il"));
 }
 }
}
