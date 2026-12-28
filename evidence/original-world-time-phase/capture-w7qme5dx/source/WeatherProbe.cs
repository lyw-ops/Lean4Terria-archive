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
 static string[] fields={"time","dayTime","moonPhase","dayRate","slimeRainTime","slimeRain","slimeRainKillCount","slimeWarningTime","slimeWarningDelay","raining","rainTime","maxRaining","oldMaxRaining","cloudBGActive","cloudAlpha","numClouds","ladyBugRainBoost","coinRain","travelNPC","spawnHardBoss","spawnEye","spawnMeteor"};
 static object Snapshot(){var d=new Dictionary<string,object>();foreach(var name in fields){var f=main.GetField(name,F);if(f!=null)d.Add(name,Enc(f.GetValue(null)));}var sand=T("Terraria.GameContent.Events.Sandstorm");d.Add("sandstorm",new[]{"Happening","TimeLeft","Severity","IntendedSeverity"}.ToDictionary(n=>n,n=>Enc(G(sand,n))));d.Add("random",Rng());
  foreach(var spec in new[]{new[]{"Terraria.WorldGen","spawnEye","spawnHardBoss","spawnMeteor","prioritizedTownNPCType","numTreeShakes","meteorShowerCount"},new[]{"Terraria.Star","starfallBoost","starFallCount"},new[]{"Terraria.Main","checkForSpawns","bloodMoon","eclipse","sundialCooldown","moondialCooldown","anglerQuest","anglerQuestFinished","townNPCCanSpawn"},new[]{"Terraria.NPC","EoCKilledToday","WoFKilledToday","freeCake","fireFlyChance","fireFlyFriendly","fireFlyMultiple","stinkBugChance","butterflyChance"},new[]{"Terraria.GameContent.Events.BirthdayParty","GenuineParty","ManualParty","PartyDaysOnCooldown"},new[]{"Terraria.GameContent.Events.LanternNight","GenuineLanterns","ManualLanterns","NextNightIsLanternNight","LanternNightsOnCooldown"}}){var group=new Dictionary<string,object>();foreach(var name in spec.Skip(1)){var f=T(spec[0]).GetField(name,F);if(f!=null)group[name]=Enc(f.GetValue(null));}d.Add(spec[0],group);}d.Add("calendar",new{month=DateTime.Now.Month,day=DateTime.Now.Day});d.Add("blockLight718",((bool[])G(main,"tileBlockLight"))[718]);return d;}
 record Input(string action,int seed,int life=100,int defense=0,bool rain=false,int rainTime=0,float rainStrength=0f,double slimeTime=0,bool slime=false,int net=0,bool menu=false,bool hard=false,float wind=0f,int dayRate=1,double time=13500,bool day=true,bool announce=false,bool maxOut=false,bool forceCoin=false,float? strength=null,bool dedicated=false,float cloudBG=-1000f,int clouds=70,float alpha=0f,int ladybug=0,float luck=0f,bool expert=false,bool king=false,bool remix=false,bool surface=true,int warning=0,bool busy=false,bool freezeRain=false,bool lantern=false,bool nextLantern=false,bool sand=false,int sandTime=0,float severity=0f,float intended=0f,bool anniversary=false,bool good=false,bool low=false,float? oldStrength=null,int[] townTypes=null,int partyCooldown=1,int check=0,bool spawnEye=false,int spawnHardBoss=0,bool spawnMeteor=false,bool snow=false,float playerY=4000,bool evil=false,bool eyeDown=false,bool deerDown=false,int moon=0);
 static void Init(Input x){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),x.seed));
  foreach(var pair in new Dictionary<string,object>{{"checkForSpawns",x.check},{"netMode",x.net},{"gameMenu",x.menu},{"dedServ",x.dedicated},{"maxTilesX",4200},{"maxTilesY",1200},{"worldSurface",x.surface?350d:50d},{"rockLayer",600d},{"time",x.time},{"dayTime",x.day},{"dayRate",x.dayRate},{"moonPhase",x.moon},{"raining",x.rain},{"rainTime",x.rainTime},{"maxRaining",x.rainStrength},{"oldMaxRaining",x.oldStrength??x.rainStrength},{"cloudAlpha",x.alpha},{"cloudBGActive",x.cloudBG},{"numClouds",x.clouds},{"slimeRain",x.slime},{"slimeRainTime",x.slimeTime},{"slimeRainKillCount",17},{"slimeWarningTime",x.warning},{"ladyBugRainBoost",x.ladybug},{"coinRain",0},{"hardMode",x.hard},{"windSpeedCurrent",x.wind},{"windSpeedTarget",x.wind},{"remixWorld",x.remix},{"tenthAnniversaryWorld",x.anniversary},{"getGoodWorld",x.good}})S(main,pair.Key,pair.Value);
  var players=(Array)G(main,"player");for(int i=0;i<players.Length;i++){var p=players.GetValue(i);if(p==null){p=N(T("Terraria.Player"));players.SetValue(p,i);}S(p,"active",i==1);if(i==1){S(p,"statLifeMax",x.life);S(p,"statLifeMax2",x.life);S(p,"statDefense",x.defense);S(p,"luck",x.luck);S(p,"gravDir",1f);S(p,"position",new Vector2(11000,x.playerY));p.GetType().GetProperty("ZoneSnow",F).SetValue(p,x.snow);S(p,"townNPCs",0f);S(p,"dead",false);}}
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var n=npcs.GetValue(i);if(n==null){n=N(T("Terraria.NPC"));npcs.SetValue(n,i);}S(n,"active",false);}
  if(x.townTypes!=null){int index=0;foreach(int type in x.townTypes){var n=npcs.GetValue(index);n.GetType().InvokeMember("SetDefaults",F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,n,new object[]{type,N(T("Terraria.NPCSpawnParams"))});S(n,"active",true);S(n,"townNPC",true);S(n,"homeless",true);S(n,"whoAmI",index++);}}
  S(T("Terraria.GameContent.Events.BirthdayParty"),"PartyDaysOnCooldown",x.partyCooldown);
  S(main,"bloodMoon",false);S(main,"eclipse",false);S(main,"snowMoon",false);S(main,"pumpkinMoon",false);S(main,"anglerQuest",0);S(main,"anglerQuestFinished",false);
  S(T("Terraria.WorldGen"),"spawnEye",x.spawnEye);S(T("Terraria.WorldGen"),"spawnHardBoss",x.spawnHardBoss);S(T("Terraria.WorldGen"),"spawnMeteor",x.spawnMeteor);
  S(T("Terraria.Star"),"starfallBoost",1f);S(T("Terraria.Star"),"starFallCount",0);
  foreach(var name in new[]{"fireFlyChance","fireFlyFriendly","fireFlyMultiple","stinkBugChance","butterflyChance"})S(T("Terraria.NPC"),name,0);
  var sand=T("Terraria.GameContent.Events.Sandstorm");S(sand,"Happening",x.sand);S(sand,"TimeLeft",x.sandTime);S(sand,"Severity",x.severity);S(sand,"IntendedSeverity",x.intended);
  S(T("Terraria.NPC"),"downedSlimeKing",x.king);S(T("Terraria.NPC"),"downedBoss1",x.eyeDown);S(T("Terraria.NPC"),"downedBoss2",x.evil);S(T("Terraria.NPC"),"downedDeerclops",x.deerDown);S(T("Terraria.WorldGen+Skyblock"),"lowTiles",x.low);S(main,"myPlayer",1);
  var powers=G(T("Terraria.GameContent.Creative.CreativePowerManager"),"Instance");var freeze=powers.GetType().GetMethods(F).Single(m=>m.Name=="GetPower"&&m.IsGenericMethodDefinition).MakeGenericMethod(T("Terraria.GameContent.Creative.CreativePowers+FreezeRainPower")).Invoke(powers,null);S(freeze,"<Enabled>k__BackingField",x.freezeRain);S(main,"invasionType",x.busy?1:0);C(main,"set_GameMode",x.expert?1:0);
  var lantern=T("Terraria.GameContent.Events.LanternNight");S(lantern,"ManualLanterns",x.lantern);S(lantern,"GenuineLanterns",false);S(lantern,"_wasLanternNight",x.lantern);S(lantern,"NextNightIsLanternNight",x.nextLantern);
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
 record TraceSpec(string name,Input input,int steps,string[] actions=null);
 static object Run(Input x){Init(x);return Step(x);}
 static object Step(Input x){var before=Snapshot();switch(x.action){case "Phase":double entry=(double)G(main,"time");S(main,"time",entry+x.dayRate);C(main,"ProbeWorldTimePhase",entry);break;case "StartRain":C(main,x.action,x.maxOut,x.strength,x.forceCoin);break;case "ChangeRain":C(main,x.action,x.maxOut,x.strength);break;case "StartSlimeRain":case "StopSlimeRain":C(main,x.action,x.announce);break;case "StopRain":C(main,x.action,x.maxOut);break;case "Sandstorm.UpdateTime":C(T("Terraria.GameContent.Events.Sandstorm"),"UpdateTime");break;case "Sandstorm.StartSandstorm":C(T("Terraria.GameContent.Events.Sandstorm"),"StartSandstorm");break;case "Sandstorm.StopSandstorm":C(T("Terraria.GameContent.Events.Sandstorm"),"StopSandstorm");break;case "Sandstorm.ChangeSeverityIntentions":C(T("Terraria.GameContent.Events.Sandstorm"),"ChangeSeverityIntentions");break;case "Sandstorm.UpdateSeverity":C(T("Terraria.GameContent.Events.Sandstorm"),"UpdateSeverity");break;case "UpdateTime_StartNight":case "UpdateTime_StartDay":C(main,x.action,false);break;default:C(main,x.action);break;}return new{input=x,before,after=Snapshot()};}
 public static void Main(string[] args){var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  if(args.Length>2&&args[2]=="--find"){
   int rain=-1,slime=-1;var rt=T("Terraria.Utilities.UnifiedRandom");var next=rt.GetMethod("Next",F,null,new[]{typeof(int)},null);
   for(int seed=0;seed<2000000&&(rain<0||slime<0);seed++){var r=N(rt,seed);int a=(int)next.Invoke(r,new object[]{496800});int b=(int)next.Invoke(r,new object[]{225000});if(a==0&&rain<0)rain=seed;if(a!=0&&b==0&&slime<0)slime=seed;}
   File.WriteAllText(args[0],JsonSerializer.Serialize(new{sourceSha256=args[1],rainSeed=rain,slimeSeed=slime,contract="declared seed search using real UnifiedRandom; no result state is fed into replay"}));Console.WriteLine("SEEDS "+rain+" "+slime);return;
  }
  var powersType=T("Terraria.GameContent.Creative.CreativePowerManager");var powers=G(powersType,"Instance");if(powers==null){powers=N(powersType);S(powersType,"Instance",powers);}powersType.GetMethod("Initialize",F).Invoke(powers,null);powersType.GetMethod("Reset",F).Invoke(powers,null);
  C(main,"set_GameMode",0);
  C(T("Terraria.Lang"),"InitializeLegacyLocalization");
  ObjCall(G(T("Terraria.Localization.LanguageManager"),"Instance"),"SetLanguage",1);
  S(main,"PylonSystem",N(T("Terraria.GameContent.TeleportPylonsSystem")));
  S(main,"maxTilesX",4200);S(main,"maxTilesY",1200);S(main,"worldSurface",350d);
  var tiles=Array.CreateInstance(T("Terraria.Tile"),4200,1200);for(int x=100;x<4100;x+=3)for(int y=340;y>=100;y-=2)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  S(main,"screenWidth",1920);S(main,"screenHeight",1080);Resources(root);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,"Initialize_TileAndNPCData1");C(main,"Initialize_TileAndNPCData2");
  S(main,"dedServ",true);var initialPlayers=(Array)G(main,"player");for(int i=0;i<initialPlayers.Length;i++)initialPlayers.SetValue(N(T("Terraria.Player")),i);
  C(T("Terraria.ID.ContentSamples"),"Initialize");
  var bestiary=N(T("Terraria.GameContent.Bestiary.BestiaryDatabase"));var population=N(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));ObjCall(population,"Populate",bestiary);S(main,"BestiaryDB",bestiary);S(main,"BestiaryTracker",N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
  Console.WriteLine("FULL BESTIARY POPULATED "+((ICollection)bestiary.GetType().GetProperty("Entries",F).GetValue(bestiary)).Count);

  if(args.Length>2&&args[2]=="--find-phase"){
   int eye=-1,blood=-1,meteor=-1;for(int seed=0;seed<1000&&(eye<0||blood<0||meteor<0);seed++){
    var input=new Input("UpdateTime_StartNight",seed,life:400,defense:12,time:54001,day:true,townTypes:new[]{22,17,19,20,37},partyCooldown:2,evil:true);
    Init(input);C(main,"UpdateTime_StartNight",false);if((bool)G(T("Terraria.WorldGen"),"spawnEye")&&eye<0)eye=seed;if((bool)G(T("Terraria.WorldGen"),"spawnMeteor")&&meteor<0)meteor=seed;
    Init(input with {defense=0});C(main,"UpdateTime_StartNight",false);if((bool)G(main,"bloodMoon")&&blood<0)blood=seed;
   }File.WriteAllText(args[0],JsonSerializer.Serialize(new{sourceSha256=args[1],eye,blood,meteor,scope="declared seed search using complete original StartNight; no result state injected"}));Console.WriteLine("FOUND "+eye+" "+blood+" "+meteor);return;
  }
  var rows=new List<object>();using var partial=new StreamWriter(new FileStream(Path.Combine(root,"rows.ndjson"),FileMode.CreateNew));partial.AutoFlush=true;
  if(args.Length>2 && JsonDocument.Parse(File.ReadAllText(args[2])).RootElement.ValueKind==JsonValueKind.Object){
   var plans=JsonSerializer.Deserialize<List<TraceSpec>>(JsonDocument.Parse(File.ReadAllText(args[2])).RootElement.GetProperty("traces").GetRawText());var traces=new List<object>();int total=0;
   foreach(var plan in plans){Init(plan.input);var steps=new List<object>();for(int step=0;step<plan.steps;step++){var x=plan.input with {action=plan.actions==null?plan.input.action:plan.actions[step%plan.actions.Length]};var row=Step(x);steps.Add(row);partial.WriteLine(JsonSerializer.Serialize(new{trace=plan.name,step,row}));total++;}var report=C(main,"GetBestiaryProgressReport");var percent=(float)report.GetType().GetProperty("CompletionPercent",F).GetValue(report);traces.Add(new{plan.name,input=plan.input,environment=new{bestiaryCompletion=Enc(percent),calendar=new{month=DateTime.Now.Month,day=DateTime.Now.Day},worldUpdateRate=C(T("Terraria.WorldGen"),"GetWorldUpdateRate")},rows=steps});Console.WriteLine("TRACE "+plan.name+" "+plan.steps);}
   using var f=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(f,new{sourceSha256=args[1],scope="continuous complete original methods; initial declared fixture; no reinitialization between trace rows; no GPU window",traces});Console.WriteLine("CAPTURED "+total);return;
  }
  var inputs=new List<Input>();if(args.Length>2)inputs=JsonSerializer.Deserialize<List<Input>>(File.ReadAllText(args[2]));else foreach(string action in new[]{"ChangeRain","StartRain","StopRain","UpdateTime"})foreach(int life in new[]{100,120,400,500})foreach(bool rain in new[]{false,true})foreach(int seed in new[]{42,1147,-17})inputs.Add(new Input(action,seed,life,rain:rain,rainTime:10000,rainStrength:.5f));
  int index=0;foreach(var x in inputs){Console.WriteLine(index+++" "+x.action+" "+x.life+" "+x.rain+" "+x.seed);var row=Run(x);rows.Add(row);partial.WriteLine(JsonSerializer.Serialize(row));}

  using var file=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(file,new{sourceSha256=args[1],scope="complete native methods; initial reflection fixture; no GPU window",rows});Console.WriteLine("CAPTURED "+rows.Count);
 }
}
