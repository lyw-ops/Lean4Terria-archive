using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Newtonsoft.Json.Linq;
public static class WeatherProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object instance;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v){var f=Field(t,n);if(v!=null&&f.FieldType!=v.GetType()&&f.FieldType.IsPrimitive)v=Convert.ChangeType(v,f.FieldType);f.SetValue(null,v);}
 static void S(object o,string n,object v){var f=Field(o.GetType(),n);if(v!=null&&f.FieldType!=v.GetType()&&f.FieldType.IsPrimitive)v=Convert.ChangeType(v,f.FieldType);f.SetValue(o,v);}
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,string n,params object[] a){var m=t.GetMethods(F).Single(m=>m.Name==n&&m.GetParameters().Length==a.Length);try{return m.Invoke(m.IsStatic?null:instance,a);}catch(TargetInvocationException e){foreach(var f in new System.Diagnostics.StackTrace(e.InnerException,true).GetFrames())Console.Error.WriteLine("FRAME "+f.GetMethod()+" IL="+f.GetILOffset().ToString("x")+" native="+f.GetNativeOffset().ToString("x"));throw;}}
 static object Rng(){var r=G(main,"rand");return new{table=(int[])((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static object Enc(object v)=>v is float f?new{bits=BitConverter.SingleToUInt32Bits(f)}:v is double d?new{bits=BitConverter.DoubleToUInt64Bits(d)}:v;
 static string[] fields={"windSpeedTarget","windSpeedCurrent","windCounter","extremeWindCounter","weatherCounter","cloudBGActive","cloudBGAlpha","cloudAlpha","numClouds","numCloudsTemp","thunderDelay","thunderDistance","thunderSkipSound","lightning","lightningSpeed","lightningDecay","render","renderCount","mapDelay","maxRaining"};
 static object Snapshot(){var d=new Dictionary<string,object>();foreach(var name in fields)d.Add(name,Enc(G(main,name)));d.Add("random",Rng());var a=(Rectangle)C(main,"GetAreaToLight");d.Add("area",new[]{a.X,a.Y,a.Width,a.Height});var lighting=T("Terraria.Lighting");var engine=G(lighting,"_activeEngine");d.Add("lightingPhase",Convert.ToInt32(G(engine,"_state")));return d;}
 record Input(string action="UpdateWeather",int seed=42,int life=400,int net=0,bool menu=false,bool dedicated=false,int background=0,bool selected=true,bool playUnfocused=false,bool freezeWind=false,bool lantern=false,float wind=0.3f,float current=0.1f,int windCounter=100000,int extreme=20,int weatherCounter=100000,float rainStrength=0f,float cloudBG=-1000f,float cloudBGAlpha=0f,float alpha=0f,int clouds=70,int pending=70,int thunderDelay=0,int thunderDistance=0,bool thunderSkip=false,float lightning=0f,float lightningSpeed=0f,float lightningDecay=.01f,bool storm=false,bool flashy=true,float shimmer=0f,float atmo=1f,float graveyard=0f,bool remix=false,float centerX=1600f,float centerY=1600f,int centerTileY=100,float cameraX=1600f,float cameraY=1600f,int cameraWidth=320,int cameraHeight=240,int dayRate=1,bool raining=false,bool force=false,bool skipSound=false);
 static void Init(Input x){
  foreach(var pair in new Dictionary<string,object>{{"dayRate",x.dayRate},{"raining",x.raining},{"netMode",x.net},{"gameMenu",x.menu},{"dedServ",x.dedicated},{"maxTilesX",4200},{"maxTilesY",1200},{"worldSurface",350d},{"rockLayer",600d},{"screenPosition",new Vector2(x.cameraX,x.cameraY)},{"screenWidth",x.cameraWidth},{"screenHeight",x.cameraHeight},{"windSpeedTarget",x.wind},{"windSpeedCurrent",x.current},{"windCounter",x.windCounter},{"extremeWindCounter",x.extreme},{"weatherCounter",x.weatherCounter},{"maxRaining",x.rainStrength},{"cloudBGActive",x.cloudBG},{"cloudBGAlpha",x.cloudBGAlpha},{"cloudAlpha",x.alpha},{"numClouds",x.clouds},{"numCloudsTemp",x.pending},{"thunderDelay",x.thunderDelay},{"thunderDistance",x.thunderDistance},{"thunderSkipSound",x.thunderSkip},{"lightning",x.lightning},{"lightningSpeed",x.lightningSpeed},{"lightningDecay",x.lightningDecay},{"_shouldUseStormMusic",x.storm},{"FlashyEffectsWorld",x.flashy},{"shimmerAlpha",x.shimmer},{"atmo",x.atmo},{"GraveyardVisualIntensity",x.graveyard},{"remixWorld",x.remix},{"SettingPlayWhenUnfocused",x.playUnfocused},{"render",false},{"mapEnabled",false},{"mapDelay",100000},{"myPlayer",1}})S(main,pair.Key,pair.Value);
  var players=(Array)G(main,"player");for(int i=0;i<players.Length;i++){var pl=players.GetValue(i);if(pl==null){pl=N(T("Terraria.Player"));players.SetValue(pl,i);}S(pl,"active",i==1);if(i==1){S(pl,"whoAmI",1);S(pl,"statLifeMax",x.life);S(pl,"statLifeMax2",x.life);S(pl,"position",new Vector2(x.centerX,x.centerY));}}
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var n=npcs.GetValue(i);if(n==null){n=N(T("Terraria.NPC"));npcs.SetValue(n,i);}S(n,"active",false);}
  var scene=N(T("Terraria.SceneMetrics"));S(scene,"<Center>k__BackingField",new Vector2(x.centerX,x.centerY));S(scene,"<TileCenter>k__BackingField",new Point((int)(x.centerX/16),x.centerTileY));S(main,"_playerSceneMetrics",scene);S(main,"_cameraSceneMetrics",N(T("Terraria.SceneMetrics")));S(main,"_usingSeparateCameraSceneMetrics",false);
  S(T("Terraria.FocusHelper"),"IsSelectedApplication",x.selected);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",false);
  var powers=G(T("Terraria.GameContent.Creative.CreativePowerManager"),"Instance");var power=powers.GetType().GetMethods(F).Single(m=>m.Name=="GetPower"&&m.IsGenericMethodDefinition).MakeGenericMethod(T("Terraria.GameContent.Creative.CreativePowers+FreezeWindDirectionAndStrength")).Invoke(powers,null);S(power,"<Enabled>k__BackingField",x.freezeWind);
  var lantern=T("Terraria.GameContent.Events.LanternNight");S(lantern,"ManualLanterns",x.lantern);S(lantern,"GenuineLanterns",false);
  var matrix=N(Field(main,"GameViewMatrix").FieldType,new object[]{null});S(matrix,"_viewport",new Microsoft.Xna.Framework.Graphics.Viewport(0,0,x.cameraWidth,x.cameraHeight));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",Vector2.One);S(matrix,"_translation",Vector2.Zero);S(main,"GameViewMatrix",matrix);
  var lighting=T("Terraria.Lighting");var engine=G(lighting,"NewEngine");C(lighting,"set_Mode",Enum.ToObject(T("Terraria.Graphics.Light.LightMode"),3));C(lighting,"Initialize");
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),x.seed));
 }
 static object ObjCall(object o,string name,params object[] args)=>o.GetType().InvokeMember(name,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,args);
 static void Resources(string root){
  var re=typeof(Microsoft.Xna.Framework.Vector2).Assembly;var repoType=T("Terraria.Main").GetField("Assets",F).FieldType.Assembly.GetType("ReLogic.Content.AssetRepository",true);var repo=N(repoType,null,null,false);var mode=repoType.Assembly.GetType("ReLogic.Content.AssetRequestMode",true);var request=repoType.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition).MakeGenericMethod(typeof(Texture2D));
  var data=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"assets.json")));foreach(var e in data.RootElement.EnumerateObject()){var asset=request.Invoke(repo,new object[]{e.Name,Enum.ToObject(mode,0)});var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",e.Value.GetProperty("width").GetInt32());S(texture,"<Height>k__BackingField",e.Value.GetProperty("height").GetInt32());asset.GetType().GetProperty("Value",F).SetValue(asset,texture);asset.GetType().GetProperty("State",F).SetValue(asset,Enum.Parse(asset.GetType().GetProperty("State",F).PropertyType,"Loaded"));}S(main,"Assets",repo);
  var filters=T("Terraria.Graphics.Effects.Filters");var scene=G(filters,"Scene");var screen=T("Terraria.Graphics.Shaders.ScreenShaderData");var filter=T("Terraria.Graphics.Effects.Filter");var priority=T("Terraria.Graphics.Effects.EffectPriority");
  foreach(var key in new[]{"CrystalDestructionColor","CrystalDestructionVortex","CrystalWin"}){var shader=N(screen,"Filter"+key);if(key=="CrystalDestructionColor"){ObjCall(shader,"UseColor",1f,0f,.75f);ObjCall(shader,"UseIntensity",1f);ObjCall(shader,"UseOpacity",.8f);}if(key=="CrystalDestructionVortex")ObjCall(shader,"UseImage","Images/Misc/noise",0,null);ObjCall(scene,"set_Item",key,N(filter,shader,Enum.ToObject(priority,4)));}
  var moon=N(T("Terraria.GameContent.Shaders.MoonLordScreenShaderData"),"FilterMoonLordShake",false);ObjCall(scene,"set_Item","MoonLordShake",N(filter,moon,Enum.ToObject(priority,4)));
  var sky=G(T("Terraria.Graphics.Effects.SkyManager"),"Instance");var slime=N(T("Terraria.GameContent.Skies.SlimeSky"));ObjCall(sky,"set_Item","Slime",slime);ObjCall(slime,"OnLoad");
  var fontData=JObject.Parse(File.ReadAllText(Path.Combine(root,"font.json")));var reLogic=repoType.Assembly;var fontType=reLogic.GetType("ReLogic.Graphics.DynamicSpriteFont",true);var pageType=reLogic.GetType("ReLogic.Graphics.FontPage",true);var pages=Array.CreateInstance(pageType,fontData["pages"].Count());int pageIndex=0;
  Rectangle Rect(JToken j)=>new Rectangle((int)j[0],(int)j[1],(int)j[2],(int)j[3]);float Bits(JToken j)=>BitConverter.UInt32BitsToSingle((uint)j);
  foreach(var page in fontData["pages"]){var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",(int)page["texture"]["width"]);S(texture,"<Height>k__BackingField",(int)page["texture"]["height"]);pages.SetValue(N(pageType,texture,page["glyphs"].Select(Rect).ToList(),page["padding"].Select(Rect).ToList(),page["chars"].Select(c=>((string)c)[0]).ToList(),page["kerning"].Select(v=>new Vector3(Bits(v[0]),Bits(v[1]),Bits(v[2]))).ToList()),pageIndex++);}
  var font=N(fontType,Bits(fontData["spacing_bits"]),(int)fontData["line_spacing"],((string)fontData["default"])[0]);fontType.GetMethod("SetPages",F).Invoke(font,new object[]{pages});var mouse=Field(T("Terraria.GameContent.FontAssets"),"MouseText");var fontAsset=N(mouse.FieldType,"Fonts/Mouse_Text");fontAsset.GetType().GetProperty("Value",F).SetValue(fontAsset,font);fontAsset.GetType().GetProperty("State",F).SetValue(fontAsset,Enum.Parse(fontAsset.GetType().GetProperty("State",F).PropertyType,"Loaded"));mouse.SetValue(null,fontAsset);
 }
 static bool observing;static List<object> observations=new();static List<int> entropy=new();
 public static void ObserveSound(int type,Vector2 p,int style,float pitch){if(observing)observations.Add(new{kind="sound",type,position=new[]{BitConverter.SingleToUInt32Bits(p.X),BitConverter.SingleToUInt32Bits(p.Y)},style,pitch=BitConverter.SingleToUInt32Bits(pitch),random=Rng()});}
 public static void ObserveLight(Rectangle a){if(observing)observations.Add(new{kind="light",area=new[]{a.X,a.Y,a.Width,a.Height},random=Rng()});}
 public static void ObserveLightning(bool force,bool skip){if(observing)observations.Add(new{kind="lightning",force,skip,random=Rng()});}
 public static void ObserveReset(bool extreme){if(observing)observations.Add(new{kind="reset",extreme,random=Rng()});}
 public static void ObserveGuid(int hash){if(observing)entropy.Add(hash);}
 public static void ObserveSync(int type){if(observing&&type==7)observations.Add(new{kind="sync",random=Rng()});}
 record TraceSpec(string name,Input input,int steps,string[] actions=null);
 static object Run(Input x){Init(x);return Step(x);}
 static object Step(Input x){observations=new();entropy=new();var before=Snapshot();observing=true;if(x.action=="NewLightning")C(main,"NewLightning",x.force,x.skipSound);else if(x.action=="updateCloudLayer")C(main,"updateCloudLayer");else C(main,"UpdateWeather",new GameTime(),x.background);observing=false;return new{input=x,before,after=Snapshot(),observations,entropy};}
 public static void Main(string[] args){var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,File.Exists(Path.Combine(root,"Terraria.observed.exe"))?"Terraria.observed.exe":"Terraria.exe"));main=T("Terraria.Main");if(File.Exists(Path.Combine(root,"observation-cil-diff.json"))){var declared=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"observation-cil-diff.json"))).RootElement.GetProperty("executedSha256").GetString();var actual=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(game.Location))).ToLowerInvariant();if(actual!=declared)throw new Exception("observer assembly was not actually loaded: "+game.Location);}
Console.WriteLine("LOADED "+game.Location+" NEWLIGHTNING_IL "+main.GetMethod("NewLightning",F).GetMethodBody().GetILAsByteArray().Length+" PROBE "+typeof(WeatherProbe).Assembly.Location);S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  var powersType=T("Terraria.GameContent.Creative.CreativePowerManager");var powers=G(powersType,"Instance");if(powers==null){powers=N(powersType);S(powersType,"Instance",powers);}powersType.GetMethod("Initialize",F).Invoke(powers,null);powersType.GetMethod("Reset",F).Invoke(powers,null);
  C(main,"set_GameMode",0);
  C(T("Terraria.Lang"),"InitializeLegacyLocalization");
  ObjCall(G(T("Terraria.Localization.LanguageManager"),"Instance"),"SetLanguage",1);
  S(main,"PylonSystem",N(T("Terraria.GameContent.TeleportPylonsSystem")));
  S(main,"maxTilesX",4200);S(main,"maxTilesY",1200);S(main,"worldSurface",350d);S(main,"screenWidth",1920);S(main,"screenHeight",1080);Resources(root);
  S(main,"dedServ",true);C(main,"Initialize_TileAndNPCData1");
  var tiles=Array.CreateInstance(T("Terraria.Tile"),4200,1200);for(int xx=0;xx<360;xx++)for(int yy=0;yy<360;yy++)tiles.SetValue(N(T("Terraria.Tile")),xx,yy);S(main,"tile",tiles);
  var manager=N(T("Terraria.Graphics.Capture.CaptureManager"));S(T("Terraria.Graphics.Capture.CaptureManager"),"Instance",manager);var cap=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureCamera"));GC.SuppressFinalize(cap);S(cap,"_captureLock",new object());S(cap,"_renderQueue",N(Field(cap.GetType(),"_renderQueue").FieldType));S(manager,"_camera",cap);S(T("Terraria.Graphics.Capture.CaptureCamera"),"CameraExists",true);S(main,"CaptureModeDisabled",true);
  var buffers=(Array)G(T("Terraria.NetMessage"),"buffer");for(int i=0;i<buffers.Length;i++)if(buffers.GetValue(i)==null)buffers.SetValue(N(T("Terraria.MessageBuffer")),i);
  var rows=new List<object>();using var partial=new StreamWriter(new FileStream(Path.Combine(root,"rows.ndjson"),FileMode.CreateNew));partial.AutoFlush=true;
  if(args.Length>2 && JsonDocument.Parse(File.ReadAllText(args[2])).RootElement.ValueKind==JsonValueKind.Object){
   var plans=JsonSerializer.Deserialize<List<TraceSpec>>(JsonDocument.Parse(File.ReadAllText(args[2])).RootElement.GetProperty("traces").GetRawText());var traces=new List<object>();int total=0;
   foreach(var plan in plans){Init(plan.input);var steps=new List<object>();for(int step=0;step<plan.steps;step++){var x=plan.input with {action=plan.actions==null?plan.input.action:plan.actions[step%plan.actions.Length]};var row=Step(x);steps.Add(row);partial.WriteLine(JsonSerializer.Serialize(new{trace=plan.name,step,row}));total++;}traces.Add(new{plan.name,input=plan.input,rows=steps});Console.WriteLine("TRACE "+plan.name+" "+plan.steps);}
   using var f=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(f,new{sourceSha256=args[1],executedSha256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(game.Location))).ToLowerInvariant(),observed=File.Exists(Path.Combine(root,"observation-cil-diff.json")),scope="continuous complete original methods; initial declared fixture; no reinitialization between trace rows; no GPU window",traces});Console.WriteLine("CAPTURED "+total);return;
  }
  var inputs=JsonSerializer.Deserialize<List<Input>>(File.ReadAllText(args[2]));
  int index=0;foreach(var x in inputs){Console.WriteLine(index+++" "+x.action+" "+x.life+" "+x.alpha+" "+x.seed);var row=Run(x);rows.Add(row);partial.WriteLine(JsonSerializer.Serialize(row));}

  using var file=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(file,new{sourceSha256=args[1],executedSha256=Convert.ToHexString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(game.Location))).ToLowerInvariant(),observed=File.Exists(Path.Combine(root,"observation-cil-diff.json")),scope="complete native methods; initial reflection fixture; no GPU window",rows});Console.WriteLine("CAPTURED "+rows.Count);
 }
}
