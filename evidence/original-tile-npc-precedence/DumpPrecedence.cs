using System;using System.IO;using System.Linq;using Mono.Cecil;
class DumpPrecedence{
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);Directory.CreateDirectory(a[1]);
 foreach(var t in m.GetTypes())foreach(var x in t.Methods.Where(x=>x.HasBody)){
  bool named=t.FullName=="Terraria.Main"&&new[]{"UpdateWorld_SpawnNPCs","UpdateWorld_NPCs","UpdateWorld_Gores","UpdateWorld_Projectiles","UpdateWorld_Items","UpdateWorld_Dust","UpdateWorld_Time","SwapRandom","SetupDrawInterfaceLayers","HoverOverNPCs","DrawMouseOver","MouseTextHackZoom","MouseText","MouseTextInner","DoDraw","MouseOversClear"}.Contains(x.Name)||t.FullName=="Terraria.Player"&&new[]{"LookForTileInteractions","TileInteractionsCheck","TileInteractionsUse","UpdateReleaseUseTile","Update"}.Contains(x.Name);
  bool writer=x.Body.Instructions.Any(i=>i.Operand is FieldReference f&&new[]{"npcChatRelease","currentNPCShowingChatBubble","tileInteractionHappened","HoveringOverAnNPC","mouseText"}.Contains(f.Name)&&(i.OpCode.Name=="stsfld"||i.OpCode.Name=="stfld"));
  bool caller=x.Body.Instructions.Any(i=>i.Operand is MethodReference c&&new[]{"DrawInterface_41_InterfaceLogic4","DrawInterface_1_1_DrawEmoteBubblesInWorld","DrawMouseOver"}.Contains(c.Name));
  if(named||writer||caller)File.WriteAllLines(Path.Combine(a[1],t.Name+"."+x.Name+"-"+x.MetadataToken.RID+".il"),new[]{x.FullName}.Concat(x.Body.Instructions.Select(i=>i.ToString())).Concat(x.Body.ExceptionHandlers.Select(e=>"EH "+e.HandlerType+" try:"+e.TryStart+".."+e.TryEnd+" handler:"+e.HandlerStart+".."+e.HandlerEnd)));
 }
 }
}
