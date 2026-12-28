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

// Eye of Cthulhu reference capture. Every game method runs intact; only resource initial state is
// projected (uninitialized Main, texture-size metadata, no audio device / GPU). The optional
// "natural" mode loads a copy of Terraria.exe to which PhaseSlice.cs ADDED one method (an exact copy
// of Main.UpdateTime IL0758..end); no original method body is changed.
public static class EyeProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game; static Type main,npc,random; static object instance;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(;t!=null;t=t.BaseType){var f=t.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(n);}
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object P(object o,string n)=>o.GetType().GetProperty(n,F).GetValue(o);
 static object New(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object Call(Type t,object o,string n,params object[] a){try{return t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);}catch(TargetInvocationException e)when(e.InnerException!=null){System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}}
 static uint B(float x)=>BitConverter.SingleToUInt32Bits(x);
 static ulong D(double x)=>BitConverter.DoubleToUInt64Bits(x);
 static object V(Vector2 v)=>new[]{B(v.X),B(v.Y)};
 static object R(){var r=G(main,"rand");return new{index=G(r,"inext"),table=((int[])G(r,"SeedArray")).ToArray()};}
 static Array A(string n)=>(Array)G(main,n);
 static Array AStatic(Type t,string n)=>(Array)G(t,n);
 static void Fill(string n){var a=A(n);for(int i=0;i<a.Length;i++)a.SetValue(New(a.GetType().GetElementType()),i);}
 static object Body(object n){var d=new Dictionary<string,object>();
  foreach(var f in n.GetType().GetFields(F).Where(f=>!f.IsStatic)){
   object v=f.GetValue(n); if(v is float x)d[f.Name]=B(x);else if(v is double y)d[f.Name]=D(y);else if(v is Vector2 p)d[f.Name]=V(p);else if(v is Rectangle z)d[f.Name]=new[]{z.X,z.Y,z.Width,z.Height};else if(v is Color c)d[f.Name]=new[]{(int)c.R,c.G,c.B,c.A};else if(v is float[] af)d[f.Name]=af.Select(B).ToArray();else if(v is Vector2[] av)d[f.Name]=av.Select(V).ToArray();else if(v is Array ar&&ar.Rank==1&&ar.GetType().GetElementType().IsPrimitive)d[f.Name]=ar.Clone();else if(v is int || v is bool || v is byte || v is short || v is ushort || v is string)d[f.Name]=v;
  }return d;
 }
 // The NPC fields the Lean model covers, every tick.
 static object Npc(object n,int slot){
  var fr=(Rectangle)G(n,"frame");var tr=(Rectangle)G(n,"targetRect");
  return new{slot,active=G(n,"active"),type=G(n,"type"),position=V((Vector2)G(n,"position")),velocity=V((Vector2)G(n,"velocity")),
   oldPosition=V((Vector2)G(n,"oldPosition")),oldVelocity=V((Vector2)G(n,"oldVelocity")),direction=G(n,"direction"),directionY=G(n,"directionY"),
   oldDirection=G(n,"oldDirection"),oldDirectionY=G(n,"oldDirectionY"),spriteDirection=G(n,"spriteDirection"),target=G(n,"target"),oldTarget=G(n,"oldTarget"),
   ai=((float[])G(n,"ai")).Select(B).ToArray(),localAI=((float[])G(n,"localAI")).Select(B).ToArray(),rotation=B((float)G(n,"rotation")),
   life=G(n,"life"),lifeMax=G(n,"lifeMax"),damage=G(n,"damage"),defense=G(n,"defense"),timeLeft=G(n,"timeLeft"),frameY=fr.Y,frameW=fr.Width,frameH=fr.Height,
   frameCounter=D((double)G(n,"frameCounter")),netUpdate=G(n,"netUpdate"),netSpam=G(n,"netSpam"),justHit=G(n,"justHit"),despawnEncouraged=G(n,"despawnEncouraged"),
   targetRect=new[]{tr.X,tr.Y,tr.Width,tr.Height},reflectsProjectiles=G(n,"reflectsProjectiles"),soundDelay=G(n,"soundDelay"),wet=G(n,"wet"),
   gfxOffY=B((float)G(n,"gfxOffY")),immuneSum=((int[])G(n,"immune")).Sum(),
   oldPos=((Vector2[])G(n,"oldPos")).Select(V).ToArray(),oldRot=((float[])G(n,"oldRot")).Select(B).ToArray(),
   targetSetFrame=G(n,"targetSetFrame"),whoAmI=G(n,"whoAmI")};
 }
 static object Npcs()=>Enumerable.Range(0,200).Select(i=>(i,A("npc").GetValue(i))).Where(p=>(bool)G(p.Item2,"active")||(int)G(p.Item2,"type")!=0).Select(p=>Npc(p.Item2,p.Item1)).ToArray();
 static object Dusts()=>Enumerable.Range(0,6000).Select(i=>A("dust").GetValue(i)).Where(d=>(bool)G(d,"active")).Select(d=>{var fr=(Rectangle)G(d,"frame");return new{slot=G(d,"dustIndex"),type=G(d,"type"),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),scale=B((float)G(d,"scale")),alpha=G(d,"alpha"),noGravity=G(d,"noGravity"),frame=new[]{fr.X,fr.Y,fr.Width,fr.Height},rotation=B((float)G(d,"rotation"))};}).ToArray();
 static object Gores()=>Enumerable.Range(0,600).Select(i=>(i,A("gore").GetValue(i))).Where(p=>(bool)G(p.Item2,"active")).Select(p=>new{slot=p.Item1,type=G(p.Item2,"type"),position=V((Vector2)G(p.Item2,"position")),velocity=V((Vector2)G(p.Item2,"velocity")),scale=B((float)G(p.Item2,"scale")),rotation=B((float)G(p.Item2,"rotation")),timeLeft=G(p.Item2,"timeLeft"),alpha=G(p.Item2,"alpha")}).ToArray();
 static object Items()=>Enumerable.Range(0,A("item").Length).Select(i=>(i,A("item").GetValue(i))).Where(p=>(bool)P(p.Item2,"active")).Select(p=>new{slot=p.Item1,type=P(p.Item2,"type"),stack=P(p.Item2,"stack"),prefix=P(p.Item2,"prefix"),position=V((Vector2)G(p.Item2,"position")),velocity=V((Vector2)G(p.Item2,"velocity")),width=G(p.Item2,"width"),height=G(p.Item2,"height")}).ToArray();
 static List<object> chat=new();
 static object Chat(){
  var list=new List<object>();
  try{var monitor=G(main,"chatMonitor");var msgs=(IEnumerable)G(monitor,"_messages");foreach(var m in msgs){var d=new Dictionary<string,object>();foreach(var f in m.GetType().GetFields(F).Where(f=>!f.IsStatic)){var v=f.GetValue(m);if(v is string||v is int||v is bool)d[f.Name]=v;else if(v is Color c)d[f.Name]=c.PackedValue;}foreach(var pr in m.GetType().GetProperties(F)){try{var v=pr.GetValue(m);if(v is string)d["p:"+pr.Name]=v;}catch{}}list.Add(d);}}
  catch(Exception e){list.Add(new{error=e.GetType().Name+": "+e.Message});}
  return list;
 }
 static void ClearChat(){try{var monitor=G(main,"chatMonitor");Call(monitor.GetType(),monitor,"Clear");}catch{}}
 static void Assets(string path){
  var rf=Field(main,"Assets");var rt=rf.FieldType.Assembly.GetType("ReLogic.Content.AssetRepository",true);var repo=New(rt,null,null,false);
  var request=rt.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition&&m.GetParameters().Length==2).MakeGenericMethod(typeof(Texture2D));
  var mode=Enum.ToObject(request.GetParameters()[1].ParameterType,0);
  var npcs=AStatic(T("Terraria.GameContent.TextureAssets"),"Npc");
  foreach(var p in JsonDocument.Parse(File.ReadAllText(path)).RootElement.EnumerateObject()){
   var asset=request.Invoke(repo,new[]{(object)p.Name,mode});var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);
   S(tex,"<Width>k__BackingField",p.Value.GetProperty("width").GetInt32());S(tex,"<Height>k__BackingField",p.Value.GetProperty("height").GetInt32());
   asset.GetType().GetProperty("Value",F).SetValue(asset,tex);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));
   if(p.Name.StartsWith("Images/NPC_")&&int.TryParse(p.Name.Substring(11),out int id))npcs.SetValue(asset,id);
   if(p.Name.StartsWith("Images/Gore_")&&int.TryParse(p.Name.Substring(12),out int gore))AStatic(T("Terraria.GameContent.TextureAssets"),"Gore").SetValue(asset,gore);
  }rf.SetValue(null,repo);
 }
 static void Font(){
  var ft=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"ReLogic.dll")).GetType("ReLogic.Graphics.DynamicSpriteFont",true);
  var font=New(ft,0f,18,'x');var glyphType=Field(ft,"_defaultCharacterData").FieldType;var glyph=RuntimeHelpers.GetUninitializedObject(glyphType);
  foreach(var f in glyphType.GetFields(F).Where(f=>!f.IsStatic)){if(f.FieldType==typeof(Rectangle))f.SetValue(glyph,new Rectangle(0,0,8,16));if(f.FieldType==typeof(Vector3))f.SetValue(glyph,new Vector3(0,8,0));}
  S(font,"_defaultCharacterData",glyph);S(font,"_spriteCharacters",Array.CreateInstance(glyphType,0));
  var fonts=T("Terraria.GameContent.FontAssets");var af=Field(fonts,"MouseText");var asset=New(af.FieldType,"Declared/MonospaceFixture");asset.GetType().GetProperty("Value",F).SetValue(asset,font);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));af.SetValue(null,asset);S(fonts,"ItemStack",asset);
  var texts=Array.CreateInstance(af.FieldType,5);for(int i=0;i<5;i++)texts.SetValue(asset,i);S(fonts,"CombatText",texts);S(fonts,"DeathText",asset);
 }
 public const int W=1000,H=600,Floor=250;
 static object player0;
 static void Init(string metadata){
  Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"save"));S(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));
  main=T("Terraria.Main");npc=T("Terraria.NPC");random=T("Terraria.Utilities.UnifiedRandom");instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"dedServ",true);S(main,"rand",New(random,42));Call(main,null,"Initialize_TileAndNPCData1");Call(main,null,"Initialize_TileAndNPCData2");Assets(metadata);
  S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"leftWorld",0f);S(main,"rightWorld",W*16f);S(main,"topWorld",0f);S(main,"bottomWorld",H*16f);S(main,"worldSurface",300d);S(main,"rockLayer",400d);
  S(main,"netMode",0);S(main,"gameMenu",false);S(main,"ignoreErrors",false);S(main,"myPlayer",0);S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(main,"dayTime",false);S(main,"time",10000d);S(main,"hardMode",false);S(main,"halloween",false);S(main,"xMas",false);
  var tt=T("Terraria.Tile");var tiles=Array.CreateInstance(tt,W,H);var active=tt.GetMethod("active",F,null,new[]{typeof(bool)},null);
  for(int x=0;x<W;x++)for(int y=0;y<H;y++){var tile=New(tt);if(y>=Floor){active.Invoke(tile,new object[]{true});S(tile,"type",(ushort)0);}tiles.SetValue(tile,x,y);}S(main,"tile",tiles);S(main,"Map",New(T("Terraria.Map.WorldMap"),W,H));
  foreach(var name in new[]{"player","npc","projectile","dust","item","gore","combatText"})Fill(name);
  for(int i=0;i<A("dust").Length;i++)S(A("dust").GetValue(i),"dustIndex",i);
  player0=A("player").GetValue(0);S(player0,"whoAmI",0);S(player0,"active",true);S(player0,"width",20);S(player0,"height",42);S(player0,"statLife",400);S(player0,"statLifeMax",400);S(player0,"statLifeMax2",400);S(player0,"statDefense",20);
  S(main,"dedServ",false);
  S(main,"chatMonitor",New(T("Terraria.GameContent.UI.Chat.RemadeChatMonitor")));
  foreach(var name in new[]{"sittingManager","sleepingManager"})if(G(main,name)==null){S(main,name,New(Field(main,name).FieldType));Console.WriteLine("init "+name);}
  Font();S(main,"BestiaryTracker",New(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));S(main,"ShopHelper",New(T("Terraria.GameContent.ShopHelper")));
  Call(T("Terraria.ID.ContentSamples"),null,"Initialize");var lm=T("Terraria.Localization.LanguageManager");Call(lm,G(lm,"Instance"),"SetLanguage",1);Call(T("Terraria.Lang"),null,"InitializeLegacyLocalization");
  var db=New(T("Terraria.GameContent.ItemDropRules.ItemDropDatabase"));S(main,"ItemDropsDB",db);S(main,"ItemDropSolver",New(T("Terraria.GameContent.ItemDropRules.ItemDropResolver"),db));Call(db.GetType(),db,"Populate");
  var bestiary=New(T("Terraria.GameContent.Bestiary.BestiaryDatabase"));S(main,"BestiaryDB",bestiary);var populator=New(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));Call(populator.GetType(),populator,"Populate",bestiary);
 }
 static void PlacePlayer(Vector2 pos){S(player0,"position",pos);var c=pos+new Vector2(10,21);S(main,"screenPosition",new Vector2(c.X-960,c.Y-540));}
 static object PlayerRec(){var p=player0;return new{position=V((Vector2)G(p,"position")),velocity=V((Vector2)G(p,"velocity")),width=G(p,"width"),height=G(p,"height"),active=G(p,"active"),dead=G(p,"dead"),ghost=G(p,"ghost"),aggro=G(p,"aggro"),screen=V((Vector2)G(main,"screenPosition")),nearby=B((float)G(p,"nearbyActiveNPCs"))};}
 static void Reset(int seed,bool day,double time){
  Array.Clear((int[])G(npc,"spawnSlotProtected"));
  foreach(var name in new[]{"npc","dust","gore","item"})Fill(name);
  for(int i=0;i<A("dust").Length;i++)S(A("dust").GetValue(i),"dustIndex",i);
  S(main,"rand",New(random,seed));S(main,"dayTime",day);S(main,"time",time);
  S(npc,"downedBoss1",false);S(T("Terraria.WorldGen"),"spawnEye",false);S(T("Terraria.WorldGen"),"crimson",false);S(npc,"EoCKilledToday",false);
  S(player0,"dead",false);S(player0,"ghost",false);S(player0,"active",true);S(player0,"velocity",Vector2.Zero);S(player0,"itemTime",0);S(player0,"itemTimeMax",0);S(player0,"itemAnimation",0);
  PlacePlayer(new Vector2(8000,Floor*16-42));ClearChat();
 }
 static object Statics(){
  var sets=T("Terraria.ID.NPCID+Sets");
  object Set(string name,int id){var a=(Array)G(sets,name);return a.GetValue(id);}
  return new{
   trailingMode4=Set("TrailingMode",4),trailingMode5=Set("TrailingMode",5),trailCache4=Set("TrailCacheLength",4),trailCache5=Set("TrailCacheLength",5),
   cannotSlot0_4=Set("CannotSpawnInSlot0",4),cannotSlot0_5=Set("CannotSpawnInSlot0",5),reverse4=Set("SearchSpawnSlotsInReverse",4),reverse5=Set("SearchSpawnSlotsInReverse",5),
   frameCount4=((int[])G(main,"npcFrameCount"))[4],frameCount5=((int[])G(main,"npcFrameCount"))[5],
   activeTime=G(npc,"activeTime"),activeRangeX=G(npc,"activeRangeX"),activeRangeY=G(npc,"activeRangeY"),spawnSpaceX=G(T("Terraria.NPC+Spawner"),"spawnSpaceX"),spawnSpaceY=G(T("Terraria.NPC+Spawner"),"spawnSpaceY"),
   maxDustToDraw=G(main,"maxDustToDraw"),bossHead50=Set("BossHeadTextures",50),trailing50=Set("TrailingMode",50),trailing1=Set("TrailingMode",1),frameCount50=((int[])G(main,"npcFrameCount"))[50],frameCount1=((int[])G(main,"npcFrameCount"))[1],cacheMax=G(npc,"kingSlimePointCacheSizeMax"),cannot50=Set("CannotSpawnInSlot0",50),cannot1=Set("CannotSpawnInSlot0",1),cannot670=Set("CannotSpawnInSlot0",670),
   defaults=new[]{50,1,670}.Select(id=>{var n=New(npc);Call(npc,n,"SetDefaults",id);return new{id,body=Body(n),hit=Shape(G(n,"HitSound")),death=Shape(G(n,"DeathSound"))};}).ToArray(),
   rules=new[]{50,1}.Select(id=>{var db=G(main,"ItemDropsDB");return new{id,specific=Shape(Call(db.GetType(),db,"GetRulesForNPCID",id,false)),full=Shape(Call(db.GetType(),db,"GetRulesForNPCID",id,true))};}).ToArray()};
 }
 static object Shape(object o,int depth=0){if(o==null||depth>10)return null;if(o is string||o.GetType().IsPrimitive||o.GetType().IsEnum)return o.ToString();if(o is IEnumerable es)return es.Cast<object>().Select(x=>Shape(x,depth+1)).ToArray();return new{type=o.GetType().FullName,fields=o.GetType().GetFields(F).Where(f=>!f.IsStatic).ToDictionary(f=>f.Name,f=>Shape(f.GetValue(o),depth+1))};}

 // --- Suspicious Looking Eye ------------------------------------------------------------------
 static object Summon(){
  var rows=new List<object>();
  foreach(var c in new[]{("day",true,false,1001),("present",false,true,1002),("night",false,false,1003),("night2",false,false,1004)}){
   Reset(c.Item4,c.Item2,c.Item2?20000d:12000d);
   if(c.Item3){int slot=(int)Call(npc,null,"NewNPC",null,7000,3000,4,0,0f,0f,0f,0f,255);}
   var item=New(T("Terraria.Item"));Call(item.GetType(),item,"SetDefaults",43);((Array)G(player0,"inventory")).SetValue(item,0);
   S(player0,"itemAnimation",30);S(player0,"itemAnimationMax",30);S(player0,"itemTime",0);S(T("Terraria.WorldGen"),"spawnEye",true);
   var before=R();var npcsBefore=Npcs();
   bool canUse=(bool)Call(player0.GetType(),player0,"SummonItemCheck",item);
   Call(player0.GetType(),player0,"ItemCheck_UseBossSpawners",0,item);
   rows.Add(new{name=c.Item1,day=c.Item2,present=c.Item3,seed=c.Item4,canUse,before,npcsBefore,after=R(),npcs=Npcs(),itemTime=G(player0,"itemTime"),itemTimeMax=G(player0,"itemTimeMax"),
    useTime=G(item,"useTime"),useAnimation=G(item,"useAnimation"),spawnEye=G(T("Terraria.WorldGen"),"spawnEye"),player=PlayerRec(),chat=Chat(),ticker=G(main,"EverLastingTicker")});
  }return rows;
 }
 // --- natural: exact UpdateTime IL0758..end copy -----------------------------------------------
 static object Natural(){
  var rows=new List<object>();
  foreach(var c in new[]{(2001,5000d,4999d),(2002,4861d,4860d),(2003,9000d,8999d)}){
   Reset(c.Item1,false,c.Item2);S(T("Terraria.WorldGen"),"spawnEye",true);
   var before=R();
   Call(main,null,"ProbeWorldTimePhase",c.Item3);
   rows.Add(new{seed=c.Item1,time=D(c.Item2),entryTime=D(c.Item3),before,after=R(),npcs=Npcs(),spawnEye=G(T("Terraria.WorldGen"),"spawnEye"),timeAfter=D((double)G(main,"time")),dayTime=G(main,"dayTime"),player=PlayerRec(),chat=Chat(),ticker=G(main,"EverLastingTicker")});
  }return rows;
 }
 // --- fights -------------------------------------------------------------------------------------
 static object Fight(string name,int seed,int ticks){
  Reset(seed,false,12000d);
  var spawnBefore=R();
  Call(npc,null,"SpawnOnPlayer",0,4,0f,0f,0f,0f);
  int eye=-1;for(int i=0;i<200;i++){var n=A("npc").GetValue(i);if((bool)G(n,"active")&&(int)G(n,"type")==4)eye=i;}
  var spawn=new{before=spawnBefore,after=R(),npcs=Npcs(),chat=Chat(),birth=eye<0?null:Body(A("npc").GetValue(eye)),ticker=G(main,"EverLastingTicker")};
  ClearChat();
  var rows=new List<object>();
  for(int tick=0;tick<ticks;tick++){
   foreach(var d in A("dust"))S(d,"active",false);foreach(var g in A("gore"))S(g,"active",false);
   // scripted inputs (recorded, then mirrored by the replay)
   double phase=tick/97.0;var basePos=new Vector2(8000,Floor*16-42);
   var pos=name=="still"?basePos:basePos+new Vector2((float)Math.Round(260*Math.Sin(phase)),(float)Math.Round(-60*Math.Abs(Math.Sin(phase*0.7))));
   PlacePlayer(pos);
   string ev=null;
   var eyeNpc=eye>=0?A("npc").GetValue(eye):null;
   if(name=="fight"&&eyeNpc!=null){
    if(tick==700){S(eyeNpc,"life",1399);ev="life1399";}
    if(tick==1500){S(eyeNpc,"life",0);ev="kill";}
   }
   if(name=="dawn"&&tick==400){S(main,"dayTime",true);S(main,"time",0d);ev="dawn";}
   if(name=="dead"&&tick==300){S(player0,"dead",true);ev="playerDead";}
   if(name=="servants"&&tick==900){
    for(int i=0;i<200;i++){var n=A("npc").GetValue(i);if((bool)G(n,"active")&&(int)G(n,"type")==5){S(n,"life",0);ev="servantKill"+i;break;}}
   }
   var before=R();object deathRecord=null;
   if(ev!=null&&(ev=="kill"||ev.StartsWith("servantKill"))){
    int slot=ev=="kill"?eye:int.Parse(ev.Substring(11));var dn=A("npc").GetValue(slot);var b0=R();
    Call(npc,dn,"checkDead");
    deathRecord=new{slot,before=b0,after=R(),items=Items(),downedBoss1=G(npc,"downedBoss1"),eocKilledToday=G(npc,"EoCKilledToday"),chat=Chat(),npc=Npc(dn,slot)};
    ClearChat();
   }
   var mid=R();
   Call(npc,null,"UpdateProtectedSpawnSlots");
   Call(main,instance,"UpdateWorld_NPCs");
   rows.Add(new{tick,ev,player=PlayerRec(),dayTime=G(main,"dayTime"),before,mid,after=R(),death=deathRecord,npcs=Npcs(),dust=Dusts(),gore=Gores(),chat=Chat(),gravity=B((float)G(npc,"gravity"))});
   ClearChat();
   bool anyActive=false;for(int i=0;i<200;i++)if((bool)G(A("npc").GetValue(i),"active"))anyActive=true;
   if(!anyActive&&tick>10)break;
  }
  return new{name,seed,spawn,rows};
 }
 public static void Main(string[] args){var dir=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(dir,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  string mode=args[3];string exe="Terraria.exe";
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir,exe));Console.WriteLine("loaded "+game.Location+" "+game.FullName);Init(args[1]);Console.WriteLine("main from "+main.Assembly.Location+" probe="+(main.GetMethod("ProbeWorldTimePhase",F)!=null));
  object result;
  if(mode=="statics")result=Statics();
  else if(mode=="summon")result=Summon();
  else if(mode=="natural")result=Natural();
  else if(mode=="fight")result=new[]{Fight("fight",4242,3000),Fight("still",777,900)};
  else if(mode=="dawn")result=new[]{Fight("dawn",9090,3000),Fight("dead",3131,3000)};
  else if(mode=="servants")result=new[]{Fight("servants",5151,1000)};
  else throw new ArgumentException(mode);
  using var output=new FileStream(args[0],FileMode.CreateNew);
  JsonSerializer.Serialize(output,new{desktopSha256=args[2],mode,projection="Uninitialized Main; texture-size metadata; no audio device/GPU; original methods intact; ignoreErrors=false; monospace font fixture",result});
 }
}
