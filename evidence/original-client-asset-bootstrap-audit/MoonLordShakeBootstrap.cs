// Original ScreenEffectInitializer.Load IL0208..0223, ordinary inactive state.
using System;
using System.Reflection;
public static class MoonLordShakeBootstrap {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 public static void Init(){
  var game=typeof(Terraria.Main).Assembly;
  var scene=game.GetType("Terraria.Graphics.Effects.Filters",true).GetField("Scene",F).GetValue(null);
  var shaderType=game.GetType("Terraria.GameContent.Shaders.MoonLordScreenShaderData",true);
  var shader=Activator.CreateInstance(shaderType,F,null,new object[]{"FilterMoonLordShake",false},null);
  var priority=Enum.ToObject(game.GetType("Terraria.Graphics.Effects.EffectPriority",true),4);
  var filter=Activator.CreateInstance(game.GetType("Terraria.Graphics.Effects.Filter",true),F,null,new object[]{shader,priority},null);
  scene.GetType().InvokeMember("set_Item",F|BindingFlags.InvokeMethod,null,scene,new object[]{"MoonLordShake",filter});
 }
}
