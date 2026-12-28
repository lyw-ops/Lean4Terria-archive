using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
static class AssetPatch {
 static void Main(string[] args){
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters{InMemory=true});
  foreach(var t in module.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody)){
   bool profile=t.FullName.Contains("Profiles")||t.FullName=="Terraria.GameContent.TownNPCProfiles";
   bool assets=m.Body.Instructions.Any(i=>i.Operand is FieldReference f&&f.DeclaringType.FullName=="Terraria.Main"&&f.Name=="Assets");
   bool effect=m.Name.StartsWith("UpdateTime")||t.FullName.StartsWith("Terraria.Graphics.Capture.")||t.FullName.StartsWith("Terraria.Graphics.Effects.")||t.FullName.Contains("ScreenEffectInitializer")||t.FullName.EndsWith("ScreenShaderData")||t.FullName=="Terraria.Graphics.Shaders.ShaderData"||(t.FullName=="Terraria.GameContent.Events.DD2Event"&&m.Name=="UpdateTime");
   if(!profile&&!assets&&!effect&&!(t.FullName=="Terraria.Main"&&m.Name=="LoadNPC")&&!(t.FullName=="Terraria.NPC"&&new[]{"FindFrame","UpdateNPC"}.Contains(m.Name)))continue;
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+"."+m.Name+"-"+m.MetadataToken.ToInt32()+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);
  }
  using(var server=ModuleDefinition.ReadModule(Path.Combine(Path.GetDirectoryName(args[1]),"vanilla-server.exe"))){
   foreach(var m in server.GetType("Terraria.NPC").Methods.Where(m=>m.HasBody&&new[]{"FindFrame","UpdateNPC"}.Contains(m.Name))){using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),"server-NPC."+m.Name+".il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}
  }
  using(var server=ModuleDefinition.ReadModule(Path.Combine(Path.GetDirectoryName(args[1]),"vanilla-server.exe"))){
   var gameStub=server.GetType("Terraria.Server.Game");if(gameStub!=null)foreach(var m in gameStub.Methods.Where(m=>m.HasBody&&m.Name=="get_GraphicsDevice")){using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),"server-Game.get_GraphicsDevice.il"));w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}
  }
  var parityDir=Path.Combine(Path.GetDirectoryName(args[1]),"parity-cil");Directory.CreateDirectory(parityDir);
  bool Wanted(TypeDefinition t,MethodDefinition m)=>
   (t.FullName=="Terraria.Graphics.Capture.CaptureManager"&&new[]{".ctor",".cctor","get_IsCapturing"}.Contains(m.Name))||
   (t.FullName=="Terraria.Graphics.Capture.CaptureCamera"&&new[]{".ctor","get_IsCapturing"}.Contains(m.Name))||
   (t.FullName=="Terraria.Main"&&m.Name=="UpdateSceneMetrics")||
   (t.FullName=="Terraria.Graphics.Light.LightingEngine"&&m.Name=="ProcessArea")||
   (t.FullName=="Terraria.SceneMetrics"&&new[]{"Scan","ScanTiles","AddPlayerEffects"}.Contains(m.Name))||
   (t.FullName=="Terraria.Graphics.Effects.Filter"&&new[]{".ctor","IsActive","Deactivate"}.Contains(m.Name))||
   (t.FullName=="Terraria.Graphics.Shaders.ScreenShaderData"&&m.Name==".ctor")||
   (t.FullName=="Terraria.GameContent.Shaders.MoonLordScreenShaderData"&&m.Name==".ctor");
  foreach(var pair in new[]{("desktop",args[0]),("server",Path.Combine(Path.GetDirectoryName(args[1]),"vanilla-server.exe"))}){
   using var original=ModuleDefinition.ReadModule(pair.Item2);foreach(var t in original.GetTypes())foreach(var m in t.Methods.Where(m=>m.HasBody&&Wanted(t,m))){
    using var w=new StreamWriter(Path.Combine(parityDir,pair.Item1+"-"+t.Name+"."+m.Name+"-"+m.Parameters.Count+".cil"));w.WriteLine(m.FullName);w.WriteLine("locals "+string.Join(";",m.Body.Variables.Select(v=>v.VariableType.FullName)));w.WriteLine("initLocals "+m.Body.InitLocals+" maxStack "+m.Body.MaxStackSize);foreach(var i in m.Body.Instructions)w.WriteLine(i);foreach(var h in m.Body.ExceptionHandlers)w.WriteLine("EH "+h.HandlerType+" "+h.CatchType+" try "+h.TryStart?.Offset+".."+h.TryEnd?.Offset+" handler "+h.HandlerStart?.Offset+".."+h.HandlerEnd?.Offset);
   }
  }
  using var relogic=ModuleDefinition.ReadModule(Path.Combine(Path.GetDirectoryName(args[1]),"ReLogic.dll"));
  foreach(var t in relogic.GetTypes().Where(t=>t.FullName=="ReLogic.Content.AssetRepository"||t.FullName=="ReLogic.Content.Asset`1"||t.FullName=="ReLogic.Content.AssetRequestMode")){
   using var w=new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]),t.Name+".metadata"));foreach(var f in t.Fields)w.WriteLine(f.FullName+(f.HasConstant?"="+f.Constant:""));foreach(var p in t.Properties)w.WriteLine(p.FullName);
   foreach(var m in t.Methods.Where(m=>m.HasBody)){w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions)w.WriteLine(i);}
  }
  using var output=new FileStream(args[1],FileMode.CreateNew);module.Write(output);
 }
}
