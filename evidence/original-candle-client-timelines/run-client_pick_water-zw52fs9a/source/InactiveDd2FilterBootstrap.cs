// Ordinary no-DD2-event fixture. Registers original inactive Filter objects;
// no shader Apply/Load/GPU path, and no DD2Event/Time method modification.
using System;
using System.Reflection;
public static class InactiveDd2FilterBootstrap {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static object Call(Type t,object o,string name,params object[] args){return t.InvokeMember(name,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,args);}
 public static void Init(){
  var game=typeof(Terraria.Main).Assembly;
  var filters=game.GetType("Terraria.Graphics.Effects.Filters",true);
  var scene=filters.GetField("Scene",F).GetValue(null);
  var shaderType=game.GetType("Terraria.Graphics.Shaders.ScreenShaderData",true);
  var filterType=game.GetType("Terraria.Graphics.Effects.Filter",true);
  var priorityType=game.GetType("Terraria.Graphics.Effects.EffectPriority",true);
  // Same order/parameters as ScreenEffectInitializer.Load IL053b..05c7.
  foreach(var key in new[]{"CrystalDestructionColor","CrystalDestructionVortex","CrystalWin"}){
   var shader=Activator.CreateInstance(shaderType,F,null,new object[]{"Filter"+key},null);
   if(key=="CrystalDestructionColor"){
    Call(shaderType,shader,"UseColor",1f,0f,.75f);
    Call(shaderType,shader,"UseIntensity",1f);
    Call(shaderType,shader,"UseOpacity",.8f);
   }
   // First seed Images/Misc/noise as a real-sized Loaded Asset in Main.Assets.
   if(key=="CrystalDestructionVortex")Call(shaderType,shader,"UseImage","Images/Misc/noise",0,null);
   var filter=Activator.CreateInstance(filterType,F,null,new object[]{shader,Enum.ToObject(priorityType,4)},null);
   Call(scene.GetType(),scene,"set_Item",key,filter);
  }
  var moonShaderType=game.GetType("Terraria.GameContent.Shaders.MoonLordScreenShaderData",true);
  var moonShader=Activator.CreateInstance(moonShaderType,F,null,new object[]{"FilterMoonLordShake",false},null);
  var moonFilter=Activator.CreateInstance(filterType,F,null,new object[]{moonShader,Enum.ToObject(priorityType,4)},null);
  Call(scene.GetType(),scene,"set_Item","MoonLordShake",moonFilter);

 }
}
