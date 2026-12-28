using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework.Graphics;
static class AssetProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game,relogic;static Type main;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static string Error(Exception e)=>e.InnerException==null?e.GetType().Name+": "+e.Message:Error(e.InnerException);
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));relogic=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"ReLogic.dll"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"netMode",0);
  var repoType=relogic.GetType("ReLogic.Content.AssetRepository",true);var modeType=relogic.GetType("ReLogic.Content.AssetRequestMode",true);
  var repo=Activator.CreateInstance(repoType,F,null,new object[]{null,null,false},null);var request=repoType.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition).MakeGenericMethod(typeof(Texture2D));
  var metadata=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"..","assets.json"))).RootElement;
  var names=new List<string>();var textures=new List<Texture2D>();
  var filterMetadata=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"..","filter-image-assets.json"))).RootElement;
  foreach(var entry in metadata.EnumerateObject().Concat(filterMetadata.EnumerateObject())){
   var asset=request.Invoke(repo,new object[]{entry.Name,Enum.ToObject(modeType,0)});
   if(args[2]!="unloaded"){
    var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",entry.Value.GetProperty("width").GetInt32());S(texture,"<Height>k__BackingField",entry.Value.GetProperty("height").GetInt32());textures.Add(texture);
    asset.GetType().GetProperty("Value",F).SetValue(asset,texture);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));
   }
   names.Add(entry.Name);
  }
  if(args[2]!="missing")S(main,"Assets",repo);
  bool success=false;string error=null;try{RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);success=true;}catch(Exception ex){error=Error(ex);}
  var selections=new List<object>();
  if(success){
   var profiles=(IDictionary)G(G(T("Terraria.GameContent.TownNPCProfiles"),"Instance"),"_townNPCProfiles");
   var getTexture=T("Terraria.GameContent.ITownNPCProfile").GetMethod("GetTextureNPCShouldUse",F);
   foreach(DictionaryEntry entry in profiles)foreach(var variation in Enumerable.Range(0,2))foreach(var alt in new[]{0,1}){
    var npc=Activator.CreateInstance(T("Terraria.NPC"));S(npc,"type",(int)entry.Key);S(npc,"townNpcVariationIndex",variation);S(npc,"altTexture",alt);
    var asset=getTexture.Invoke(entry.Value,new[]{npc});var state=asset.GetType().GetProperty("State",F).GetValue(asset).ToString();var texture=asset.GetType().GetProperty("Value",F).GetValue(asset) as Texture2D;
    selections.Add(new{id=(int)entry.Key,variation,alt,name=(string)asset.GetType().GetProperty("Name",F).GetValue(asset),state,size=texture==null?null:new[]{texture.Width,texture.Height},declared=texture!=null&&textures.Contains(texture)});
   }
  }
  object filterResult=null;
  if(success && args[2]!="unloaded"){
   var scene=G(T("Terraria.Graphics.Effects.Filters"),"Scene");var shaderType=T("Terraria.Graphics.Shaders.ScreenShaderData");var filterType=T("Terraria.Graphics.Effects.Filter");var priorityType=T("Terraria.Graphics.Effects.EffectPriority");var filters=new List<object>();
   foreach(var key in new[]{"MoonLordShake","CrystalDestructionColor","CrystalDestructionVortex","CrystalWin"}){
    var shader=key=="MoonLordShake" ? Activator.CreateInstance(T("Terraria.GameContent.Shaders.MoonLordScreenShaderData"),F,null,new object[]{"FilterMoonLordShake",false},null) : Activator.CreateInstance(shaderType,F,null,new object[]{"Filter"+key},null);
    if(key=="CrystalDestructionVortex")C(shaderType,shader,"UseImage","Images/Misc/noise",0,null);
    if(key=="CrystalDestructionColor"){C(shaderType,shader,"UseColor",1f,0f,.75f);C(shaderType,shader,"UseIntensity",1f);C(shaderType,shader,"UseOpacity",.8f);}
    var filter=Activator.CreateInstance(filterType,F,null,new object[]{shader,Enum.ToObject(priorityType,4)},null);
    if(args[2]!="no-filters")C(scene.GetType(),scene,"set_Item",key,filter);filters.Add(filter);
   }
   S(T("Terraria.GameContent.Events.DD2Event"),"Ongoing",false);bool[] before=filters.Select(q=>(bool)G(q,"Active")).ToArray();string filterError=null;int updates=0;
   try{for(int k=0;k<64;k++){C(T("Terraria.GameContent.Events.DD2Event"),null,"UpdateTime");var shake=C(scene.GetType(),scene,"get_Item","MoonLordShake");if((bool)C(filterType,shake,"IsActive"))throw new Exception("ordinary inactive shake became active");updates++;}}catch(Exception ex){filterError=Error(ex);}
   filterResult=new{priority=Enum.ToObject(priorityType,4).ToString(),before,after=filters.Select(q=>(bool)G(q,"Active")).ToArray(),updates,error=filterError};
  }
  object captureResult=null;
  if(success && args[2]!="unloaded" && args[2]!="no-filters"){
   // Recreate the already-observed Lighting.Initialize dedServ bootstrap holder only.
   // The actual CaptureCamera constructor and all measured getters run dedServ=false.
   S(main,"dedServ",true);var manager=G(T("Terraria.Graphics.Capture.CaptureManager"),"Instance");S(main,"dedServ",false);
   var cameraType=T("Terraria.Graphics.Capture.CaptureCamera");var camera=RuntimeHelpers.GetUninitializedObject(cameraType);GC.SuppressFinalize(camera);
   S(camera,"_captureLock",new object());S(camera,"_renderQueue",Activator.CreateInstance(Field(cameraType,"_renderQueue").FieldType));S(cameraType,"CameraExists",true);S(main,"CaptureModeDisabled",true);S(manager,"_camera",camera);
   var queries=new List<bool>();for(int k=0;k<64;k++)queries.Add((bool)C(manager.GetType(),manager,"get_IsCapturing"));
   S(camera,"_activeSettings",Activator.CreateInstance(T("Terraria.Graphics.Capture.CaptureSettings")));var activeCounterexample=(bool)C(manager.GetType(),manager,"get_IsCapturing");S(camera,"_activeSettings",null);var inactiveAfter=(bool)C(manager.GetType(),manager,"get_IsCapturing");
   captureResult=new{projection="managed initial state only; no GPU constructor",exactFields=new[]{"_captureLock=new object()","_renderQueue=new Queue<CaptureChunk>()","_activeSettings=null","GPU fields=null","CameraExists=true","CaptureModeDisabled=true"},getterPatched=false,fullCameraConstructorInvoked=false,dedServ=(bool)G(main,"dedServ"),disabled=(bool)G(main,"CaptureModeDisabled"),cameraExists=(bool)G(cameraType,"CameraExists"),cameraNonNull=G(manager,"_camera")!=null,queries,activeCounterexample,inactiveAfter};
  }
  var assets=(IDictionary)G(repo,"_assets");var states=new List<object>();foreach(DictionaryEntry p in assets){var asset=p.Value;var value=asset.GetType().GetProperty("Value",F).GetValue(asset);var tex=value as Texture2D;states.Add(new{name=(string)p.Key,state=asset.GetType().GetProperty("State",F).GetValue(asset).ToString(),size=tex==null?null:new[]{tex.Width,tex.Height}});}
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{sha256=args[1],mode=args[2],dedServ=(bool)G(main,"dedServ"),declared=names.Count,success,error,selections,filterResult,captureResult,assets=states});Console.WriteLine(JsonSerializer.Serialize(new{success,error,declared=names.Count,cached=assets.Count}));
 }
}
