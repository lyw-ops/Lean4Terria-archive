using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Audio;
public static class SnowIcePrefixProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;static List<object> events=new();static HashSet<int> filler=new();static List<object> lights=new();
 public static SoundEffectInstance AudioCreate(){var sound=(SoundEffectInstance)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(sound);return sound;}
 static void InitAudio(){
  var se=T("Terraria.Audio.SoundEngine");S(se,"<IsAudioSupported>k__BackingField",true);var legacy=RuntimeHelpers.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));
  foreach(string name in new[]{"SoundDig","SoundTink","SoundGrass","SoundItem"}){
   var f=Field(legacy.GetType(),name);int count=name=="SoundDig"||name=="SoundTink"?3:200;
   object Asset(Type t,string label){var a=N(t,label);var effect=(SoundEffect)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);a.GetType().GetProperty("Value",F).SetValue(a,effect);return a;}
   if(f.FieldType.IsArray){var assets=Array.CreateInstance(f.FieldType.GetElementType(),count);for(int i=0;i<count;i++)assets.SetValue(Asset(f.FieldType.GetElementType(),"fixture-"+name+i),i);f.SetValue(legacy,assets);}
   else f.SetValue(legacy,Asset(f.FieldType,"fixture-"+name));
   var instances=Field(legacy.GetType(),name.Replace("Sound","SoundInstance"));
   if(instances.FieldType.IsArray)instances.SetValue(legacy,Array.CreateInstance(typeof(SoundEffectInstance),count));
  }
  S(se,"LegacySoundPlayer",legacy);
 }
 static object AudioState(){var legacy=G(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer");var output=new List<object>();foreach(var f in legacy.GetType().GetFields(F).Where(f=>f.Name.StartsWith("SoundInstance"))){var value=f.GetValue(legacy);if(value is Array a){for(int i=0;i<a.Length;i++)if(a.GetValue(i) is SoundEffectInstance d)output.Add(new{field=f.Name,index=i,volume=U((float)G(d,"probeVolume")),pan=U((float)G(d,"probePan")),pitch=U((float)G(d,"probePitch"))});}else if(value is SoundEffectInstance d)output.Add(new{field=f.Name,index=-1,volume=U((float)G(d,"probeVolume")),pan=U((float)G(d,"probePan")),pitch=U((float)G(d,"probePitch"))});}return output;}
 static Color[] alphaLights={Color.White,new Color(40,90,200,255),new Color(10,20,30,60),new Color(255,0,128,0),new Color(0,1,2,128),Color.Transparent,new Color(254,253,252,254)};
 public static void LightTorch(int x,int y,int torch,float amount){var args=new object[]{torch,0f,0f,0f};T("Terraria.ID.TorchID").GetMethod("TorchColor",F).Invoke(null,args);lights.Add(new{x,y,torch,amount=U(amount),rgb=new[]{U((float)args[1]*amount),U((float)args[2]*amount),U((float)args[3]*amount)}});}
 public static void LightEntry(int x,int y,float r,float g,float b){lights.Add(new{x,y,rgb=new[]{U(r),U(g),U(b)}});}
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n){var t=o.GetType();for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(o);}return t.GetProperty(n,F)?.GetValue(o)??throw new MissingMemberException(t.FullName,n);}
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static int I(object x)=>Convert.ToInt32(x);static uint U(float x)=>BitConverter.SingleToUInt32Bits(x);static uint[] V(Vector2 x)=>new[]{U(x.X),U(x.Y)};
 static object Random(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=I(G(r,"inext"))};}
 static object Tile(int x,int y){var t=((Array)G(main,"tile")).GetValue(x,y);return new{x,y,active=(bool)Call(t,"active"),type=I(G(t,"type")),frameX=I(G(t,"frameX")),frameY=I(G(t,"frameY")),half=(bool)Call(t,"halfBrick"),slope=I(Call(t,"slope")),inactive=(bool)Call(t,"inActive"),wall=I(G(t,"wall")),liquid=I(G(t,"liquid")),paint=I(Call(t,"color"))};}
 static object Particle(int slot){var d=((Array)G(main,"dust")).GetValue(slot);var r=(Rectangle)G(d,"frame");return new{slot,active=(bool)G(d,"active"),type=I(G(d,"type")),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),scale=U((float)G(d,"scale")),rotation=U((float)G(d,"rotation")),alpha=I(G(d,"alpha")),noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),noLightEmittance=(bool)G(d,"noLightEmittance"),color=((Color)G(d,"color")).PackedValue,firstFrame=(bool)G(d,"firstFrame"),getAlphaWhite=((Color)Call(d,"GetAlpha",Color.White)).PackedValue,getAlpha=alphaLights.Select(c=>((Color)Call(d,"GetAlpha",c)).PackedValue).ToArray(),visualScale=U((float)Call(d,"GetVisualScale")),visualRotation=U((float)Call(d,"GetVisualRotation")),frame=new[]{r.X,r.Y,r.Width,r.Height}};}
 static object Item(int slot){var d=((Array)G(main,"item")).GetValue(slot);return new{slot,active=(bool)G(d,"active"),type=I(G(d,"type")),stack=I(G(d,"stack")),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),width=I(G(d,"width")),height=I(G(d,"height"))};}
 static object prefixState;
 public static void PrefixEnd(){prefixState=new{random=Random(),dust=((Array)G(main,"dust")).Cast<object>().Select((d,i)=>new{d,i}).Where(v=>v.i<6000&&!filler.Contains(v.i)&&(bool)G(v.d,"active")).Select(v=>Particle(v.i)).ToArray(),audio=AudioState()};events.Add(new{kind="prefixEnd",random=Random(),state=prefixState});}
 public static void SoundReturned(SoundEffectInstance sound){string assetField=null;int selectedIndex=-1;if(sound!=null){var legacy=G(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer");foreach(var f in legacy.GetType().GetFields(F).Where(f=>f.Name.StartsWith("SoundInstance"))){var value=f.GetValue(legacy);if(value is Array a){for(int k=0;k<a.Length;k++)if(ReferenceEquals(a.GetValue(k),sound)){assetField=f.Name;selectedIndex=k;}}else if(ReferenceEquals(value,sound))assetField=f.Name;}}events.Add(new{kind="soundReturn",played=sound!=null,assetField,index=selectedIndex,volume=sound==null?0u:U((float)G(sound,"probeVolume")),pan=sound==null?0u:U((float)G(sound,"probePan")),pitch=sound==null?0u:U((float)G(sound,"probePitch")),audio=AudioState(),random=Random()});}
 public static int MakeNextOne(object rng,int max){var before=Random();int value=I(Call(rng,"Next",max));events.Add(new{kind="makeChoice",min=0,max,value,before,after=Random()});return value;}
 public static int MakeNextTwo(object rng,int min,int max){var before=Random();int value=I(Call(rng,"Next",min,max));events.Add(new{kind="makeChoice",min,max,value,before,after=Random()});return value;}
 public static int SoundNextOne(object rng,int max){var before=Random();int value=I(Call(rng,"Next",max));events.Add(new{kind="soundChoice",min=0,max,value,before,after=Random()});return value;}
 public static int SoundNextTwo(object rng,int min,int max){var before=Random();int value=I(Call(rng,"Next",min,max));events.Add(new{kind="soundChoice",min,max,value,before,after=Random()});return value;}
 public static void MakeEntry(int x,int y,object tile){events.Add(new{kind="makeEntry",tile=Tile(x,y),random=Random()});}
 public static void MakeReturned(int slot){events.Add(new{kind="makeReturn",slot,particle=Particle(slot),random=Random()});}
 public static void SoundEntry(int type,int x,int y,int style,float volume,float pitch){events.Add(new{kind="soundRequest",type,x,y,style,volume=U(volume),pitch=U(pitch),random=Random()});}
 public static void KillEntry(int x,int y,bool fail,bool effectOnly,bool noItem){events.Add(new{kind="kill",x,y,fail,effectOnly,noItem,tile=Tile(x,y),random=Random()});}
 public static void DustEntry(Vector2 p,int width,int height,int type,float speedX,float speedY,int alpha,Color color,float scale){events.Add(new{kind="dustRequest",position=V(p),width,height,type,speedX=U(speedX),speedY=U(speedY),alpha,color=color.PackedValue,scale=U(scale),random=Random()});}
 public static void DustReturned(int slot){events.Add(new{kind="dustReturn",slot,particle=Particle(slot),random=Random()});}
 public static void ItemReturned(int slot){events.Add(new{kind="itemReturn",slot,item=Item(slot),random=Random()});}
 static object Snapshot(){var tiles=new List<object>();for(int x=48;x<=53;x++)for(int y=98;y<=103;y++)tiles.Add(Tile(x,y));var items=new List<object>();var dust=new List<object>();
  for(int i=0;i<400;i++)if((bool)G(((Array)G(main,"item")).GetValue(i),"active"))items.Add(Item(i));
  for(int i=0;i<6000;i++)if(!filler.Contains(i)&&(bool)G(((Array)G(main,"dust")).GetValue(i),"active"))dust.Add(Particle(i));
  var data=(Array)G(G(player,"hitTile"),"data");var hits=new List<object>();for(int i=0;i<data.Length;i++){var h=data.GetValue(i);if(I(G(h,"damage"))>0)hits.Add(new{slot=i,x=I(G(h,"X")),y=I(G(h,"Y")),damage=I(G(h,"damage")),ttl=I(G(h,"timeToLive"))});}
  return new{random=Random(),lights,density=U((float)G(T("Terraria.Dust"),"dCount")),tiles,items,dust,hits};
 }
 static object tileArray;
 static object SetTile(int x,int y,int type,int fx=0,int fy=0){var t=((Array)tileArray).GetValue(x,y);Call(t,"active",true);S(t,"type",(ushort)type);S(t,"frameX",(short)fx);S(t,"frameY",(short)fy);return t;}
 static object DustContract(string name,int seed,int candle,bool fail,string mode,int prefix,int[] free,float density=0f,bool outside=false){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"gameMenu",mode=="menu");S(main,"netMode",mode=="net2"?2:0);S(main,"dedServ",true);
  S(main,"screenPosition",outside?new Vector2(10000,10000):new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);
  SetTile(50,100,candle);var dust=(Array)G(main,"dust");filler=new();for(int slot=0;slot<dust.Length;slot++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",slot);bool on=slot<prefix&&!free.Contains(slot);S(d,"active",on);if(on)filler.Add(slot);dust.SetValue(d,slot);}S(T("Terraria.Dust"),"dCount",density);
  events=new();var initial=Snapshot();C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,true,true);var after=Snapshot();
  var captured=events.ToArray();object update=null;if(mode=="client"&&prefix==0&&!outside){C(T("Terraria.Dust"),null,"UpdateDust");update=Snapshot();}
  return new{name,seed,candle,fail,mode,prefix,free,density=U(density),outside,initial,after,events=captured,update};
 }
 static object Lifetime(string name,int seed,int candle,bool fail,bool noGravity,bool lowBottom){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"gameMenu",false);S(main,"netMode",0);S(main,"dedServ",true);var screen=new Vector2(0,lowBottom?540:900);S(main,"screenPosition",screen);S(main,"screenWidth",1920);S(main,"screenHeight",1080);SetTile(50,100,candle);
  var dust=(Array)G(main,"dust");filler=new();for(int slot=0;slot<dust.Length;slot++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",slot);dust.SetValue(d,slot);}S(T("Terraria.Dust"),"dCount",0f);events=new();lights=new();var initial=Snapshot();
  C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,true,true);var spawned=Snapshot();var createEvents=events.ToArray();
  if(noGravity)for(int slot=0;slot<6000;slot++){var d=dust.GetValue(slot);if((bool)G(d,"active"))S(d,"noGravity",true);}
  var rows=new List<object>();for(int tick=0;tick<160;tick++){lights=new();var before=Snapshot();C(T("Terraria.Dust"),null,"UpdateDust");rows.Add(JsonSerializer.SerializeToElement(new{tick,before,after=Snapshot()}));}
  return new{name,seed,candle,fail,noGravity,screen=new[]{U(screen.X),U(screen.Y),1920u,1080u},initial,spawned,createEvents,rows};
 }
 static object AlphaCases(){var rows=new List<object>();foreach(int type in new[]{29,242})foreach(int alpha in new[]{-255,-4,-1,0,1,75,100,200,254,255,256,300,1020,1021}){
  var d=N(T("Terraria.Dust"));S(d,"type",type);S(d,"alpha",alpha);foreach(var light in alphaLights)rows.Add(new{type,alpha,light=light.PackedValue,result=((Color)Call(d,"GetAlpha",light)).PackedValue});}
  return rows;
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"maxDustToDraw",6000);if(G(T("Terraria.ID.TorchID"),"_lights")==null)C(T("Terraria.ID.TorchID"),null,"Initialize");
  S(main,"maxTilesX",120);S(main,"maxTilesY",260);S(main,"worldSurface",80d);S(main,"rockLayer",160d);
  tileArray=Array.CreateInstance(T("Terraria.Tile"),120,260);for(int x=0;x<120;x++)for(int y=0;y<260;y++)((Array)tileArray).SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tileArray);SetTile(50,101,19,36);SetTile(51,101,19,18);
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);S(player,"active",true);S(player,"position",new Vector2(780,1550));((Array)G(main,"player")).SetValue(player,0);
  var worldItems=(Array)G(main,"item");for(int i=0;i<worldItems.Length;i++)worldItems.SetValue(N(worldItems.GetType().GetElementType()),i);
  if(args.Length>2&&args[2]=="lifecycle"){
   var life=new List<object>();int lifeSeed=900;foreach(int id in new[]{18,19,49,372,646})foreach(bool fail in new[]{false,true})foreach(bool gravity in new[]{false,true})foreach(bool low in new[]{false,true})life.Add(Lifetime(id+"-"+fail+"-"+gravity+"-"+low,lifeSeed++,id,fail,gravity,low));
   using var lifeOutput=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(lifeOutput,new{desktopSha256=args[1],alphaLights=alphaLights.Select(c=>c.PackedValue).ToArray(),alphaCases=AlphaCases(),life});return;
  }
  InitAudio();S(main,"mapEnabled",false);S(main,"DiscoR",123);S(main,"DiscoG",45);S(main,"DiscoB",67);
  var achievementManager=N(T("Terraria.Achievements.AchievementManager"));var achievement=N(T("Terraria.Achievements.Achievement"),"BULLDOZER");Call(achievement,"AddCondition",N(T("Terraria.GameContent.Achievements.CustomIntCondition"),"Pick",int.MaxValue));Call(achievementManager,"Register",achievement);S(instance,"_achievements",achievementManager);

  if(args.Length>2&&args[2]=="ground"){
   var players=(Array)G(main,"player");for(int k=1;k<players.Length;k++){var v=N(T("Terraria.Player"));S(v,"whoAmI",k);players.SetValue(v,k);}
   void Reset(int seed,int id,string mode){
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"gamePaused",mode=="paused");S(main,"netMode",0);S(main,"soundVolume",.7f);S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",false);S(T("Terraria.WorldGen"),"stopDrops",false);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",mode!="audioOff");
    for(int x=46;x<=56;x++)for(int y=96;y<=106;y++)((Array)tileArray).SetValue(N(T("Terraria.Tile")),x,y);
    SetTile(50,100,id);var dust=(Array)G(main,"dust");filler=new();for(int k=0;k<dust.Length;k++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",k);bool on=mode=="full"&&k<6000;S(d,"active",on);if(on)filler.Add(k);dust.SetValue(d,k);}S(T("Terraria.Dust"),"dCount",0f);
    var items=(Array)G(main,"item");for(int k=0;k<items.Length;k++)items.SetValue(N(items.GetType().GetElementType()),k);
    player=N(T("Terraria.Player"));S(player,"whoAmI",0);S(player,"active",true);S(player,"position",new Vector2(780,1550));players.SetValue(player,0);events=new();prefixState=null;
   }
   var ids=new[]{0,1,2,6,7,8,9,18,19,22,23,25,30,37,38,53,56,57,58,59,60,70,109,147,161,166,167,168,169,179,180,181,182,183,199,204,381,477,492,512,513,514,515,516,517,534,535,536,537,539,540,625,626,627,628,633,661,662};var ground=new List<object>();int groundSeed=3000;
   foreach(int id in ids)foreach(bool fail in new[]{false,true})foreach(string mode in new[]{"client","audioOff"}){
    Reset(groundSeed,id,mode);var before=Random();string failure=null;try{C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,false,true);}catch(Exception e){failure=e.ToString();}
    ground.Add(new{name=id+"-"+fail+"-"+mode,id,fail,mode,paint=0,seed=groundSeed,before,prefixState,events,tileAfter=Tile(50,100),after=Random(),failure});groundSeed++;
   }
   foreach(int id in new[]{0,1,2,6,7,8,9,22,37,56,58,59})foreach(string mode in new[]{"full","paused","effectOnly"}){
    Reset(groundSeed,id,mode);var before=Random();string failure=null;try{C(T("Terraria.WorldGen"),null,"KillTile",50,100,true,mode=="effectOnly",true);}catch(Exception e){failure=e.ToString();}
    ground.Add(new{name=id+"-True-"+mode,id,fail=true,mode,paint=0,seed=groundSeed,before,prefixState,events,tileAfter=Tile(50,100),after=Random(),failure});groundSeed++;
   }
   foreach(int id in new[]{0,1,2,6,147,161})foreach(int paint in new[]{1,31})foreach(bool fail in new[]{false,true}){
    Reset(groundSeed,id,"client");Call(((Array)tileArray).GetValue(50,100),"color",(byte)paint);var before=Random();string failure=null;try{C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,false,true);}catch(Exception e){failure=e.ToString();}
    ground.Add(new{name=id+"-"+fail+"-paint"+paint,id,fail,mode="client",paint,seed=groundSeed,before,prefixState,events,tileAfter=Tile(50,100),after=Random(),failure});groundSeed++;
   }
   var picks=new List<object>();foreach(int id in ids)foreach(int power in new[]{35,100}){
    Reset(groundSeed,id,"client");var initial=Snapshot();var rows=new List<object>();for(int step=0;step<5;step++){
     events=new();prefixState=null;var before=Snapshot();string failure=null;bool active=(bool)Call(((Array)tileArray).GetValue(50,100),"active");
     if(active)try{Call(player,"PickTile",50,100,power,-1);}catch(Exception e){failure=e.ToString();}
     rows.Add(new{step,power,active,before,prefixState,events,after=Snapshot(),failure});
    }
    picks.Add(new{id,power,seed=groundSeed,initial,rows});groundSeed++;
   }
   using var groundFile=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(groundFile,new{desktopSha256=args[1],ids,disco=new[]{123,45,67},groundFlags=ids.Select(id=>new{id,moss=((bool[])G(main,"tileMoss"))[id],mossBrick=((bool[])G(T("Terraria.ID.TileID+Sets"),"tileMossBrick"))[id]}),ground,picks});Console.WriteLine("captured "+ground.Count+" full KillTile and "+picks.Count+" continuous PickTile cases");return;
  }

  if(args.Length>2&&args[2]=="snowice"){
   var players=(Array)G(main,"player");for(int k=1;k<players.Length;k++){var v=N(T("Terraria.Player"));S(v,"whoAmI",k);players.SetValue(v,k);}
   var prefixTraces=new List<object>();int prefixSeed=2000;
   foreach(int id in new[]{147,161})foreach(bool fail in new[]{false,true})foreach(string mode in new[]{"client","mute","audioOff","dedicated","net2","menu","generating","paused","effectOnly","stopDrops","far","full","mixed","pressure"}){
    bool menu=mode=="menu",dedicated=mode=="dedicated",generating=mode=="generating",paused=mode=="paused",effectOnly=mode=="effectOnly",stopDrops=mode=="stopDrops",audio=mode!="audioOff";int netMode=mode=="net2"?2:0;float volume=mode=="mute"?0f:0.7f;
    var screen=mode=="far"?new Vector2(10000,10000):new Vector2(0,900);int prefix=mode=="full"||mode=="mixed"?6000:mode=="pressure"?4300:0;int[] free=mode=="mixed"?new[]{1,3,8,21}:Array.Empty<int>();float density=mode=="pressure"?0.5f:0f;
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),prefixSeed));S(main,"dedServ",dedicated);S(main,"gameMenu",menu);S(main,"gamePaused",paused);S(main,"netMode",netMode);S(main,"soundVolume",volume);S(main,"screenPosition",screen);S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",generating);S(T("Terraria.WorldGen"),"stopDrops",stopDrops);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",audio);
    var dust=(Array)G(main,"dust");filler=new();for(int k=0;k<dust.Length;k++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",k);bool on=k<prefix&&!free.Contains(k);S(d,"active",on);if(on)filler.Add(k);dust.SetValue(d,k);}S(T("Terraria.Dust"),"dCount",density);
    var tile=SetTile(50,100,id);S(tile,"frameX",(short)0);S(tile,"frameY",(short)0);events=new();prefixState=null;var before=Random();string failure=null;
    try{C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,effectOnly,true);}catch(Exception error){failure=error.ToString();}
    prefixTraces.Add(new{name=id+"-"+fail+"-"+mode,seed=prefixSeed,id,fail,mode,menu,dedicated,generating,paused,effectOnly,stopDrops,audio,netMode,volume=U(volume),screen=V(screen),prefix,free,density=U(density),before,prefixState,events,failure});prefixSeed++;
   }
   var chains=new List<object>();
   foreach(var spec in new[]{new{name="chain-client",audio=true,volume=.7f,cap=6000},new{name="chain-audioOff",audio=false,volume=.7f,cap=6000},new{name="chain-quiet",audio=true,volume=.25f,cap=6000},new{name="chain-lowcap",audio=true,volume=1f,cap=40}}){
    int chainSeed=prefixSeed++;S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),chainSeed));S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"gamePaused",false);S(main,"netMode",0);S(main,"soundVolume",spec.volume);S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(main,"maxDustToDraw",spec.cap);
    S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",false);S(T("Terraria.WorldGen"),"stopDrops",false);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",spec.audio);
    var dust=(Array)G(main,"dust");filler=new();for(int k=0;k<dust.Length;k++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",k);dust.SetValue(d,k);}S(T("Terraria.Dust"),"dCount",0f);
    var first=Random();var calls=new List<object>();
    var steps=new[]{(147,50,100,false,0),(161,20,98,false,0),(147,100,104,true,1),(161,50,100,true,31),(147,10,96,false,0),(147,50,100,false,0),(161,110,100,false,0),(161,50,100,true,0),(147,60,92,true,0),(161,60,92,false,0),(147,50,100,false,31),(161,50,100,false,1)};
    foreach(var step in steps){
     var tile=SetTile(step.Item2,step.Item3,step.Item1);S(tile,"frameX",(short)0);S(tile,"frameY",(short)0);Call(tile,"color",(byte)step.Item5);events=new();prefixState=null;var before=Random();string failure=null;
     try{C(T("Terraria.WorldGen"),null,"KillTile",step.Item2,step.Item3,step.Item4,false,true);}catch(Exception error){failure=error.ToString();}
     calls.Add(new{id=step.Item1,x=step.Item2,y=step.Item3,fail=step.Item4,paint=step.Item5,before,prefixState,events,after=Random(),density=U((float)G(T("Terraria.Dust"),"dCount")),failure});
     if(step.Item4)Call(tile,"active",false);
    }
    chains.Add(new{spec.name,seed=chainSeed,audio=spec.audio,volume=U(spec.volume),cap=spec.cap,first,calls});
   }
   S(main,"maxDustToDraw",6000);
   using var prefixFile=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(prefixFile,new{desktopSha256=args[1],traces=prefixTraces,chains});return;
  }
  if(args.Length>2&&args[2]=="prefix"){
   var players=(Array)G(main,"player");for(int k=1;k<players.Length;k++){var v=N(T("Terraria.Player"));S(v,"whoAmI",k);players.SetValue(v,k);}
   var prefixTraces=new List<object>();int prefixSeed=2000;
   foreach(int id in new[]{18,19,49,372,646})foreach(bool fail in new[]{false,true})foreach(string mode in new[]{"client","mute","audioOff","dedicated","net2","menu","generating","paused","effectOnly","stopDrops","far","full","mixed","pressure"}){
    bool menu=mode=="menu",dedicated=mode=="dedicated",generating=mode=="generating",paused=mode=="paused",effectOnly=mode=="effectOnly",stopDrops=mode=="stopDrops",audio=mode!="audioOff";int netMode=mode=="net2"?2:0;float volume=mode=="mute"?0f:0.7f;
    var screen=mode=="far"?new Vector2(10000,10000):new Vector2(0,900);int prefix=mode=="full"||mode=="mixed"?6000:mode=="pressure"?4300:0;int[] free=mode=="mixed"?new[]{1,3,8,21}:Array.Empty<int>();float density=mode=="pressure"?0.5f:0f;
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),prefixSeed));S(main,"dedServ",dedicated);S(main,"gameMenu",menu);S(main,"gamePaused",paused);S(main,"netMode",netMode);S(main,"soundVolume",volume);S(main,"screenPosition",screen);S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",generating);S(T("Terraria.WorldGen"),"stopDrops",stopDrops);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",audio);
    var dust=(Array)G(main,"dust");filler=new();for(int k=0;k<dust.Length;k++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",k);bool on=k<prefix&&!free.Contains(k);S(d,"active",on);if(on)filler.Add(k);dust.SetValue(d,k);}S(T("Terraria.Dust"),"dCount",density);
    var tile=SetTile(50,100,id);S(tile,"frameX",(short)0);S(tile,"frameY",(short)0);events=new();prefixState=null;var before=Random();string failure=null;
    try{C(T("Terraria.WorldGen"),null,"KillTile",50,100,fail,effectOnly,true);}catch(Exception error){failure=error.ToString();}
    prefixTraces.Add(new{name=id+"-"+fail+"-"+mode,seed=prefixSeed,id,fail,mode,menu,dedicated,generating,paused,effectOnly,stopDrops,audio,netMode,volume=U(volume),screen=V(screen),prefix,free,density=U(density),before,prefixState,events,failure});prefixSeed++;
   }
   using var prefixFile=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(prefixFile,new{traces=prefixTraces});return;
  }
  S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"soundVolume",0.7f);S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);
  if(args.Length>2&&args[2]=="audio"){
   var samples=new List<object>();for(int k=0;k<8;k++){events=new();S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),1900+k));var before=Random();C(T("Terraria.Audio.SoundEngine"),null,"PlaySound",0,800,1600,1,1f,0f);samples.Add(new{k,before,after=Random(),audio=AudioState(),events});}
   using var audioFile=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(audioFile,new{camera=V((Vector2)G(G(main,"Camera"),"Center")),maxWorldViewWidth=I(G(G(main,"MaxWorldViewSize"),"X")),samples});return;
  }
  var traces=new List<object>();int seed=1700;foreach(int id in new[]{18,19,49,372,646})foreach(bool fail in new[]{false,true}){
   foreach(string mode in new[]{"menu","net2","client"})traces.Add(DustContract(id+"-"+fail+"-"+mode,seed++,id,fail,mode,0,Array.Empty<int>()));
   traces.Add(DustContract(id+"-"+fail+"-mixed",seed++,id,fail,"client",6000,new[]{1,3,8,21}));
   traces.Add(DustContract(id+"-"+fail+"-full",seed++,id,fail,"client",6000,Array.Empty<int>()));
   traces.Add(DustContract(id+"-"+fail+"-last",seed++,id,fail,"client",5999,Array.Empty<int>()));
   traces.Add(DustContract(id+"-"+fail+"-pressure",seed++,id,fail,"client",4300,new[]{4302,4305},0.5f));
   traces.Add(DustContract(id+"-"+fail+"-outside",seed++,id,fail,"client",0,Array.Empty<int>(),0f,true));
  }
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],traces});
 }
}
