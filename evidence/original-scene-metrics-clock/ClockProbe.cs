using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
static class ClockProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,engineType;static object instance,player,scene,engine,area,vectorType,rectType,captureCamera;static FieldInfo counter;static uint ticks;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Invoke(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static object Snapshot(){var r=G(main,"rand");return new{phase=Convert.ToInt32(G(engine,"_state")),mapDelay=(int)G(main,"mapDelay"),renderCount=(int)G(main,"renderCount"),metrics=(int)G(main,"ProbeMetricsCalls"),scan=(int)G(T("Terraria.SceneMetrics"),"ProbeScanCalls"),scanPhase=(int)G(engineType,"ProbeProcessScanCalls"),blur=(int)G(engineType,"ProbeProcessBlurCalls"),present=(int)G(engineType,"ProbePresentCalls"),minimap=(int)G(engineType,"ProbeExportToMiniMapCalls"),scanTiles=(int)G(T("Terraria.SceneMetrics"),"ProbeScanTilesCalls"),playerEffects=(int)G(T("Terraria.SceneMetrics"),"ProbePlayerEffectsCalls"),lastScan=Invoke(scene,"get_LastScanTime"),water=(bool)G(scene,"ZoneWaterCandle"),peace=(bool)G(scene,"ZonePeaceCandle"),shadow=(bool)G(scene,"ZoneShadowCandle"),random=new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))}};}
 record Action(string Kind="area",int Updates=1,int Held=0,float X=4096,bool Capturing=false,bool Paused=false);
 static object Trace(string name,Action[] schedule,int delay=2){
  engine=N(engineType);S(T("Terraria.Lighting"),"_activeEngine",engine);scene=N(T("Terraria.SceneMetrics"));S(main,"_playerSceneMetrics",scene);S(main,"_cameraSceneMetrics",N(T("Terraria.SceneMetrics")));
  S(main,"gameMenu",false);C(T("Terraria.Lighting"),null,"set_Mode",Enum.ToObject(T("Terraria.Graphics.Light.LightMode"),3));S(T("Terraria.Lighting"),"_activeEngine",engine);S(main,"mapDelay",delay);S(main,"renderCount",99);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));ticks=100;counter.SetValue(null,ticks);
  foreach(var n in new[]{"ProcessArea","ProcessScan","ProcessBlur","Present","ExportToMiniMap","Clear","Rebuild"})S(engineType,"Probe"+n+"Calls",0);S(main,"ProbeMetricsCalls",0);S(T("Terraria.SceneMetrics"),"ProbeScanCalls",0);S(T("Terraria.SceneMetrics"),"ProbeScanTilesCalls",0);S(T("Terraria.SceneMetrics"),"ProbePlayerEffectsCalls",0);
  var initial=Snapshot();var rows=new List<object>();
  for(int i=0;i<schedule.Length;i++){
   var a=schedule[i];ticks+=(uint)a.Updates;counter.SetValue(null,ticks);Invoke(((Array)G(player,"inventory")).GetValue(0),"SetDefaults",a.Held);S(player,"position",N((Type)vectorType,a.X,4096f));S(main,"gamePaused",a.Paused);
   S(captureCamera,"_activeSettings",a.Capturing?N(T("Terraria.Graphics.Capture.CaptureSettings")):null);S(main,"dedServ",!a.Capturing);
   var before=Snapshot();int calls=0;
   switch(a.Kind){
    case "area":Invoke(engine,"ProcessArea",area);calls=1;break;
    case "idle":break;
    case "clear":Invoke(engine,"Clear");break;
    case "rebuild":Invoke(engine,"Rebuild");break;
    case "draw":S(main,"renderNow",false);Invoke(instance,"ProbeForcedLighting");Invoke(instance,"ProbeOrdinaryLighting");calls=1;break;
    case "forceDraw":S(main,"renderNow",true);Invoke(instance,"ProbeForcedLighting");Invoke(instance,"ProbeOrdinaryLighting");calls=3;break;
    case "rise":S(main,"lightning",.2f);S(main,"lightningSpeed",.2f);Invoke(instance,"ProbeRisingLightning");calls=2;break;
    case "fade":S(main,"lightning",.4f);S(main,"lightningDecay",.05f);Invoke(instance,"ProbeFadingLightning");calls=2;break;
    case "blackFade":C(main,null,"BlackFadeCameraTeleport");break;
    case "playerMetrics":Invoke(player,"UpdateSceneMetrics");break;
    default:throw new Exception(a.Kind);
   }
   rows.Add(JsonSerializer.SerializeToElement(new{index=i,kind=a.Kind,updates=a.Updates,held=a.Held,x=BitConverter.SingleToUInt32Bits(a.X),capturing=a.Capturing,paused=a.Paused,ticks,calls,before,after=Snapshot()}));
   S(main,"dedServ",true);
  }
  return new{name,delay,initial,rows};
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");engineType=T("Terraria.Graphics.Light.LightingEngine");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  var players=(Array)G(main,"player");for(int i=0;i<players.Length;i++)players.SetValue(N(T("Terraria.Player")),i);player=players.GetValue(0);S(player,"whoAmI",0);S(player,"active",true);
  var fna=Assembly.Load("FNA");vectorType=fna.GetType("Microsoft.Xna.Framework.Vector2",true);rectType=fna.GetType("Microsoft.Xna.Framework.Rectangle",true);
  var matrixField=Field(main,"GameViewMatrix");var matrix=N(matrixField.FieldType,new object[]{null});matrixField.SetValue(null,matrix);
  S(matrix,"_viewport",N(fna.GetType("Microsoft.Xna.Framework.Graphics.Viewport",true),0,0,320,240));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",N((Type)vectorType,1f,1f));S(matrix,"_translation",N((Type)vectorType,0f,0f));
  S(player,"position",N((Type)vectorType,4096f,4096f));S(main,"screenPosition",N((Type)vectorType,3960f,3960f));S(main,"screenWidth",320);S(main,"screenHeight",240);
  S(main,"maxTilesX",512);S(main,"maxTilesY",512);S(main,"worldSurface",200d);S(main,"rockLayer",300d);S(main,"mapEnabled",false);
  var tiles=Array.CreateInstance(T("Terraria.Tile"),512,512);for(int x=0;x<512;x++)for(int y=0;y<512;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++)npcs.SetValue(N(T("Terraria.NPC")),i);
  var manager=N(T("Terraria.Graphics.Capture.CaptureManager"));S(T("Terraria.Graphics.Capture.CaptureManager"),"Instance",manager);
  captureCamera=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.Capture.CaptureCamera"));GC.SuppressFinalize(captureCamera);S(captureCamera,"_captureLock",new object());S(manager,"_camera",captureCamera);
  var getter=main.GetMethod("get_GameUpdateCount",F);var bytes=getter.GetMethodBody().GetILAsByteArray();if(bytes.Length!=6||bytes[0]!=0x7e||bytes[5]!=0x2a)throw new Exception("unexpected counter getter");counter=main.Module.ResolveField(BitConverter.ToInt32(bytes,1));
  area=N((Type)rectType,240,240,16,16);var scenarios=new List<object>();
  scenarios.Add(Trace("ordinary-draw-48",Enumerable.Range(0,48).Select(i=>new Action("draw",1,i<13?148:i<27?3117:5322)).ToArray()));
  scenarios.Add(Trace("repeated-draws-one-update",Enumerable.Range(0,24).Select(i=>new Action("area",i==0?1:0,i<6?148:i<14?3117:5322)).ToArray()));
  scenarios.Add(Trace("moving-center-same-update",Enumerable.Range(0,24).Select(i=>new Action("area",i==0?1:0,i<6?148:i<14?3117:5322,X:4096f+i*.125f)).ToArray()));
  scenarios.Add(Trace("multiple-updates-without-draw",Enumerable.Range(0,30).Select(i=>new Action(i%4==0?"area":"idle",i%3+1,i%2==0?148:3117)).ToArray()));
  scenarios.Add(Trace("clear-preserves-phase",Enumerable.Range(0,24).Select(i=>new Action(i%2==1?"clear":"area",1,148)).ToArray(),-3));
  scenarios.Add(Trace("rebuild-resets-phase",Enumerable.Range(0,28).Select(i=>new Action(i%7==6?"rebuild":"area",1,3117)).ToArray()));
  scenarios.Add(Trace("forced-draw-and-lightning",new[]{new Action("forceDraw",1,148),new Action("draw",1,3117),new Action("rise",1,5322),new Action("fade",0,148),new Action("forceDraw",0,3117),new Action("draw",1,0),new Action("forceDraw",0,5322)}));
  scenarios.Add(Trace("captured-metrics-return",Enumerable.Range(0,20).Select(i=>new Action("area",1,148,Capturing:i<10)).ToArray()));
  scenarios.Add(Trace("paused-draws",Enumerable.Range(0,24).Select(i=>new Action("draw",i%6==0?1:0,i<12?148:3117,Paused:true)).ToArray()));
  scenarios.Add(Trace("black-fade-and-player-metrics",new[]{new Action("area",1,148),new Action("blackFade",0,148),new Action("area",0,3117),new Action("playerMetrics",1,5322),new Action("area",0,5322),new Action("blackFade",0,148),new Action("area",1,3117),new Action("blackFade",0,3117)}));
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],scenarios});Console.WriteLine("captured "+scenarios.Count+" continuous clock scenarios");
 }
}
