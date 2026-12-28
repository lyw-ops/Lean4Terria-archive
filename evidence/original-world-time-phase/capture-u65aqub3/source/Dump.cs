using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
public static class Dump {
 static System.Collections.Generic.IEnumerable<TypeDefinition> All(TypeDefinition t){yield return t;foreach(var n in t.NestedTypes)foreach(var x in All(n))yield return x;}
 public static void Main(string[] args) {
  using var a=AssemblyDefinition.ReadAssembly(args[0]);
  var wanted=new[]{"Terraria.Main","Terraria.Item","Terraria.ID.ContentSamples","Terraria.Star","Terraria.GameContent.Events.Sandstorm","Terraria.GameContent.Events.LanternNight","Terraria.GameContent.Events.BirthdayParty","Terraria.NPC","Terraria.WorldGen","Terraria.Player","Terraria.Utilities.Luck","Terraria.Graphics.Effects.SkyManager","Terraria.GameContent.Skies.SlimeSky"};
  string[] names={"ResetNPCSlotData","QuickFindHome","SpawnMechQueen","GetSpawnSourceForTownSpawn","get_BossesKeepSpawning","get_Mechdusa","CheckForAchievement","ResetSpawnTime","SetDefaults1","Initialize","get_ZoneSnow","set_ZoneSnow","BossIsActive","CanNPCParty","<NaturalAttempt>b__10_0","LanternsCanStart","GetStumpTopLeft","isHalloweenDateNow","NaturalAttempt","GetEffectiveDye","UpdateTimeAndWind","Reset","ScanWholeOverworldForLogs","NightSetup","ResetBadgerHatTime","ResetTreeShakes","setFireFlyChance","CheckNight","CheckMorning","StartNight","AnglerQuestSwap","CheckForMoonEventsScoreDisplay","CheckForMoonEventsStartingTemporarySeasons","checkXMas","checkHalloween","stopMoonEvent","StartInvasion","SpawnAllowed_Merchant","SpawnAllowed_ArmsDealer","SpawnAllowed_Nurse","SpawnAllowed_DyeTrader","SpawnAllowed_Demolitionist","GetBestiaryProgressReport","StartMeteorShower","dropMeteor","CanSpawnEnemiesNear","SpawnOnPlayer","AnyDanger","ForceEntitySpawn","UpdateTime_StartNight","UpdateTime_StartDay","UpdateTime_SpawnTownNPCs","UnspawnTravelNPC","SpawnTravelNPC","SpawnHomelessNPC","UnspawnHomelessNPC","ShouldNormalEventsBeAbleToStart","HandleMeteorFall","UpdateTime","UpdateWeather","updateCloudLayer","StartRain","StopRain","ChangeRain","StartSlimeRain","StopSlimeRain","UpdateSlimeRainWarning","AnyPlayerReadyToFightKingSlime","UpdateTimeRate","get_isThereAWorldSurface","IsFastForwardingTime","get_expertMode","get_IsRainingForever","BusyWithAnyInvasionOfSorts","GetWorldUpdateRate","StartSandstorm","StopSandstorm","UpdateSeverity","UpdateSandstorm","ChangeSeverityIntentions","HasSufficientWind","get_LanternsUp","GetPlayerWithHighestLuck","RollLuck","Activate","Deactivate",".ctor"};
  Directory.CreateDirectory(args[1]);
  foreach(var t in a.MainModule.Types.SelectMany(All).Where(t=>wanted.Contains(t.FullName)||t.FullName=="Terraria.GameContent.Luck"||t.Name=="SlimeSky"||t.Name=="CreativePowerManager"||t.Name=="MysticLogFairiesEvent"||t.Name=="Spawner"||t.Name=="SpecialSeedFeatures"||t.Name=="AmbienceServer"||t.Name=="TeleportPylonsSystem"||t.Name=="FreezeRainPower"||t.Name=="ASharedTogglePower"||t.Name=="ChatMessageContainer"||t.Name.StartsWith("<LayoutSnippets>")||t.FullName=="Terraria.GameContent.Events.BirthdayParty/<>c")) {
   File.WriteAllLines(Path.Combine(args[1],t.Name+".fields"),t.Fields.Select(f=>f.FullName));
   File.WriteAllLines(Path.Combine(args[1],t.Name+".methods"),t.Methods.Select(m=>m.FullName));
   foreach(var m in t.Methods.Where(m=>m.HasBody&&(names.Contains(m.Name)||t.Name=="SlimeSky"||t.Name=="ChatMessageContainer"||t.Name.StartsWith("<LayoutSnippets>")||t.FullName=="Terraria.GameContent.Events.BirthdayParty/<>c")))
    File.WriteAllLines(Path.Combine(args[1],t.Name+"."+m.Name+"-"+m.MetadataToken.RID+".il"),new[]{m.FullName}.Concat(m.Body.Variables.Select(v=>"LOCAL "+v.Index+" "+v.VariableType.FullName)).Concat(m.Body.Instructions.Select(i=>i.ToString())));
  }
  foreach(var t in a.MainModule.Types.SelectMany(All))foreach(var method in t.Methods.Where(m=>m.HasBody)){
   bool writer=method.Body.Instructions.Any(i=>i.Operand is FieldReference f&&f.Name=="BestiaryDB"&&i.OpCode.Name=="stsfld");
   bool bestiary=t.Name=="BestiaryDatabaseNPCsPopulator"||t.Name=="BestiaryDatabase"||t.Name=="BestiaryUnlockProgressReport";
   if(writer||bestiary)File.WriteAllLines(Path.Combine(args[1],t.Name+"."+method.Name+"-"+method.MetadataToken.RID+".il"),new[]{method.FullName}.Concat(method.Body.Instructions.Select(i=>i.ToString())));
  }
  foreach(var resource in a.MainModule.Resources.OfType<EmbeddedResource>().Where(r=>r.Name.Contains("ReLogic")&&r.Name.EndsWith(".dll")))
   File.WriteAllBytes(Path.Combine(args[1],"ReLogic.dll"),resource.GetResourceData());
  Console.WriteLine("Fresh desktop method/field dump complete.");
 }
}
