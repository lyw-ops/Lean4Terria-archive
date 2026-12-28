using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
public static class Dump {
 static System.Collections.Generic.IEnumerable<TypeDefinition> All(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var x in All(n))yield return x;}
 public static void Main(string[] args) {
  using var a=AssemblyDefinition.ReadAssembly(args[0]);
  var wanted=new[]{"Terraria.Main","Terraria.GameContent.Ambience.AmbienceServer","Terraria.GameContent.BackgroundChangeFlashInfo","Terraria.GameContent.Golf.GolfState","Terraria.Rain","Terraria.Cloud","Terraria.Graphics.Camera","Terraria.Graphics.SpriteViewMatrix","Terraria.NetMessage","Terraria.MessageBuffer","Terraria.Netplay","Terraria.RemoteClient","Terraria.IO.WorldFileData","Terraria.Utilities.FastRandom","Terraria.FocusHelper","Terraria.Lighting","Terraria.Graphics.Light.Lightmap","Terraria.Graphics.Light.LightingEngine","Terraria.Graphics.Light.LegacyLighting","Terraria.SceneMetrics","Terraria.GameContent.Events.Sandstorm","Terraria.GameContent.Events.LanternNight","Terraria.GameContent.Events.BirthdayParty","Terraria.NPC","Terraria.WorldGen","Terraria.Player","Terraria.Utilities.Luck","Terraria.Graphics.Effects.SkyManager","Terraria.GameContent.Skies.SlimeSky"};
  string[] names={"Initialize_TileAndNPCData1","Initialize_TileAndNPCData2","ResetSpawnTime","UpdateFlashValues","AnyDanger","AnyActiveBossNPC","ShouldDrawSurfaceBackground","dustWater","get_SnowTileCount","get_SnowTileThreshold","get_GameplayActive","DrawRain","DoDraw","DrawSurfaceBG","GetRainFallVelocity","NewRainForced","ClearRain","get_AllowRain","UpdateWindyDayState","MakeRain","NewRain","Update","Draw","snowing","EmitDust","get_ScaledPosition","get_ScaledSize","get_UnscaledPosition","get_UnscaledSize","get_Translation","get_Zoom","SendData","ResetWindCounter","CreateWithRandomSeed","DoUpdate","DoUpdateInWorld_Inner","NewLightning","get_IsItStorming","get_SceneMetrics","GetAreaToLight","get_UpdateBackgroundThunder","Initialize","Initialize_AlmostEverything","ProcessArea","LightTiles","Rebuild","set_Mode","get_Mode","set_UpdateRate","UpdateTime_StartNight","UpdateTime_StartDay","UpdateTime_SpawnTownNPCs","UnspawnTravelNPC","SpawnTravelNPC","SpawnHomelessNPC","UnspawnHomelessNPC","ShouldNormalEventsBeAbleToStart","HandleMeteorFall","UpdateTime","UpdateWeather","updateCloudLayer","StartRain","StopRain","ChangeRain","StartSlimeRain","StopSlimeRain","UpdateSlimeRainWarning","AnyPlayerReadyToFightKingSlime","UpdateTimeRate","get_isThereAWorldSurface","IsFastForwardingTime","get_expertMode","get_IsRainingForever","BusyWithAnyInvasionOfSorts","GetWorldUpdateRate","StartSandstorm","StopSandstorm","UpdateSeverity","UpdateSandstorm","ChangeSeverityIntentions","HasSufficientWind","get_LanternsUp","GetPlayerWithHighestLuck","RollLuck","Activate","Deactivate",".ctor"};
  Directory.CreateDirectory(args[1]);
  foreach(var t in a.MainModule.Types.SelectMany(All).Where(t=>wanted.Contains(t.FullName)||t.FullName=="Terraria.GameContent.Luck"||t.Name=="SlimeSky"||t.Name=="CreativePowerManager"||t.Name=="MysticLogFairiesEvent"||t.Name=="TeleportPylonsSystem"||t.Name=="FreezeRainPower"||t.Name=="ASharedTogglePower"||t.Name=="ChatMessageContainer"||t.Name.StartsWith("<LayoutSnippets>"))) {
   File.WriteAllLines(Path.Combine(args[1],t.Name+".fields"),t.Fields.Select(f=>f.FullName));
   File.WriteAllLines(Path.Combine(args[1],t.Name+".methods"),t.Methods.Select(m=>m.FullName));
   foreach(var m in t.Methods.Where(m=>m.HasBody&&(names.Contains(m.Name)||t.Name=="Rain"||t.Name=="SlimeSky"||t.Name=="ChatMessageContainer"||t.Name.StartsWith("<LayoutSnippets>"))))
    File.WriteAllLines(Path.Combine(args[1],t.Name+"."+m.Name+"-"+m.MetadataToken.RID+".il"),new[]{m.FullName}.Concat(m.Body.Variables.Select(v=>"LOCAL "+v.Index+" "+v.VariableType.FullName)).Concat(m.Body.Instructions.Select(i=>i.ToString())));
  }
  foreach(var fieldName in new[]{"_shouldUseStormMusic","_shouldUseWindyDayMusic","cloudAlpha","cloudBGAlpha"}) {
   var writes=a.MainModule.Types.SelectMany(All).SelectMany(t=>t.Methods).Where(m=>m.HasBody&&m.Body.Instructions.Any(i=>i.OpCode.Code==Mono.Cecil.Cil.Code.Stsfld&&i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Main"&&f.Name==fieldName)).ToArray();
   File.WriteAllLines(Path.Combine(args[1],"WRITERS-"+fieldName+".il"),writes.SelectMany(m=>new[]{m.FullName}.Concat(m.Body.Variables.Select(v=>"LOCAL "+v.Index+" "+v.VariableType.FullName)).Concat(m.Body.Instructions.Select(i=>i.ToString()))));
  }
  foreach(var resource in a.MainModule.Resources.OfType<EmbeddedResource>().Where(r=>r.Name.Contains("ReLogic")&&r.Name.EndsWith(".dll")))
   File.WriteAllBytes(Path.Combine(args[1],"ReLogic.dll"),resource.GetResourceData());
  Console.WriteLine("Fresh desktop method/field dump complete.");
 }
}
