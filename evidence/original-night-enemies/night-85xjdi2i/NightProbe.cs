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
using Microsoft.Xna.Framework.Audio;

// All game methods run intact. Only resource initial state is projected: loaded
// texture metadata, inactive offscreen actors and no audio device / GPU renderer.
public static class NightProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game; static Type main,npc,random; static object instance;
 static Dictionary<Texture2D,string> textures=new();
 static Dictionary<SoundEffect,string> audioAssets=new();static Dictionary<int,string> voices=new();static List<object> voiceOps=new();static int serial;static bool audioOn;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(;t!=null;t=t.BaseType){var f=t.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object New(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object Call(Type t,object o,string n,params object[] a){try{return t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);}catch(TargetInvocationException e)when(e.InnerException!=null){System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}}
 static uint B(float x)=>BitConverter.SingleToUInt32Bits(x);
 static object V(Vector2 v)=>new[]{B(v.X),B(v.Y)};
 static object R()=>new{index=G(G(main,"rand"),"inext"),table=((int[])G(G(main,"rand"),"SeedArray")).ToArray()};
 public static SoundEffectInstance AudioCreate(SoundEffect effect){var voice=(SoundEffectInstance)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(voice);int id=++serial;S(voice,"probeID",id);S(voice,"probeVolume",1f);S(voice,"probeState",2);voices[id]=audioAssets[effect];VoiceOp("create",voice);return voice;}
 public static void VoiceOp(string kind,SoundEffectInstance voice){int id=(int)G(voice,"probeID");if(kind=="play"||kind=="resume")S(voice,"probeState",0);if(kind=="stop"||kind=="dispose")S(voice,"probeState",2);if(kind=="pause")S(voice,"probeState",1);voiceOps.Add(new{kind,id,asset=voices[id],volume=B((float)G(voice,"probeVolume")),pan=B((float)G(voice,"probePan")),pitch=B((float)G(voice,"probePitch"))});}
 static void InitAudio(){
  if(!audioOn)return;serial=0;voices.Clear();voiceOps.Clear();audioAssets.Clear();
  var legacy=RuntimeHelpers.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));
  foreach(var pair in new[]{("Dig",3,"Dig_"),("Zombie",3,"Zombie_"),("Splash",6,"Splash_"),("NpcHit",2,"NPC_Hit_"),("NpcKilled",3,"NPC_Killed_")}){
   var field=Field(legacy.GetType(),"Sound"+pair.Item1);var assets=Array.CreateInstance(field.FieldType.GetElementType(),pair.Item2);
   for(int i=pair.Item1.StartsWith("Npc")?1:0;i<pair.Item2;i++){string label="Sounds/"+pair.Item3+i;var asset=New(assets.GetType().GetElementType(),label);var effect=(SoundEffect)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);asset.GetType().GetProperty("Value",F).SetValue(asset,effect);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));assets.SetValue(asset,i);audioAssets[effect]=label;}
   field.SetValue(legacy,assets);S(legacy,"SoundInstance"+pair.Item1,new SoundEffectInstance[pair.Item2]);
  }
  S(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer",legacy);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",true);((IList)G(T("Terraria.Audio.SoundInstanceGarbageCollector"),"_activeSounds")).Clear();S(main,"soundVolume",1f);
 }
 static Array A(string n)=>(Array)G(main,n);
 static void Fill(string n){var a=A(n);for(int i=0;i<a.Length;i++)a.SetValue(New(a.GetType().GetElementType()),i);}
 static object Body(object n){var d=new Dictionary<string,object>();
  foreach(var f in n.GetType().GetFields(F).Where(f=>!f.IsStatic)){
   object v=f.GetValue(n); if(v is float x)d[f.Name]=B(x);else if(v is double y)d[f.Name]=BitConverter.DoubleToUInt64Bits(y);else if(v is Vector2 p)d[f.Name]=V(p);else if(v is Rectangle z)d[f.Name]=new[]{z.X,z.Y,z.Width,z.Height};else if(v is Color c)d[f.Name]=new[]{(int)c.R,c.G,c.B,c.A};else if(v is float[] af)d[f.Name]=af.Select(B).ToArray();else if(v is Vector2[] av)d[f.Name]=av.Select(V).ToArray();else if(v is Array ar)d[f.Name]=ar.Clone();else if(v is int || v is bool || v is byte || v is short || v is ushort || v is string)d[f.Name]=v;
  }return d;
 }
 static void Assets(string path){
  var rf=Field(main,"Assets");var rt=rf.FieldType.Assembly.GetType("ReLogic.Content.AssetRepository",true);var repo=New(rt,null,null,false);
  var request=rt.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition&&m.GetParameters().Length==2).MakeGenericMethod(typeof(Texture2D));
  var mode=Enum.ToObject(request.GetParameters()[1].ParameterType,0);
  var npcs=AStatic(T("Terraria.GameContent.TextureAssets"),"Npc");
  foreach(var p in JsonDocument.Parse(File.ReadAllText(path)).RootElement.EnumerateObject()){
   var asset=request.Invoke(repo,new[]{(object)p.Name,mode});var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);
   S(tex,"<Width>k__BackingField",p.Value.GetProperty("width").GetInt32());S(tex,"<Height>k__BackingField",p.Value.GetProperty("height").GetInt32());
   asset.GetType().GetProperty("Value",F).SetValue(asset,tex);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));
   textures[tex]=p.Name;
   if(p.Name.StartsWith("Images/NPC_")&&int.TryParse(p.Name.Substring(11),out int id))npcs.SetValue(asset,id);
   if(p.Name.StartsWith("Images/Gore_")&&int.TryParse(p.Name.Substring(12),out int gore))AStatic(T("Terraria.GameContent.TextureAssets"),"Gore").SetValue(asset,gore);
  }rf.SetValue(null,repo);
 }
 static Array AStatic(Type t,string n)=>(Array)G(t,n);
 const int W=512,H=600,Floor=150;
 static void Init(string metadata){
  Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"save"));S(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));
  main=T("Terraria.Main");npc=T("Terraria.NPC");random=T("Terraria.Utilities.UnifiedRandom");instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"dedServ",true);S(main,"rand",New(random,42));Call(main,null,"Initialize_TileAndNPCData1");Call(main,null,"Initialize_TileAndNPCData2");Assets(metadata);
  S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"leftWorld",0f);S(main,"rightWorld",W*16f);S(main,"topWorld",0f);S(main,"bottomWorld",H*16f);S(main,"worldSurface",150d);S(main,"rockLayer",300d);S(main,"netMode",0);S(main,"gameMenu",false);S(main,"ignoreErrors",false);S(main,"myPlayer",0);S(main,"screenPosition",new Vector2(3400,1900));S(main,"screenWidth",1120);S(main,"screenHeight",704);S(main,"dayTime",false);S(main,"time",10000d);S(main,"hardMode",false);S(main,"halloween",false);S(main,"xMas",false);
  var tt=T("Terraria.Tile");var tiles=Array.CreateInstance(tt,W,H);var active=tt.GetMethod("active",F,null,new[]{typeof(bool)},null);
  for(int x=0;x<W;x++)for(int y=0;y<H;y++){var tile=New(tt);if(y>=Floor){active.Invoke(tile,new object[]{true});S(tile,"type",(ushort)0);}tiles.SetValue(tile,x,y);}S(main,"tile",tiles);S(main,"Map",New(T("Terraria.Map.WorldMap"),W,H));
  foreach(var name in new[]{"player","npc","projectile","dust","item"})Fill(name);
  for(int i=0;i<A("dust").Length;i++)S(A("dust").GetValue(i),"dustIndex",i);
  var p=A("player").GetValue(0);S(p,"whoAmI",0);S(p,"active",true);S(p,"position",new Vector2(4020,Floor*16-42));S(p,"width",20);S(p,"height",42);S(p,"statLife",100);S(p,"statLifeMax",100);S(p,"statLifeMax2",100);
  S(main,"dedServ",false);
 }
 static object Scenario(int netId,string name,int count,int seed){
  InitAudio();
  Array.Clear((int[])G(npc,"spawnSlotProtected"));
  S(main,"rand",New(random,seed));foreach(var n in A("npc"))S(n,"active",false);foreach(var d in A("dust"))S(d,"active",false);
  S(main,"dayTime",false);var p=A("player").GetValue(0);S(p,"dead",false);S(p,"ghost",false);S(p,"active",true);S(p,"position",new Vector2(4020,Floor*16-42));
  var p1=A("player").GetValue(1);S(p1,"active",name=="target-switch");S(p1,"dead",false);S(p1,"ghost",false);S(p1,"whoAmI",1);S(p1,"width",20);S(p1,"height",42);S(p1,"position",new Vector2(3900,2358));
  var tiles=(Array)G(main,"tile");var tt=T("Terraria.Tile");
  for(int x=230;x<280;x++)for(int y=130;y<180;y++){
   var t=tiles.GetValue(x,y);Call(tt,t,"active",y>=Floor);S(t,"type",(ushort)0);S(t,"liquid",(byte)0);Call(tt,t,"halfBrick",false);Call(tt,t,"slope",(byte)0);
   if(name.StartsWith("door")&&x==248&&y>=146&&y<150){Call(tt,t,"active",true);if(y>=147){S(t,"type",(ushort)10);S(t,"frameX",(short)0);S(t,"frameY",(short)((y-147)*18));}}
   if(name=="wall"&&x==248&&y>=142&&y<150)Call(tt,t,"active",true);
   if(name=="step"&&x>=248&&x<250&&y==149)Call(tt,t,"active",true);
   if(name=="cliff"&&x>=247&&x<260&&y>=150)Call(tt,t,"active",false);
   if(name.StartsWith("water")&&x>=244&&x<251&&y>=145&&y<150)S(t,"liquid",(byte)255);
  }
  int slot=(int)Call(npc,null,"NewNPC",null,3920,Floor*16,netId,0,0f,0f,0f,0f,255);var enemy=A("npc").GetValue(slot);
  if(name=="air")S(enemy,"position",new Vector2(3920,2200));
  if(name=="scaled-small")S(enemy,"scale",.75f);if(name=="scaled-large")S(enemy,"scale",1.3f);
  if(name=="immune"){var immune=(int[])G(enemy,"immune");immune[0]=2;immune[254]=1;immune[255]=5;}
  object secondary=null;int secondarySlot=-1;
  if(name=="multi"){secondarySlot=(int)Call(npc,null,"NewNPC",null,3980,2300,2,0,0f,0f,0f,0f,255);secondary=A("npc").GetValue(secondarySlot);}
  var secondaryBirth=secondary==null?null:Body(secondary);
  var birth=Body(enemy);var before=R();var rows=new List<object>();
  for(int tick=0;tick<count;tick++){
   voiceOps.Clear();
   if(name=="water-toggle"){
    S(p,"position",new Vector2(tick/150%2==0?3900:4020,2358));
    if(audioOn&&tick==300){var legacy=G(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer");var voice=((Array)G(legacy,"SoundInstanceSplash")).GetValue(0);if(voice!=null)S(voice,"probeState",2);}
   }
   if(name=="day"&&tick==40)S(main,"dayTime",true);
   if(name=="dead"&&tick==40)S(p,"dead",true);
   if(name=="far"&&tick==40)S(p,"position",new Vector2(500,500));
   if(name=="hit"&&tick==40){S(enemy,"justHit",true);S(enemy,"velocity",new Vector2(-3,-2));S(enemy,"life",30);}
   if(name=="life-zero"&&tick==40)S(enemy,"life",0);
   if(name=="target-switch"){if(tick==40)S(p1,"dead",true);if(tick==120){S(p1,"dead",false);S(p1,"ghost",true);}if(tick==200)S(p1,"ghost",false);}
   Call(npc,enemy,"UpdateNPC",slot);
   if(secondary!=null)Call(npc,secondary,"UpdateNPC",secondarySlot);
   if(name.StartsWith("door"))for(int row=147;row<150;row++){var door=tiles.GetValue(248,row);if(!(bool)Call(tt,door,"active")||(ushort)G(door,"type")!=10||(short)G(door,"frameX")!=0||(short)G(door,"frameY")!=(row-147)*18)throw new InvalidOperationException("ordinary zombie altered the closed door");}
   rows.Add(new{tick,body=Body(enemy),secondary=secondary==null?null:Body(secondary),rng=R(),voiceOps=voiceOps.ToArray(),dust=A("dust").Cast<object>().Where(d=>(bool)G(d,"active")).Select(Body).ToArray()});
  }
  return new{netId,name,count,seed,audioOn,birth,secondaryBirth,before,rows};
 }
 static object P(object o,string n)=>o.GetType().GetProperty(n,F).GetValue(o);
 static object SoundTrace(){
  var rows=new List<object>();
  var contexts=new[]{
   (false,true,false,0,1f,3960,2252),(true,true,false,0,1f,3960,2252),
   (false,false,false,0,1f,3960,2252),(false,true,true,0,1f,3960,2252),
   (false,true,false,2,1f,3960,2252),(false,true,false,0,0f,3960,2252),
   (false,true,false,0,.35f,4920,2252),(false,true,false,0,2f,3960,2252),
   (false,true,false,0,1f,6460,2252),(false,true,false,0,1f,6461,2252),
   (false,true,false,0,1f,-1,2252),(false,true,true,2,.35f,3960,-1),
   (false,true,false,0,1f,3000,1800),(false,true,false,0,-.5f,3960,2252)};
  for(int c=0;c<contexts.Length;c++){
   InitAudio();var ctx=contexts[c];S(main,"dedServ",ctx.Item1);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",ctx.Item2);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",ctx.Item3);S(main,"netMode",ctx.Item4);S(main,"soundVolume",ctx.Item5);int seed=741+c;S(main,"rand",New(random,seed));
   var initial=R();var frames=new List<object>();
   for(int repeat=0;repeat<6;repeat++)foreach(var request in new[]{(0,1),(3,1),(4,1),(4,2),(14,1),(19,0)}){
    bool release=repeat==3&&request.Item1==0;if(release){var legacy=G(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer");var voice=((Array)G(legacy,"SoundInstanceSplash")).GetValue(0);if(voice!=null)S(voice,"probeState",2);}
    voiceOps.Clear();var returned=Call(T("Terraria.Audio.SoundEngine"),null,"PlaySound",request.Item1,ctx.Item6,ctx.Item7,request.Item2,1f,0f);
    frames.Add(new{type=request.Item1,style=request.Item2,releaseSplash=release,returned=returned!=null,voiceOps=voiceOps.ToArray(),rng=R()});
   }
   rows.Add(new{seed,dedicated=ctx.Item1,supported=ctx.Item2,generating=ctx.Item3,netMode=ctx.Item4,volume=B(ctx.Item5),position=V(new Vector2(ctx.Item6,ctx.Item7)),center=V((Vector2)P(G(main,"Camera"),"Center")),viewWidth=B((float)((Point)G(main,"MaxWorldViewSize")).X),attenuationDistance=B((float)G(T("Terraria.Audio.LegacySoundPlayer"),"SoundAttenuationDistance")),initial,frames});
  }
  S(main,"dedServ",false);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",false);S(main,"netMode",0);return rows;
 }
 static object GoreTrace(){
  Fill("gore");var rows=new List<object>();var goreType=T("Terraria.Gore");
  foreach(int id in new[]{1,2,3,4,5})foreach(float scale in new[]{.75f,1f,1.3f})foreach(var velocity in new[]{new Vector2(2.5f,-3f),new Vector2(50f,-40f),Vector2.Zero}){
   foreach(var oldFragment in A("gore"))S(oldFragment,"active",false);int seed=97*id;S(main,"rand",New(random,seed));var randomBefore=R();int slot=(int)Call(goreType,null,"NewGore",new Vector2(3910.75f,2320.25f),velocity,id,scale);if(slot>=600)throw new InvalidOperationException("NewGore allocation failed");var g=A("gore").GetValue(slot);var birth=Body(g);var randomAfterBirth=R();var frames=new List<object>();
   for(int tick=0;tick<900;tick++){bool executed=(bool)G(g,"active");if(executed)Call(goreType,g,"Update");frames.Add(new{tick,executed,body=Body(g),rng=R()});}
   rows.Add(new{id,seed,scale=B(scale),rawVelocity=V(velocity),randomBefore,randomAfterBirth,birth,frames});
  }return rows;
 }
 static object GoreBoundary(){
  Fill("gore");var gt=T("Terraria.Gore");var rows=new List<object>();
  foreach(int id in new[]{1,2,3,4,5})foreach(string state in new[]{"normal","full","last-slot","paused","generating","server","negative-fraction","negative-pixel","right-edge"}){
   foreach(var g in A("gore"))S(g,"active",false);if(state=="full"||state=="last-slot")for(int i=0;i<(state=="full"?600:599);i++)S(A("gore").GetValue(i),"active",true);
   S(main,"gamePaused",state=="paused");S(main,"netMode",state=="server"?2:0);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",state=="generating");
   var position=new Vector2(state=="negative-fraction"?-.25f:state=="negative-pixel"?-1.25f:state=="right-edge"?W*16:3910.75f,2320.25f);var velocity=new Vector2(2.5f,-3);int seed=id*97;S(main,"rand",New(random,seed));var before=R();var occupied=A("gore").Cast<object>().Take(600).Select(g=>(bool)G(g,"active")).ToArray();int slot=(int)Call(gt,null,"NewGore",position,velocity,id,1f);rows.Add(new{id,state,seed,position=V(position),velocity=V(velocity),occupied,blocked=state=="paused"||state=="server"||state=="generating",before,slot,body=slot<600?Body(A("gore").GetValue(slot)):null,after=R(),occupiedAfter=A("gore").Cast<object>().Take(600).Select(g=>(bool)G(g,"active")).ToArray()});
  }S(main,"gamePaused",false);S(main,"netMode",0);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",false);return rows;
 }
 static SpriteBatch DrawSetup(){
  S(main,"dedServ",true);Call(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);
  var cm=T("Terraria.Graphics.Capture.CaptureManager");var manager=G(cm,"Instance");var ct=T("Terraria.Graphics.Capture.CaptureCamera");var camera=RuntimeHelpers.GetUninitializedObject(ct);GC.SuppressFinalize(camera);S(camera,"_captureLock",new object());S(camera,"_renderQueue",New(Field(ct,"_renderQueue").FieldType));S(ct,"CameraExists",true);S(main,"CaptureModeDisabled",true);S(manager,"_camera",camera);
  var batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);
  foreach(var name in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var field=Field(typeof(SpriteBatch),name);field.SetValue(batch,Array.CreateInstance(field.FieldType.GetElementType(),1024));}
  S(batch,"beginCalled",true);S(batch,"numSprites",0);S(main,"spriteBatch",batch);
  return batch;
 }
 static object Draw(){var batch=DrawSetup();
  var rows=new List<object>();
  foreach(int id in new[]{3,2})foreach(int direction in new[]{-1,1})foreach(float scale in new[]{.75f,1f,1.3f})foreach(float offset in new[]{0f,3.5f,-2.25f})foreach(int frame in Enumerable.Range(0,id==3?3:2))foreach(int alpha in new[]{0,128,255}){
   Array.Clear((int[])G(npc,"spawnSlotProtected"));
   foreach(var actor in A("npc"))S(actor,"active",false);int slot=(int)Call(npc,null,"NewNPC",null,3920,2400,id,0,0f,0f,0f,0f,255);var n=A("npc").GetValue(slot);
   S(n,"position",new Vector2(3910.75f,2360.25f));S(n,"direction",direction);S(n,"spriteDirection",direction);S(n,"scale",scale);S(n,"rotation",.17f);S(n,"gfxOffY",offset);S(n,"alpha",alpha);S(n,"frame",new Rectangle(0,frame*(id==3?48:24),38,id==3?48:24));
   S(batch,"numSprites",0);var screen=new Vector2(3400.25f,1900.5f);var before=Body(n);var rngBefore=R();Call(main,instance,"DrawNPCDirect",batch,n,false,screen);
   var infos=(Array)G(batch,"spriteInfos");int count=(int)G(batch,"numSprites");
   var sprites=Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var fields=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)B(z):v is Color c?c.PackedValue:v;});int hash=Convert.ToInt32(fields["textureHash"]);return new{texture=textures.Single(t=>t.Key.GetHashCode()==hash).Value,fields};}).ToArray();
   var alphaSamples=new List<object>();foreach(var color in new[]{Color.White,new Color(19,120,231,123),new Color(255,1,128,255),Color.Transparent}){
    var result=(Color)Call(npc,n,"GetAlpha",color);alphaSamples.Add(new{light=new[]{(int)color.R,color.G,color.B,color.A},result=new[]{(int)result.R,result.G,result.B,result.A}});
   }
   var center=(Vector2)P(n,"Center");var light=(Color)Call(T("Terraria.Lighting"),null,"GetColor",(int)(center.X/16),(int)(center.Y/16));rows.Add(new{id,before,after=Body(n),screen=V(screen),light=new[]{(int)light.R,light.G,light.B,light.A},alphaSamples,sprites,rngBefore,rngAfter=R()});
  }return rows;
 }
 static object GoreDraw(){
  var batch=DrawSetup();Fill("gore");var gt=T("Terraria.Gore");var rows=new List<object>();var screen=new Vector2(3400.25f,1900.5f);S(main,"screenPosition",screen);
  foreach(int id in new[]{1,2,3,4,5})foreach(float scale in new[]{.75f,1f,1.3f})foreach(int alpha in new[]{0,100,254})foreach(float angle in new[]{0f,.17f}){
   foreach(var old in A("gore"))S(old,"active",false);int slot=(int)Call(gt,null,"NewGore",new Vector2(3910.75f,2320.25f),Vector2.Zero,id,scale);if(slot>=600)throw new InvalidOperationException("gore draw birth");var g=A("gore").GetValue(slot);S(g,"alpha",alpha);S(g,"rotation",angle);var before=Body(g);var rngBefore=R();S(batch,"numSprites",0);Call(main,instance,"DrawGore");
   var infos=(Array)G(batch,"spriteInfos");int count=(int)G(batch,"numSprites");var sprites=Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var fields=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)B(z):v is Color c?c.PackedValue:v;});int hash=Convert.ToInt32(fields["textureHash"]);return new{texture=textures.Single(t=>t.Key.GetHashCode()==hash).Value,fields};}).ToArray();
   var alphaSamples=new List<object>();foreach(var color in new[]{Color.White,new Color(19,120,231,123),new Color(255,1,128,255),Color.Transparent}){var result=(Color)Call(gt,g,"GetAlpha",color);alphaSamples.Add(new{light=new[]{(int)color.R,color.G,color.B,color.A},result=new[]{(int)result.R,result.G,result.B,result.A}});}
   rows.Add(new{id,before,screen=V(screen),light=new[]{0,0,0,255},sprites,alphaSamples,rngBefore,rngAfter=R()});
  }return rows;
 }
 static void Font(){
  var ft=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"ReLogic.dll")).GetType("ReLogic.Graphics.DynamicSpriteFont",true);
  var font=New(ft,0f,18,'x');var glyphType=Field(ft,"_defaultCharacterData").FieldType;var glyph=RuntimeHelpers.GetUninitializedObject(glyphType);
  foreach(var f in glyphType.GetFields(F).Where(f=>!f.IsStatic)){if(f.FieldType==typeof(Rectangle))f.SetValue(glyph,new Rectangle(0,0,8,16));if(f.FieldType==typeof(Vector3))f.SetValue(glyph,new Vector3(0,8,0));}
  S(font,"_defaultCharacterData",glyph);S(font,"_spriteCharacters",Array.CreateInstance(glyphType,0));
  var fonts=T("Terraria.GameContent.FontAssets");var af=Field(fonts,"MouseText");var asset=New(af.FieldType,"Declared/MonospaceFixture");asset.GetType().GetProperty("Value",F).SetValue(asset,font);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));af.SetValue(null,asset);S(fonts,"ItemStack",asset);var texts=Array.CreateInstance(af.FieldType,2);texts.SetValue(asset,0);texts.SetValue(asset,1);S(fonts,"CombatText",texts);
 }
 static object Shape(object o,int depth=0){if(o==null||depth>12)return null;if(o is string||o.GetType().IsPrimitive)return o;if(o is IEnumerable es)return es.Cast<object>().Select(x=>Shape(x,depth+1)).ToArray();return new{type=o.GetType().FullName,fields=o.GetType().GetFields(F).Where(f=>!f.IsStatic).ToDictionary(f=>f.Name,f=>Shape(f.GetValue(o),depth+1)),chains=o.GetType().GetProperty("ChainedRules",F)?.GetValue(o) is IEnumerable cs?cs.Cast<object>().Select(x=>Shape(x,depth+1)).ToArray():null};}
 static object Items()=>A("item").Cast<object>().Where(o=>(bool)P(o,"active")).Select(o=>new{type=P(o,"type"),count=P(o,"stack"),prefix=P(o,"prefix"),position=V((Vector2)G(o,"position")),velocity=V((Vector2)G(o,"velocity")),width=G(o,"width"),height=G(o,"height")}).ToArray();
 static object Defaults(){
  var rows=new List<object>();foreach(int id in new[]{3,2}){var n=New(npc);Call(npc,n,"SetDefaults",id);int banner=(int)Call(npc,n,"BannerID");object Sound(string field){var s=G(n,field);return new{type=G(s,"SoundId"),style=P(s,"Style"),volume=B((float)P(s,"Volume")),shape=Shape(s)};}rows.Add(new{id,body=Body(n),hit=Sound("HitSound"),death=Sound("DeathSound"),banner,bannerItem=Call(T("Terraria.GameContent.BannerSystem"),null,"BannerToItem",banner)});}return rows;
 }
 static object Combat(string mode){
  Font();S(main,"BestiaryTracker",New(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));S(main,"ShopHelper",New(T("Terraria.GameContent.ShopHelper")));
  Call(T("Terraria.ID.ContentSamples"),null,"Initialize");var lm=T("Terraria.Localization.LanguageManager");Call(lm,G(lm,"Instance"),"SetLanguage",1);Call(T("Terraria.Lang"),null,"InitializeLegacyLocalization");
  var db=New(T("Terraria.GameContent.ItemDropRules.ItemDropDatabase"));S(main,"ItemDropsDB",db);S(main,"ItemDropSolver",New(T("Terraria.GameContent.ItemDropRules.ItemDropResolver"),db));Call(db.GetType(),db,"Populate");
  var bestiary=New(T("Terraria.GameContent.Bestiary.BestiaryDatabase"));S(main,"BestiaryDB",bestiary);var populator=New(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));Call(populator.GetType(),populator,"Populate",bestiary);
  var rules=new List<object>();foreach(int id in new[]{3,2})rules.Add(new{id,specific=Shape(Call(db.GetType(),db,"GetRulesForNPCID",id,false)),full=Shape(Call(db.GetType(),db,"GetRulesForNPCID",id,true))});
  var prefixes=new List<object>();foreach(int id in new[]{216,1304,5332}){
   var item=New(T("Terraria.Item"));Call(item.GetType(),item,"SetDefaults",id);var pool=(int[])Call(item.GetType(),item,"GetRollablePrefixes");var rejected=new List<int>();
   var method=item.GetType().GetMethod("TryGetPrefixStatMultipliersForItem",F);
   foreach(int prefix in pool??Array.Empty<int>()){
    var pars=method.GetParameters();var values=new object[pars.Length];values[0]=prefix;
    for(int i=1;i<pars.Length;i++)values[i]=pars[i].ParameterType.GetElementType()==typeof(float)?(object)(i==pars.Length-1?0f:1f):0;
    if(!(bool)method.Invoke(item,values))rejected.Add(prefix);
   }
   prefixes.Add(new{id,pool,rejected,canPrefix=Call(item.GetType(),item,"CanHavePrefixes")});
  }
  if(mode=="metadata")return new{mode,rules,prefixes};
  var rows=new List<object>();var player=A("player").GetValue(0);
  foreach(int id in new[]{3,2})foreach(int seed in Enumerable.Range(0,mode=="loot"?4096:24)){
   InitAudio();
   Array.Clear((int[])G(npc,"spawnSlotProtected"));
   foreach(var actor in A("npc"))S(actor,"active",false);foreach(var name in new[]{"dust","gore","item","combatText"})Fill(name);
   for(int i=0;i<A("dust").Length;i++)S(A("dust").GetValue(i),"dustIndex",i);
   int slot=(int)Call(npc,null,"NewNPC",null,3920,2400,id,0,0f,0f,0f,0f,255);var n=A("npc").GetValue(slot);S(n,"target",0);S(n,"position",new Vector2(3910.75f,2360.25f));S(n,"velocity",new Vector2(1.25f,-2));
   if(slot>=200 || (int)G(n,"type")!=id)throw new InvalidOperationException("NewNPC did not allocate the requested enemy");
   S(player,"statManaMax",20);S(player,"statManaMax2",20);S(player,"statLife",seed%3==1?60:100);S(player,"statMana",seed%3==2?10:20);S(main,"rand",New(random,seed));
   if(mode=="loot"||mode=="effects"&&seed%2==1)S(n,"life",0);
   object playerBefore=null,playerAfter=null;
   if(mode=="contact"){
    player=New(T("Terraria.Player"));A("player").SetValue(player,0);S(player,"whoAmI",0);S(player,"active",true);S(player,"width",20);S(player,"height",42);S(player,"position",(Vector2)G(n,"position")+new Vector2(seed%2==0?6:-11,1));
    S(player,"statLife",100);S(player,"statLifeMax",100);S(player,"statLifeMax2",100);S(player,"statDefense",new[]{0,14,28,100}[seed%4]);S(player,"immune",seed%5==0);S(player,"immuneTime",seed%5==0?1:0);S(player,"lifeRegenTime",55f);playerBefore=Body(player);
   }
   var before=Body(n);var rngBefore=R();object dealt=null;
   if(mode=="loot")Call(npc,n,"NPCLoot");
   else if(mode=="effects")Call(npc,n,"HitEffect",seed%3-1,(double)(seed%5*7));
   else if(mode=="contact"){Call(player.GetType(),player,"Update_NPCCollision");playerAfter=Body(player);}
   else dealt=Call(npc,n,"StrikeNPC_Inner",seed%8*7,3.75f,seed%3-1,seed%4==3,false,0);
   rows.Add(new{id,seed,audioOn,voiceOps=voiceOps.ToArray(),before,rngBefore,after=Body(n),rngAfter=R(),dealt,playerBefore,playerAfter,items=Items(),dust=A("dust").Cast<object>().Where(d=>(bool)G(d,"active")).Select(Body).ToArray(),gore=A("gore").Cast<object>().Where(d=>(bool)G(d,"active")).Select(Body).ToArray()});
  }return new{mode,rules,prefixes,rows};
 }
 public static void Main(string[] args){var dir=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(dir,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir,"Terraria.exe"));Init(args[1]);
  var cases=new List<object>();object combat=null;string mode=args.Length>3?args[3]:"update";
  audioOn=mode.Contains("audio");
  if(mode=="gore-boundary")combat=GoreBoundary();
  else if(mode=="defaults")combat=Defaults();
  else if(mode=="sound-audio")combat=SoundTrace();
  else if(mode=="extended")foreach(int id in new[]{3,2})foreach(string name in new[]{"scaled-small","scaled-large","immune","life-zero","target-switch"})cases.Add(Scenario(id,name,400,8127));
  else if(mode=="door"||mode=="door-audio"){cases.Add(Scenario(3,"door",1200,4242));}
  else if(mode=="audio-boundary"){
   int found=-1;var ctor=random.GetConstructor(new[]{typeof(int)});var next=random.GetMethod("Next",F,null,new[]{typeof(int)},null);
   for(int seed=0;seed<5000000;seed++){var search=ctor.Invoke(new object[]{seed});if((int)next.Invoke(search,new object[]{1000})==1){var altered=ctor.Invoke(new object[]{seed});if((int)next.Invoke(altered,new object[]{999})==0){found=seed;break;}}}
   if(found<0)throw new InvalidOperationException("1000/999 boundary seed missing");cases.Add(Scenario(3,"flat",32,found));
  }
  else if(mode=="audio-update"){
   foreach(int id in new[]{3,2})foreach(string name in new[]{"flat","day","water","wall","water-toggle"})cases.Add(Scenario(id,name,1200,4242));cases.Add(Scenario(3,"multi",1200,24121));
   int found=0;for(int seed=0;found<12&&seed<50000;seed++){var search=New(random,seed);if((int)Call(random,search,"Next",1000)==0){cases.Add(Scenario(3,"flat",120,seed));found++;}}if(found!=12)throw new InvalidOperationException("targeted groan seeds missing");
  }
  else if(mode=="update")foreach(int id in new[]{3,2})foreach(string name in new[]{"flat","air","day","dead","far","hit","wall","step","cliff","water"})cases.Add(Scenario(id,name,name=="wall"?1000:400,4242));else if(mode=="multi")cases.Add(Scenario(3,"multi",1200,24121));else if(mode=="draw")combat=Draw();else if(mode=="gore-draw")combat=GoreDraw();else if(mode=="gore")combat=GoreTrace();else combat=Combat(mode);
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[2],projection="Uninitialized Main; real loaded assets with texture-size metadata and optional recording sound device; no physical GPU/audio; original game methods intact; ignoreErrors=false; combat font is a declared monospace fixture; draw modes use an inactive CaptureCamera projection",cases,combat});Console.WriteLine("captured "+mode+" "+cases.Count+" complete-method scenarios");
 }
}
