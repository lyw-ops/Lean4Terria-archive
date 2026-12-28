using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
static class CandleProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player,scene;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Invoke(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static object Snapshot(){var r=G(main,"rand");return new{types=((int[])G(player,"buffType")).Clone(),times=((int[])G(player,"buffTime")).Clone(),random=new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))}};}
 static object Trace(string name,int seed,int frames,string mode,int[] types=null,int[] times=null,int held=0,bool local=true,int[] immune=null){
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",local?0:1);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));
  var tt=(int[])G(player,"buffType");var tm=(int[])G(player,"buffTime");
  if(types!=null)Array.Copy(types,tt,types.Length);if(times!=null)Array.Copy(times,tm,times.Length);
  var inventory=(Array)G(player,"inventory");var item=inventory.GetValue(0);if(held!=0)Invoke(item,"SetDefaults",held);
  var initial=Snapshot();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   bool water=mode=="water"?tick<frames/2:mode=="all"?tick<frames/2:mode=="switch"?tick<10:mode=="pulse"?tick%2==0:false;
   bool peace=mode=="peace"?tick<frames/2:mode=="all"?tick<frames/2:mode=="switch"?tick>=5&&tick<15:false;
   bool shadow=mode=="shadow"?tick<frames/2:mode=="all"?tick<frames/2:mode=="switch"?tick>=12&&tick<22:false;
   S(scene,"ZoneWaterCandle",water);S(scene,"ZonePeaceCandle",peace);S(scene,"ZoneShadowCandle",shadow);
   if(held!=0&&tick==frames/2)Invoke(item,"SetDefaults",0);
   Invoke(scene,"AddPlayerEffects",player);var zones=new{water=(bool)G(scene,"ZoneWaterCandle"),peace=(bool)G(scene,"ZonePeaceCandle"),shadow=(bool)G(scene,"ZoneShadowCandle")};var heldType=(int)G(item,"type");
   Array.Clear((bool[])G(player,"buffImmune"));if(immune!=null)foreach(var id in immune)((bool[])G(player,"buffImmune"))[id]=true;
   Invoke(player,"ResetEffects");var before=Snapshot();Invoke(player,"ProbeCandleBuffs");var afterRefresh=Snapshot();
   Array.Clear((bool[])G(player,"buffImmune"));Invoke(player,"UpdateBuffs",local?0:1);var afterUpdate=Snapshot();
   Invoke(player,"ProbeClearExpiredBuffs");
   rows.Add(JsonSerializer.SerializeToElement(new{tick,water,peace,shadow,heldType,zones,before,afterRefresh,afterUpdate,after=Snapshot()}));
  }
  return new{name,seed,frames,mode,held,local,immune=immune??Array.Empty<int>(),initial,rows};
 }
 static object SceneCacheCases(){
  var getter=main.GetMethod("get_GameUpdateCount",F);var bytes=getter.GetMethodBody().GetILAsByteArray();
  if(bytes.Length!=6||bytes[0]!=0x7e||bytes[5]!=0x2a)throw new Exception("unexpected GameUpdateCount getter");
  var counter=main.Module.ResolveField(BitConverter.ToInt32(bytes,1));
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),903));S(main,"tile",Array.CreateInstance(T("Terraria.Tile"),512,512));
  var metric=N(T("Terraria.SceneMetrics"));player=N(T("Terraria.Player"));var item=((Array)G(player,"inventory")).GetValue(0);
  var vector=Assembly.Load("FNA").GetType("Microsoft.Xna.Framework.Vector2",true);var result=new List<object>();
  var schedule=new[]{(100,0,true),(100,148,true),(101,148,true),(101,3117,true),(102,3117,true),(102,5322,false),(103,5322,false),(104,5322,true),(105,0,true)};
  foreach(var row in schedule){
   counter.SetValue(null,Convert.ChangeType(row.Item1,counter.FieldType));Invoke(item,"SetDefaults",row.Item2);
   var settings=N(T("Terraria.SceneMetricsScanSettings"));S(settings,"BiomeScanCenterPositionInWorld",N(vector,4096f,4096f));S(settings,"ScanNPCPositions",false);if(row.Item3)S(settings,"PerspectivePlayer",player);
   Invoke(metric,"Scan",settings);
   result.Add(JsonSerializer.SerializeToElement(new{counter=row.Item1,held=row.Item2,perspective=row.Item3,lastScan=Invoke(metric,"get_LastScanTime"),zones=new{water=(bool)G(metric,"ZoneWaterCandle"),peace=(bool)G(metric,"ZonePeaceCandle"),shadow=(bool)G(metric,"ZoneShadowCandle")},random=Snapshot()}));
  }
  return result;
 }
 static object SpawnCases(){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),902));
  var spawner=RuntimeHelpers.GetUninitializedObject(T("Terraria.NPC+Spawner"));var rows=new List<object>();var vector=Assembly.Load("FNA").GetType("Microsoft.Xna.Framework.Vector2",true);
  player=N(T("Terraria.Player"));S(main,"worldSurface",200d);
  object Zones()=>new{water=(bool)G(spawner,"ZoneWaterCandle"),peace=(bool)G(spawner,"ZonePeaceCandle"),shadow=(bool)G(spawner,"ZoneShadowCandle")};
  foreach(bool water in new[]{false,true})foreach(bool peace in new[]{false,true}){
   S(spawner,"ZoneWaterCandle",water);S(spawner,"ZonePeaceCandle",peace);
   foreach(int rate in new[]{0,1,2,3,59,60,599,600,601,5000,16777217})foreach(int maximum in new[]{0,1,2,3,7,17,100,8388609}){
    object[] args={player,rate,maximum};spawner.GetType().GetMethod("ProbeCandleRateFactors",F).Invoke(spawner,args);
    rows.Add(JsonSerializer.SerializeToElement(new{kind="rates",zones=Zones(),rate,maximum,afterRate=(int)args[1],afterMaximum=(int)args[2],random=Snapshot()}));
   }
   foreach(int rate in new[]{0,1,3,59,60,599,600})foreach(float y in new[]{0f,1119.9999f,1120f,1120.0001f,4096f})foreach(double surface in new[]{200d,200.000001d}){
    S(main,"worldSurface",surface);S(player,"position",N(vector,0f,y));object[] args={player,rate,7};spawner.GetType().GetMethod("ProbeCandleSkyFactor",F).Invoke(spawner,args);
    rows.Add(JsonSerializer.SerializeToElement(new{kind="sky",zones=Zones(),rate,maximum=7,y=BitConverter.SingleToUInt32Bits(y),worldSurface=surface,afterRate=(int)args[1],afterMaximum=(int)args[2],random=Snapshot()}));
   }
  }
  foreach(bool shadow in new[]{false,true})foreach(int town in new[]{0,1,2,3,12})foreach(bool worms in new[]{false,true})foreach(bool ground in new[]{false,true}){
   S(spawner,"ZoneShadowCandle",shadow);S(spawner,"townNPCs",town);S(spawner,"noWorms",worms);S(spawner,"noGroundWorms",ground);Invoke(spawner,"ProbeShadowFlags");
   rows.Add(JsonSerializer.SerializeToElement(new{kind="shadow",zones=Zones(),town,worms,ground,afterTown=(int)G(spawner,"townNPCs"),afterWorms=(bool)G(spawner,"noWorms"),afterGround=(bool)G(spawner,"noGroundWorms"),random=Snapshot()}));
  }
  foreach(bool shadow in new[]{false,true})foreach(bool sky in new[]{false,true})foreach(bool worms in new[]{false,true})foreach(bool ground in new[]{false,true}){
   S(spawner,"ZoneShadowCandle",shadow);S(spawner,"townNPCs",3);S(spawner,"noWorms",worms);S(spawner,"noGroundWorms",ground);Invoke(spawner,"ProbeShadowFlags");S(spawner,"skyMob",sky);Invoke(spawner,"ProbeGroundFlags");
   rows.Add(JsonSerializer.SerializeToElement(new{kind="chosen",zones=Zones(),town=3,worms,ground,sky,afterTown=(int)G(spawner,"townNPCs"),afterWorms=(bool)G(spawner,"noWorms"),afterGround=(bool)G(spawner,"noGroundWorms"),random=Snapshot()}));
  }
  return rows;
 }
 static object SceneCases(){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),901));
  S(main,"maxTilesX",512);S(main,"maxTilesY",512);S(main,"worldSurface",200d);S(main,"rockLayer",300d);
  var size=G(T("Terraria.SceneMetrics"),"ZoneScanSize");int w=(int)G(size,"X"),h=(int)G(size,"Y");
  var result=new List<object>();var vector=Assembly.Load("FNA").GetType("Microsoft.Xna.Framework.Vector2",true);
  void Case(string name,int id,int fx,bool active,bool inactive,int dx=0,int dy=0,int held=0,bool half=false,int slope=0,int liquid=0,int liquidType=0,int wall=0,int fy=0,bool allThree=false){
   var metric=N(T("Terraria.SceneMetrics"));var tiles=Array.CreateInstance(T("Terraria.Tile"),512,512);S(main,"tile",tiles);
   var tile=N(T("Terraria.Tile"));S(tile,"type",(ushort)id);S(tile,"frameX",(short)fx);Invoke(tile,"active",active);Invoke(tile,"inActive",inactive);Invoke(tile,"halfBrick",half);Invoke(tile,"slope",(byte)slope);S(tile,"liquid",(byte)liquid);Invoke(tile,"liquidType",liquidType);S(tile,"wall",(ushort)wall);S(tile,"frameY",(short)fy);tiles.SetValue(tile,256+dx,256+dy);
   if(allThree)foreach(var extra in new[]{372,646}){var other=N(T("Terraria.Tile"));S(other,"type",(ushort)extra);Invoke(other,"active",true);tiles.SetValue(other,257+(extra==372?0:1),256);}
   var settings=N(T("Terraria.SceneMetricsScanSettings"));S(settings,"BiomeScanCenterPositionInWorld",N(vector,4096f,4096f));S(settings,"ScanNPCPositions",false);
   var p=N(T("Terraria.Player"));if(held!=0)Invoke(((Array)G(p,"inventory")).GetValue(0),"SetDefaults",held);S(settings,"PerspectivePlayer",p);
   var randomBefore=Snapshot();Invoke(metric,"Scan",settings);
   result.Add(JsonSerializer.SerializeToElement(new{name,id,fx,active,inactive,dx,dy,held,half,slope,liquid,liquidType,wall,fy,allThree,width=w,height=h,
    counts=new[]{(int)Invoke(metric,"get_WaterCandleCount"),(int)Invoke(metric,"get_PeaceCandleCount"),(int)Invoke(metric,"get_ShadowCandleCount")},
    zones=new{water=(bool)G(metric,"ZoneWaterCandle"),peace=(bool)G(metric,"ZonePeaceCandle"),shadow=(bool)G(metric,"ZoneShadowCandle")},randomBefore,randomAfter=Snapshot()}));
  }
  foreach(var id in new[]{49,372,646}){
   foreach(int fx in new[]{-18,0,17,18,36})Case("frame-"+id+"-"+fx,id,fx,true,false);
   Case("inactive-tile-"+id,id,0,false,false);Case("actuated-tile-"+id,id,0,true,true);
   Case("half-brick-"+id,id,0,true,false,half:true);foreach(int sl in new[]{1,2,3,4})Case("slope-"+id+"-"+sl,id,0,true,false,slope:sl);
   foreach(int lk in new[]{0,1,2,3})Case("liquid-"+id+"-"+lk,id,0,true,false,liquid:255,liquidType:lk);
   Case("wall-and-frameY-"+id,id,0,true,false,wall:230,fy:999);
   foreach(int dx in new[]{-w/2-1,-w/2,w-w/2-1,w-w/2})Case("edge-x-"+id+"-"+dx,id,0,true,false,dx:dx);
   foreach(int dy in new[]{-h/2-1,-h/2,h-h/2-1,h-h/2})Case("edge-y-"+id+"-"+dy,id,0,true,false,dy:dy);
  }
  Case("held-water-only",0,0,false,false,held:148);Case("held-peace-only",0,0,false,false,held:3117);Case("held-shadow-only",0,0,false,false,held:5322);
  Case("placed-water-held-peace",49,0,true,false,held:3117);Case("three-placed-candles",49,0,true,false,allThree:true);
  return result;
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  scene=N(T("Terraria.SceneMetrics"));S(main,"_playerSceneMetrics",scene);
  if(!ReferenceEquals(scene,C(T("Terraria.Player"),null,"get_SceneMetrics")))throw new Exception("wrong player scene singleton");
  Invoke(G(T("Terraria.Localization.LanguageManager"),"Instance"),"SetLanguage",1);C(T("Terraria.Lang"),null,"InitializeLegacyLocalization");
  var ids=new[]{86,157,350};
  var metadata=ids.Select(id=>new{id,key=T("Terraria.ID.BuffID").GetFields(F).Single(f=>f.IsLiteral&&f.FieldType==typeof(int)&&Convert.ToInt32(f.GetRawConstantValue())==id).Name,
   name=(string)C(T("Terraria.Lang"),null,"GetBuffName",id),description=(string)C(T("Terraria.Lang"),null,"GetBuffDescription",id),
   debuff=((bool[])G(main,"debuff"))[id],noTime=((bool[])G(main,"buffNoTimeDisplay"))[id],
   noSave=((bool[])G(main,"buffNoSave"))[id],persistent=((bool[])G(main,"persistentBuff"))[id],
   timeDoesNotDecrease=((bool[])G(T("Terraria.ID.BuffID+Sets"),"TimeLeftDoesNotDecrease"))[id],additiveCap=((int[])G(T("Terraria.ID.BuffID+Sets"),"AddBuffTimeAdditivelyToCap"))[id],potionExtended=((bool[])G(T("Terraria.ID.BuffID+Sets"),"BuffTimeIsExtendedByDeadCellsPotionStationBuff"))[id],difficultyExtended=((bool[])G(T("Terraria.ID.BuffID+Sets"),"BuffTimeIsExtendedWithGameDifficulty"))[id]}).ToArray();
  var heldMetadata=new[]{148,3117,5322}.Select(id=>{var item=N(T("Terraria.Item"));Invoke(item,"SetDefaults",id);return new{id,buffType=(int)G(item,"buffType"),buffTime=(int)G(item,"buffTime"),holdStyle=(int)G(item,"holdStyle"),createTile=(int)G(item,"createTile")};}).ToArray();
  var debuffIds=((bool[])G(main,"debuff")).Select((v,id)=>(v,id)).Where(x=>x.v).Select(x=>x.id).ToArray();
  var traces=new[]{Trace("water-enter-leave",42,40,"water"),Trace("peace-enter-leave",43,40,"peace"),Trace("shadow-enter-leave",44,40,"shadow"),
   Trace("all-three",45,40,"all"),Trace("overlap-switch",46,30,"switch"),Trace("water-pulse",47,30,"pulse"),
   Trace("remote",48,16,"all",local:false),Trace("held-water-only",49,8,"none",held:148),
   Trace("held-peace-only",50,8,"none",held:3117),Trace("held-shadow-only",51,8,"none",held:5322),
   Trace("water-immune",52,12,"water",immune:new[]{86}),Trace("peace-immune-mixed",53,12,"all",immune:new[]{157}),
   Trace("full-all-debuff",54,8,"water",Enumerable.Repeat(23,44).ToArray(),Enumerable.Repeat(300,44).ToArray()),
   Trace("full-all-buff",55,8,"all",Enumerable.Repeat(2,44).ToArray(),Enumerable.Repeat(300,44).ToArray()),
   Trace("full-last-removable",56,8,"all",Enumerable.Repeat(23,43).Concat(new[]{2}).ToArray(),Enumerable.Repeat(300,44).ToArray()),
   Trace("stale-zero-and-hole",57,8,"all",new[]{23,2,0,48},new[]{0,300,0,300}),
   Trace("existing-longer",58,12,"water",new[]{86},new[]{360}),
   Trace("held-peace-and-placed-water",59,20,"water",held:3117),Trace("remote-existing",60,12,"all",new[]{86,157,350},new[]{2,2,2},local:false),
   Trace("expired-last-slot",61,8,"none",Enumerable.Repeat(0,43).Concat(new[]{86}).ToArray(),Enumerable.Repeat(0,43).Concat(new[]{1}).ToArray()),
   Trace("negative-time-and-empty-timer",62,8,"all",new[]{86,0,23,157,350},new[]{-5,100,300,0,-1})};
  var sceneCases=SceneCases();var spawnCases=SpawnCases();var sceneCacheCases=SceneCacheCases();using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],metadata,heldMetadata,debuffIds,traces,sceneCases,spawnCases,sceneCacheCases});
 }
}
