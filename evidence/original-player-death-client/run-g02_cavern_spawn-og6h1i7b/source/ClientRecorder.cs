using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using Microsoft.Xna.Framework.Audio;
using Newtonsoft.Json;
using Newtonsoft.Json.Linq;
using Terraria;
public static partial class ClientRecorder {
 const BindingFlags F=BindingFlags.Static|BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic;
 static StreamWriter output;
 static Dictionary<SoundEffect,string> effectNames=new Dictionary<SoundEffect,string>();
 static Dictionary<SoundEffectInstance,string> instanceNames=new Dictionary<SoundEffectInstance,string>();
 // coverage supplement (Claude, 2026-11-19): every instance gets a process-unique id; create / play / stop / dispose are logged in order
 static Dictionary<SoundEffectInstance,int> instanceIds=new Dictionary<SoundEffectInstance,int>();static Dictionary<string,int> lastInstanceOfAsset=new Dictionary<string,int>();static int nextInstanceId=0;
 public static SoundEffectInstance AudioCreate(SoundEffect effect){var instance=(SoundEffectInstance)FormatterServices.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(instance);Field(typeof(SoundEffectInstance),"probeState").SetValue(instance,2);instanceNames.Add(instance,effectNames[effect]);int id=nextInstanceId++;instanceIds.Add(instance,id);lastInstanceOfAsset[effectNames[effect]]=id;if(output!=null)Write(new{kind="audioOp",tick,phase,soundSequence,op="create",instance=id,asset=effectNames[effect]});return instance;}
 public static void AudioOp(SoundEffectInstance instance,int code){if(output==null)return;int id;if(!instanceIds.TryGetValue(instance,out id))id=-1;string asset;instanceNames.TryGetValue(instance,out asset);Write(new{kind="audioOp",tick,phase,soundSequence,op=code==10?"play":code==11?"stop":code==12?"pause":code==13?"resume":"dispose",instance=id,asset});}
 // death supplement (Claude, 2026-11-19): who asked for a sound; the active projectiles in every snapshot
 static string Callers(){var frames=new System.Diagnostics.StackTrace(2,false).GetFrames();return frames==null?"":string.Join(" < ",frames.Take(7).Select(f=>{var m=f.GetMethod();return m==null?"?":(m.DeclaringType==null?"":m.DeclaringType.Name+".")+m.Name;}));}
 static object Projectiles(){return Enumerable.Range(0,1000).Where(i=>Main.projectile[i]!=null&&Main.projectile[i].active).Select(i=>{var q=Main.projectile[i];return (object)new{slot=i,q.type,position=V(q.position),velocity=V(q.velocity),rotation=U(q.rotation),q.timeLeft,q.direction,q.owner,q.width,q.height};}).ToArray();}
 static object Signs(){return Enumerable.Range(0,Main.sign.Length).Where(i=>Main.sign[i]!=null&&Main.sign[i].text!=null).Select(i=>(object)new{slot=i,Main.sign[i].x,Main.sign[i].y,Main.sign[i].text}).ToArray();}
 // the localized death texts as the original holds them, in the order RandomFromCategory indexes them
 static object DeathTexts(){try{var lm=Terraria.Localization.LanguageManager.Instance;var grouped=(System.Collections.IDictionary)Field(typeof(Terraria.Localization.LanguageManager),"_categoryGroupedKeys").GetValue(lm);var generic=((System.Collections.IEnumerable)grouped["DeathTextGeneric"]).Cast<string>().Select(k=>Terraria.Localization.Language.GetTextValue(k.StartsWith("DeathTextGeneric.")?k:"DeathTextGeneric."+k)).ToArray();var named=new Dictionary<string,string>();foreach(var stem in new[]{"Fell_","Drowned_","Lava_","Suffocated_","Burned_"})for(int i=1;i<=9;i++){string key="DeathText."+stem+i;if(Terraria.Localization.Language.Exists(key))named[key]=Terraria.Localization.Language.GetTextValue(key);}foreach(var key in new[]{"DeathText.Default","DeathText.Slain","DeathText.Stabbed","DeathText.Poisoned","DeathSource.NPC"})named[key]=Terraria.Localization.Language.GetTextValue(key);return new{generic,named,date=DateTime.Now.ToString("MMMM d, yyy"),playerName=Main.player[Main.myPlayer].name,worldName=Main.worldName};}catch(Exception e){return new{error=e.ToString()};}}
 static object StyleRng(){return RngOf(Field(typeof(Terraria.Audio.SoundStyle),"_random").GetValue(null));}
 static object ReadySound(Type assetType,string name){var a=Activator.CreateInstance(assetType,F,null,new object[]{name},null);var effect=(SoundEffect)FormatterServices.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);effectNames.Add(effect,name);assetType.GetProperty("Value",F).SetValue(a,effect,null);var state=assetType.GetProperty("State",F);state.SetValue(a,Enum.Parse(state.PropertyType,"Loaded"),null);return a;}
 static void AudioInit(Type engine){var type=typeof(Main).Assembly.GetType("Terraria.Audio.LegacySoundPlayer");var legacy=FormatterServices.GetUninitializedObject(type);var layout=JObject.Parse(File.ReadAllText(Path.Combine(Path.GetDirectoryName(typeof(Main).Assembly.Location),"sound-array-layout.json")));
  foreach(var field in type.GetFields(F).Where(f=>!f.IsStatic)){var t=field.FieldType;
   if(t.IsArray){var element=t.GetElementType();if(element==typeof(SoundEffectInstance)||element.IsGenericType&&element.GetGenericArguments()[0]==typeof(SoundEffect)){
    int count;if(layout[field.Name]!=null)count=(int)layout[field.Name];else if(field.Name=="TrackableSounds"||field.Name=="TrackableSoundInstances")count=Convert.ToInt32(typeof(Terraria.ID.SoundID).GetProperty("TrackableLegacySoundCount",F).GetValue(null,null));else throw new InvalidOperationException("unknown native audio array "+field.Name);var array=Array.CreateInstance(element,count);if(element!=typeof(SoundEffectInstance))for(int i=0;i<count;i++)array.SetValue(ReadySound(element,field.Name+":"+i),i);field.SetValue(legacy,array);}}
   else if(t.IsGenericType&&t.GetGenericTypeDefinition().FullName=="ReLogic.Content.Asset`1"&&t.GetGenericArguments()[0]==typeof(SoundEffect))field.SetValue(legacy,ReadySound(t,field.Name));
   else if(t.IsGenericType&&t.GetGenericTypeDefinition()==typeof(List<>))field.SetValue(legacy,Activator.CreateInstance(t));
  }
  Field(engine,"LegacySoundPlayer").SetValue(null,legacy);
  var playerType=typeof(Main).Assembly.GetType("Terraria.Audio.SoundPlayer");Field(engine,"SoundPlayer").SetValue(null,Activator.CreateInstance(playerType,F,null,new object[0],null));
 }

 static int tick;static string phase="initial";static int legacyDepth,soundSequence;
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(object o,string n){var f=o.GetType().GetField(n,F);if(f!=null)return f.GetValue(o);return o.GetType().GetProperty(n,F).GetValue(o,null);}
 static uint U(float f){return BitConverter.ToUInt32(BitConverter.GetBytes(f),0);}
 static uint[] V(Vector2 v){return new[]{U(v.X),U(v.Y)};}
 static void Write(object o){if(output!=null)output.WriteLine(JsonConvert.SerializeObject(o));}
 static object Rng(){return RngOf(Main.rand);}
 static object RngOf(object r){return new{table=((int[])Field(r.GetType(),"SeedArray").GetValue(r)).Clone(),index=Convert.ToInt32(Field(r.GetType(),"inext").GetValue(r))};}
 static object P(int slot){var d=Main.dust[slot];return new{slot,d.active,d.type,position=V(d.position),velocity=V(d.velocity),scale=U(d.scale),rotation=U(d.rotation),d.alpha,d.noGravity,d.noLight,d.firstFrame,fadeIn=U(d.fadeIn),color=d.color.PackedValue,customDataNull=d.customData==null,shaderNull=d.shader==null,frame=new[]{d.frame.X,d.frame.Y,d.frame.Width,d.frame.Height},getAlphaWhite=d.GetAlpha(Color.White).PackedValue};}
 static void TownAssets(string path){var assembly=typeof(ReLogic.Content.Asset<>).Assembly;var repoType=assembly.GetType("ReLogic.Content.AssetRepository");var modeType=assembly.GetType("ReLogic.Content.AssetRequestMode");var repo=Activator.CreateInstance(repoType,F,null,new object[]{null,null,false},null);var request=repoType.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition).MakeGenericMethod(typeof(Texture2D));
  var metadata=JObject.Parse(File.ReadAllText(path));var npcField=typeof(Terraria.GameContent.TextureAssets).GetField("Npc",F);var npcAssets=(Array)npcField.GetValue(null);if(npcAssets==null){npcAssets=Array.CreateInstance(npcField.FieldType.GetElementType(),Convert.ToInt32(Field(typeof(Terraria.ID.NPCID),"Count").GetValue(null)));npcField.SetValue(null,npcAssets);}foreach(var entry in metadata){var asset=request.Invoke(repo,new object[]{entry.Key,Enum.ToObject(modeType,0)});var texture=(Texture2D)FormatterServices.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,(int)entry.Value["width"]);Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,(int)entry.Value["height"]);asset.GetType().GetProperty("Value",F).SetValue(asset,texture,null);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"),null);if(entry.Key.StartsWith("Images/NPC_"))npcAssets.SetValue(asset,int.Parse(entry.Key.Substring(11)));if(entry.Key=="Images/Rain")Field(typeof(Terraria.GameContent.TextureAssets),"Rain").SetValue(null,asset);}
  Field(typeof(Main),"Assets").SetValue(null,repo);Write(new{kind="townAssets",declared=metadata.Count});
 }
 public static void Init(string path,string texturesPath,bool audio,bool dedicated){
  output=new StreamWriter(new FileStream(path,FileMode.CreateNew));output.AutoFlush=true;
  var texField=typeof(Terraria.GameContent.TextureAssets).GetField("Item",F);var assets=(Array)texField.GetValue(null);if(assets==null){assets=Array.CreateInstance(texField.FieldType.GetElementType(),6000);texField.SetValue(null,assets);}
  foreach(var entry in JObject.Parse(File.ReadAllText(texturesPath))){int id=int.Parse(entry.Key);var d=entry.Value;var texture=(Texture2D)FormatterServices.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,(int)d["width"]);Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,(int)d["height"]);var a=Activator.CreateInstance(assets.GetType().GetElementType(),F,null,new object[]{"declared-real-size-"+id},null);a.GetType().GetProperty("Value",F).SetValue(a,texture,null);var state=a.GetType().GetProperty("State",F);if(state!=null&&state.GetSetMethod(true)!=null)state.SetValue(a,Enum.Parse(state.PropertyType,"Loaded"),null);else{var f=a.GetType().GetFields(F).First(v=>v.FieldType.IsEnum&&v.FieldType.Name.Contains("AssetState"));f.SetValue(a,Enum.Parse(f.FieldType,"Loaded"));}assets.SetValue(a,id);}
  TownAssets(Path.Combine(Path.GetDirectoryName(texturesPath),"town-assets.json"));
  var engine=typeof(Terraria.Main).Assembly.GetType("Terraria.Audio.SoundEngine");Field(engine,"<IsAudioSupported>k__BackingField").SetValue(null,audio);if(audio)AudioInit(engine);
  Field(typeof(Main).Assembly.GetType("Terraria.FocusHelper"),"IsSelectedApplication").SetValue(null,true);Main.soundVolume=1f;Main.ambientVolume=1f;Main.maxDustToDraw=6000;Main.gameMenu=false;Main.gamePaused=false;Main.dedServ=dedicated;Main.netMode=0;
  var mapField=Field(typeof(Main),"Map");if(mapField.GetValue(null)==null)mapField.SetValue(null,Activator.CreateInstance(mapField.FieldType,new object[]{Main.maxTilesX,Main.maxTilesY}));
  InactiveDd2FilterBootstrap.Init();
  if(!dedicated)CaptureCameraProjection.Init();
  var torch=typeof(Terraria.ID.TorchID);if(Field(torch,"_lights").GetValue(null)==null)torch.GetMethod("Initialize",F).Invoke(null,null);
  typeof(Terraria.GameContent.ChildSafety).GetField("Disabled",F).SetValue(null,true);
  Write(new{kind="init",styleRandom=StyleRng(),audio,selectedApplication=(bool)Field(typeof(Main).Assembly.GetType("Terraria.FocusHelper"),"IsSelectedApplication").GetValue(null),Main.dedServ,Main.gameMenu,Main.netMode,Main.maxDustToDraw,soundVolume=U(Main.soundVolume),ambientVolume=U(Main.ambientVolume),screenPosition=V(Main.screenPosition),Main.screenWidth,Main.screenHeight,itemObservationMembers=Main.item[0].GetType().GetFields(F).Select(f=>f.Name).Concat(Main.item[0].GetType().GetProperties(F).Select(f=>f.Name)).ToArray(),initialDust=Enumerable.Range(0,6000).Where(i=>Main.dust[i].active).Select(i=>P(i)).ToArray()});
 }
 public static void AdvanceClock(){var f=Field(typeof(Main),"_gameUpdateCount");f.SetValue(null,Convert.ChangeType(Convert.ToUInt64(f.GetValue(null))+1,f.FieldType));}
 public static void Stage(int number,string name){tick=number;phase=name;}
 public static void Phase(int number,string name){tick=number;phase=name;Snapshot();}
 static object Item(int slot){var d=Main.item[slot];var output=new Dictionary<string,object>{{"slot",slot},{"type",Convert.ToInt32(G(d,"type"))},{"stack",Convert.ToInt32(G(d,"stack"))},{"position",V((Vector2)G(d,"position"))},{"velocity",V((Vector2)G(d,"velocity"))},{"width",Convert.ToInt32(G(d,"width"))},{"height",Convert.ToInt32(G(d,"height"))}};foreach(string name in new[]{"timeSinceItemSpawned","grabDelayTime","grabDelayPlayer","grabDelayAllPlayers","enemyGrabDelay","enemyGrabDelayTime","beingGrabbed","wetCount","wet","lavaWet","honeyWet","shimmerWet"})if(d.GetType().GetField(name,F)!=null||d.GetType().GetProperty(name,F)!=null)output.Add(name,G(d,name));return output;}
 static object Player(){var p=Main.player[Main.myPlayer];return new{p.whoAmI,position=V(p.position),velocity=V(p.velocity),p.selectedItem,p.itemTime,p.itemTimeMax,p.itemAnimation,p.itemAnimationMax,p.releaseUseItem,p.controlUseItem,p.statLife,p.statMana,p.dead,p.noThrow,p.respawnTimer,lostCoins=(long)p.lostCoins,p.numberOfDeathsPVE,headVelocity=V(p.headVelocity),bodyVelocity=V(p.bodyVelocity),legVelocity=V(p.legVelocity),headPosition=V(p.headPosition),p.immuneAlpha,p.immune,p.immuneTime,p.showLastDeath,lastDeathPostion=V(p.lastDeathPostion),buffTypes=(int[])p.buffType.Clone(),buffTimes=(int[])p.buffTime.Clone()};}
 public static void Snapshot(){Write(new{kind="snapshot",tick,phase,player=Player(),random=Rng(),styleRandom=StyleRng(),projectiles=Projectiles(),signs=Signs(),density=U(Dust.dCount),items=Enumerable.Range(0,400).Where(i=>(bool)G(Main.item[i],"active")).Select(i=>Item(i)).ToArray(),texts=Main.combatText.Select(TextEntry).ToArray(),dust=Enumerable.Range(0,6000).Where(i=>Main.dust[i].active).Select(i=>P(i)).ToArray(),gores=Gores(),npcs=Npcs(),rain=Rains(),weather=WeatherStatics()});}
 // rain supplement (Claude, 2026-11-19): every active Main.rain drop, and the declared draw-time Main.DrawRain
 static object[] Rains(){return Enumerable.Range(0,Main.rain.Length).Where(i=>Main.rain[i]!=null&&Main.rain[i].active).Select(i=>{var r=Main.rain[i];return (object)new{slot=i,r.type,position=V(r.position),velocity=V(r.velocity),rotation=U(r.rotation),scale=U(r.scale),r.alpha};}).ToArray();}
 public static void DrawRainNow(){
  if(Main.spriteBatch==null){var batch=(SpriteBatch)FormatterServices.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);foreach(var name in new[]{"vertexInfo","textureInfo","spriteInfos","sortedSpriteInfos"}){var f=Field(typeof(SpriteBatch),name);f.SetValue(batch,Array.CreateInstance(f.FieldType.GetElementType(),2048));}typeof(SpriteBatch).GetMethods(F).Single(m=>m.Name=="Begin"&&m.GetParameters().Length==0).Invoke(batch,null);Main.spriteBatch=batch;}
  // DoDraw IL_073a..074d precedes DrawRain (IL_13ff): Main.atmo from the screen centre
  if(weatherRandom!=null)Inv(typeof(Main),null,"UpdateAtmosphereTransparencyToSkyColor",Main.screenPosition.Y+(float)(Main.screenHeight/2));
  var saved=Main.rand;if(weatherRandom!=null)Main.rand=weatherRandom;try{typeof(Main).GetMethod("DrawRain",F).Invoke(Main.instance,null);}finally{if(weatherRandom!=null){weatherRandom=Main.rand;Main.rand=saved;}}}
 // outer-weather supplement (Claude, 2026-11-19): DoUpdate IL_0959..IL_0aab (il/Main.DoUpdate.il) on a declared stream:
 // the unscoped Main.rand of a real frame is not reproducible in this host, so fixtureWeather declares its seed; DrawRain uses it too
 static Terraria.Utilities.UnifiedRandom weatherRandom;
 static object Inv(Type t,object inst,string name,params object[] a){var ms=t.GetMethods(F).Where(m=>m.Name==name&&m.GetParameters().Length==a.Length).ToArray();if(ms.Length!=1)throw new MissingMethodException(t.FullName,name);return ms[0].Invoke(inst,a);}
 static object Sf(Type t,string n){var v=Field(t,n).GetValue(null);if(v is float)return U((float)v);return v;}
 static object WeatherStatics(){var m=typeof(Main);var amb=Field(m,"AmbienceServer").GetValue(null);
  return new{windSpeedTarget=Sf(m,"windSpeedTarget"),windSpeedCurrent=Sf(m,"windSpeedCurrent"),windCounter=Sf(m,"windCounter"),extremeWindCounter=Sf(m,"extremeWindCounter"),weatherCounter=Sf(m,"weatherCounter"),
   numClouds=Sf(m,"numClouds"),numCloudsTemp=Sf(m,"numCloudsTemp"),cloudBGActive=Sf(m,"cloudBGActive"),cloudBGAlpha=Sf(m,"cloudBGAlpha"),cloudAlpha=Sf(m,"cloudAlpha"),maxRaining=Sf(m,"maxRaining"),rainTime=Sf(m,"rainTime"),raining=Sf(m,"raining"),
   lightning=Sf(m,"lightning"),thunderDelay=Sf(m,"thunderDelay"),ambientCounter=Sf(m,"ambientCounter"),ambientWaterfallStrength=Sf(m,"ambientWaterfallStrength"),ambientLavaStrength=Sf(m,"ambientLavaStrength"),ambientLavafallStrength=Sf(m,"ambientLavafallStrength"),
   waterfallPlaying=Sf(m,"_isWaterfallMusicPlaying"),lavafallPlaying=Sf(m,"_isLavafallMusicPlaying"),windyMusic=Sf(m,"_shouldUseWindyDayMusic"),stormMusic=Sf(m,"_shouldUseStormMusic"),
   unpausedUpdateSeed=Convert.ToUInt64(m.GetProperty("UnpausedUpdateSeed",F).GetValue(null,null)).ToString(),ambienceDelay=amb==null?(object)null:Field(amb.GetType(),"_updatesUntilNextAttempt").GetValue(amb),
   waterStyle=Main.waterStyle,zoneRain=Main.SceneMetrics.ZoneRain,surfaceAtmospherics=Main.SceneMetrics.SurfaceAtmospherics,atmo=Sf(m,"atmo"),gfxQuality=Sf(m,"gfxQuality"),shimmerAlpha=Sf(m,"shimmerAlpha"),
   random=weatherRandom==null?null:RngOf(weatherRandom)};}
 public static void WeatherSection(){
  if(weatherRandom==null)throw new Exception("WeatherSection needs fixtureWeather");
  var saved=Main.rand;Main.rand=weatherRandom;var m=typeof(Main);
  try{
   Inv(m,Main.instance,"UpdateWindyDayState");
   if(Main.netMode==2)Main.cloudAlpha=Main.maxRaining;
   if((bool)Inv(m,null,"CanPauseGame"))throw new Exception("fixture frame would pause");
   Main.gamePaused=false;
   var delayed=(System.Collections.ICollection)Field(m,"DelayedProcessesInGame").GetValue(null);if(delayed.Count!=0)throw new Exception("DelayedProcessesInGame not empty");
   var amb=Field(m,"AmbienceServer").GetValue(null);
   if((Main.dedServ||(Main.netMode!=1&&!Main.gameMenu&&!Main.gamePaused))&&amb!=null)Inv(amb.GetType(),amb,"Update");
   var flash=Field(typeof(WorldGen),"BackgroundsCache").GetValue(null);Inv(flash.GetType(),flash,"UpdateFlashValues");
   var golf=Field(m,"LocalGolfState").GetValue(null);Inv(golf.GetType(),golf,"Update");
   if((bool)m.Assembly.GetType("Terraria.FocusHelper").GetProperty("AllowRain",F).GetValue(null,null)&&Main.cloudAlpha>0f)Inv(typeof(Rain),null,"MakeRain");
   if(Main.netMode!=1)Inv(m,Main.instance,"updateCloudLayer");
   for(int i=0;i<Main.dayRate;i++)Inv(m,Main.instance,"UpdateWeather",new GameTime(),i);
   var seed=m.GetProperty("UnpausedUpdateSeed",F);seed.SetValue(null,Inv(typeof(Utils),null,"RandomNextSeed",seed.GetValue(null,null)),null);
   Inv(m,null,"Ambience");
   if(Main.netMode!=2){Inv(m,null,"snowing");Inv(typeof(Terraria.GameContent.Events.Sandstorm),null,"EmitDust");}
  }finally{weatherRandom=Main.rand;Main.rand=saved;}
  Write(new{kind="weather",tick,phase,weather=WeatherStatics()});}
 // night-enemy supplement: the NPC slots as the whole update left them (rows record them right after UpdateNPCs)
 static object[] Npcs(){return Enumerable.Range(0,200).Where(i=>Main.npc[i]!=null&&Main.npc[i].active).Select(i=>{var n=Main.npc[i];return (object)new{slot=i,n.netID,position=V(n.position),velocity=V(n.velocity),n.life,n.homeless,n.homeTileX,n.homeTileY,ai=n.ai.Select(U).ToArray(),n.direction,n.directionY,n.target,n.spriteDirection,oldPosition=V(n.oldPosition),n.justHit};}).ToArray();}
 // night-enemy supplement (Claude, 2026-11-19): every active Main.gore slot after the update
 static object[] Gores(){return Enumerable.Range(0,Main.gore.Length).Where(i=>Main.gore[i]!=null&&Main.gore[i].active).Select(i=>{var g=Main.gore[i];return (object)new{slot=i,g.type,position=V(g.position),velocity=V(g.velocity),rotation=U(g.rotation),scale=U(g.scale),g.alpha,g.timeLeft};}).ToArray();}
 public static void NewDust(Vector2 pos,int width,int height,int type,float sx,float sy,int alpha,Color color,float scale){if(output==null)return;Write(new{kind="dustRequest",tick,phase,position=V(pos),width,height,type,speed=V(new Vector2(sx,sy)),alpha,color=color.PackedValue,scale=U(scale),random=Rng()});}
 public static void DustReturned(int slot){if(output==null)return;Write(new{kind="dustReturn",tick,phase,slot,particle=slot<6000?P(slot):null,random=Rng()});}
 public static void Sound(int type,int x,int y,int style,float volume,float pitch){if(output==null)return;soundSequence++;var lp=Main.player[Main.myPlayer];Write(new{kind="soundRequest",tick,phase,soundSequence,type,x,y,style,volume=U(volume),pitch=U(pitch),random=Rng(),styleRandom=StyleRng(),stack=Callers(),localLife=lp.statLife,localDead=lp.dead,localImmune=lp.immune,localImmuneTime=lp.immuneTime,localVelocity=V(lp.velocity),localLavaCooldown=lp.hurtCooldowns[4]});}
 public static void SoundReturned(SoundEffectInstance sound){if(output==null)return;Write(new{kind="soundReturn",tick,phase,soundSequence,played=sound!=null,instance=sound==null?-1:instanceIds[sound],styleRandom=StyleRng(),asset=sound==null?null:instanceNames[sound],volume=sound==null?0:U((float)G(sound,"probeVolume")),pan=sound==null?0:U((float)G(sound,"probePan")),pitch=sound==null?0:U((float)G(sound,"probePitch")),random=Rng()});}
 public static void BeginLegacy(){if(output!=null)legacyDepth++;}
 public static void EndLegacy(){if(output!=null)legacyDepth--;}
 public static void LegacyException(object error){if(output!=null)Write(new{kind="legacyException",tick,phase,soundSequence,error=error.ToString()});}
 public static void BeginRoll(object random,int low,int high){if(output!=null&&legacyDepth>0)Write(new{kind="soundRandomBefore",tick,phase,soundSequence,low,high,random=RngOf(random)});}
 public static void EndRoll(int value,object random,int low,int high){if(output!=null&&legacyDepth>0)Write(new{kind="soundRandomAfter",tick,phase,soundSequence,low,high,value,random=RngOf(random)});}
 public static void LightEngine(int x,int y,Vector3 color){if(output!=null)Write(new{kind="lightEngine",tick,phase,x,y,rgb=new[]{U(color.X),U(color.Y),U(color.Z)}});}
 public static void LightI(int x,int y,float r,float g,float b){if(output!=null)Write(new{kind="light",tick,phase,overload="rgb",x,y,rgb=new[]{U(r),U(g),U(b)}});}
 static uint[] TorchRgb(int torch,float amount){var args=new object[]{torch,0f,0f,0f};typeof(Terraria.ID.TorchID).GetMethod("TorchColor",F).Invoke(null,args);return new[]{U((float)args[1]*amount),U((float)args[2]*amount),U((float)args[3]*amount)};}
 public static void LightT(int x,int y,int torch,float amount){if(output!=null)Write(new{kind="light",tick,phase,overload="torch",x,y,torch,amount=U(amount),rgb=TorchRgb(torch,amount)});}
 public static void LightV(Vector2 pos,float r,float g,float b){if(output!=null)Write(new{kind="light",tick,phase,overload="vector",position=V(pos),rgb=new[]{U(r),U(g),U(b)}});}
 public static void LightV3(Vector2 pos,Vector3 color){if(output!=null)Write(new{kind="light",tick,phase,overload="vector3",position=V(pos),rgb=new[]{U(color.X),U(color.Y),U(color.Z)}});}
 public static void LightVT(Vector2 pos,int torch){if(output!=null)Write(new{kind="light",tick,phase,overload="vectorTorch",position=V(pos),torch});}
 public static void Finish(){Write(new{kind="finish",tick,phase});output.Dispose();output=null;}
}
