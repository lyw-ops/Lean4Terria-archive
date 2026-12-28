using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
static class InteractionMetaProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game;static Type main;static object instance,player;static Array tiles;static Type vector;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v){
  var field=o.GetType().GetField(n,F);if(field!=null){field.SetValue(o,v);return;}
  var property=o.GetType().GetProperty(n,F);if(property.GetSetMethod(true)!=null){property.SetValue(o,v);return;}
  var getter=property.GetGetMethod(true);var bytes=getter.GetMethodBody().GetILAsByteArray();var at=Array.IndexOf(bytes,(byte)0x7b);if(at<0)throw new Exception("no backing field "+n);getter.Module.ResolveField(BitConverter.ToInt32(bytes,at+1)).SetValue(o,v);
 }
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Invoke(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 record Input(bool Press=false,int X=256,int Y=256,bool Smart=false,int SmartX=257,int SmartY=256,int SmartNPC=-1,int SmartProj=-1,bool Paused=false,bool UI=false,bool Map=false,bool Bestiary=false,bool Wires=false,int Owned=0,bool Gamepad=false,bool HoverNPC=false,bool Other=false,int Bubble=-1,int Talk=-1,bool ChatRelease=true,bool Local=true,int Net=0);
 static object Snapshot(int x,int y){var r=G(main,"rand");var tile=tiles.GetValue(x,y);return new{releaseUseTile=(bool)G(player,"releaseUseTile"),tileInteractAttempted=(bool)G(player,"tileInteractAttempted"),tileInteractionHappened=(bool)G(player,"tileInteractionHappened"),noThrow=(int)G(player,"noThrow"),cursorItemIconEnabled=(bool)G(player,"cursorItemIconEnabled"),cursorItemIconID=(int)G(player,"cursorItemIconID"),cursorItemIconText=(string)G(player,"cursorItemIconText"),cursorItemIconPush=(int)G(player,"cursorItemIconPush"),quickGrappleCooldown=(int)G(player,"_quickGrappleCooldown"),lockTileInteractionsTimer=(int)G(player,"_lockTileInteractionsTimer"),frameX=(short)G(tile,"frameX"),sound=(int)G(main,"ProbeCandleUseSoundCalls"),random=new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))}};}
 static object Tile(int id,int frame,bool active,bool actuated){var t=N(T("Terraria.Tile"));S(t,"type",(ushort)id);S(t,"frameX",(short)frame);Invoke(t,"active",active);Invoke(t,"inActive",actuated);return t;}
 static object Trace(string name,int id,int frame,Input[] schedule,bool active=true,bool actuated=false,bool release=false,int lockTimer=0,string iconText="",int iconPush=0){
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",0);S(player,"position",N(vector,4096f,4096f));S(player,"cursorItemIconText",iconText);S(player,"cursorItemIconPush",iconPush);S(player,"releaseUseTile",release);S(player,"_lockTileInteractionsTimer",lockTimer);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));S(main,"ProbeCandleUseSoundCalls",0);S(main,"BestiaryUI",RuntimeHelpers.GetUninitializedObject(Field(main,"BestiaryUI").FieldType));
  foreach(var p in new[]{(256,256),(257,256),(251,256),(250,256),(262,256),(263,256),(256,253),(256,252),(256,261),(256,262)})tiles.SetValue(Tile(id,frame,active,actuated),p.Item1,p.Item2);
  var initial=Snapshot(256,256);var rows=new List<object>();
  foreach(var a in schedule){
   S(player,"controlUseTile",a.Press);S(player,"mouseInterface",a.UI);S(player,"whoAmI",a.Local?0:1);S(main,"netMode",a.Net);S(main,"mapFullscreen",a.Map);S(main,"gamePaused",a.Paused);S(main,"HoveringOverAnNPC",a.HoverNPC);
   var ui=G(main,"InGameUI");S(ui,"CurrentState",a.Bestiary?G(main,"BestiaryUI"):null);
   S(T("Terraria.Player"),"tileTargetX",a.X);S(T("Terraria.Player"),"tileTargetY",a.Y);S(main,"SmartInteractShowingGenuine",a.Smart);S(main,"SmartInteractX",a.SmartX);S(main,"SmartInteractY",a.SmartY);S(main,"SmartInteractNPC",a.SmartNPC);S(main,"SmartInteractProj",a.SmartProj);S(main,"HasInteractableObjectThatIsNotATile",a.Other);S(instance,"currentNPCShowingChatBubble",a.Bubble);S(player,"talkNPC",a.Talk);S(main,"npcChatRelease",a.ChatRelease);
   ((int[])G(player,"ownedProjectileCounts"))[651]=a.Owned;S(G(T("Terraria.GameContent.UI.WiresUI"),"radial"),"active",a.Wires);
   var mode=T("Terraria.GameInput.PlayerInput").GetProperty("CurrentInputMode",F);mode.SetValue(null,Enum.ToObject(mode.PropertyType,a.Gamepad?3:0));
   var target=a.Smart&&a.SmartNPC==-1&&a.SmartProj==-1?(a.SmartX,a.SmartY):(a.X,a.Y);var before=Snapshot(target.Item1,target.Item2);
   Invoke(player,"LookForTileInteractions");var afterLook=Snapshot(target.Item1,target.Item2);Invoke(player,"UpdateReleaseUseTile");var after=Snapshot(target.Item1,target.Item2);
   rows.Add(JsonSerializer.SerializeToElement(new{input=a,before,afterLook,after}));
  }
  return new{name,id,frame,active,actuated,release,lockTimer,iconText,iconPush,initial,rows};
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(instance,"currentNPCShowingChatBubble",-1);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  vector=Assembly.Load("FNA").GetType("Microsoft.Xna.Framework.Vector2",true);S(main,"maxTilesX",512);S(main,"maxTilesY",512);S(main,"worldSurface",200d);S(main,"rockLayer",300d);
  tiles=Array.CreateInstance(T("Terraria.Tile"),512,512);for(int x=0;x<512;x++)for(int y=0;y<512;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  S(main,"InGameUI",N(Field(main,"InGameUI").FieldType));S(T("Terraria.Player"),"tileRangeX",5);S(T("Terraria.Player"),"tileRangeY",3);
  var traces=new List<object>();
  foreach(var id in new[]{49,372,646}){
   traces.Add(Trace("press-hold-release-"+id,id,0,new[]{new Input(),new Input(true),new Input(true),new Input(true),new Input(),new Input(true),new Input(),new Input(true),new Input()}));
   traces.Add(Trace("hover-only-"+id,id,18,Enumerable.Repeat(new Input(),5).ToArray()));
   foreach(var fx in new[]{-32768,-18,-1,0,1,17,18,19,36,32767})traces.Add(Trace("frames-"+id+"-"+fx,id,fx,new[]{new Input(true),new Input(),new Input(true),new Input()},release:true));
   traces.Add(Trace("inactive-"+id,id,0,new[]{new Input(),new Input(true)},active:false));
   traces.Add(Trace("actuated-"+id,id,0,new[]{new Input(),new Input(true),new Input(),new Input(true)},actuated:true));
  }
  traces.Add(Trace("ui-release-not-physical",49,0,new[]{new Input(),new Input(true,UI:true),new Input(UI:true),new Input(true),new Input(),new Input(true),new Input()}));
  traces.Add(Trace("wire-blocks-use-not-hover",49,0,new[]{new Input(),new Input(true,Wires:true),new Input(true),new Input(),new Input(true),new Input()}));
  traces.Add(Trace("projectile651-blocks-use-not-hover",49,0,new[]{new Input(),new Input(true,Owned:1),new Input(true,Owned:0),new Input(),new Input(true,Owned:-1),new Input()}));
  traces.Add(Trace("paused-hover",49,0,new[]{new Input(),new Input(true,Paused:true),new Input(true),new Input(),new Input(true)}));
  traces.Add(Trace("map-keeps-attempt",49,0,new[]{new Input(),new Input(true),new Input(Map:true),new Input(true,Map:true),new Input(),new Input(true)}));
  traces.Add(Trace("bestiary-keeps-attempt",49,0,new[]{new Input(),new Input(true),new Input(Bestiary:true),new Input(true,Bestiary:true),new Input(),new Input(true)}));
  traces.Add(Trace("non-tile-intercepts",49,0,new[]{new Input(),new Input(true,Other:true),new Input(),new Input(true,Bubble:2),new Input(),new Input(true,Bubble:2,Talk:1,ChatRelease:true),new Input(),new Input(true)}));
  traces.Add(Trace("smart-target-no-hover",49,0,new[]{new Input(),new Input(true,Smart:true),new Input(Smart:true),new Input(true,Smart:true),new Input(),new Input(true,Smart:true,SmartNPC:0),new Input()}));
  traces.Add(Trace("gamepad-npc",49,0,new[]{new Input(),new Input(true,Gamepad:true,HoverNPC:true),new Input(true,Gamepad:true,HoverNPC:false),new Input(Gamepad:true),new Input(true,Gamepad:true)}));
  traces.Add(Trace("gamepad-nonempty-text",49,0,new[]{new Input(),new Input(true,Gamepad:true),new Input(Gamepad:true),new Input(true,Gamepad:true)},iconText:"kept"));
  traces.Add(Trace("smart-empty-pointer",49,0,new[]{new Input(X:260,Y:260,Smart:true),new Input(true,260,260,Smart:true),new Input(X:260,Y:260,Smart:true),new Input(true,260,260,Smart:true)}));
  traces.Add(Trace("wire-first-hover",49,0,new[]{new Input(Wires:true),new Input(true,Wires:true),new Input(),new Input(true)}));
  traces.Add(Trace("nonlocal-early-return",49,0,new[]{new Input(Local:false),new Input(true,Local:false),new Input(),new Input(true)}));
  traces.Add(Trace("server-early-return",49,0,new[]{new Input(Net:2),new Input(true,Net:2),new Input(),new Input(true)}));
  traces.Add(Trace("lock-release",49,0,new[]{new Input(),new Input(),new Input(),new Input(),new Input(true),new Input()},lockTimer:3));
  foreach(var p in new[]{(251,256),(250,256),(262,256),(263,256),(256,253),(256,252),(256,261),(256,262)})traces.Add(Trace("range-"+p,49,0,new[]{new Input(X:p.Item1,Y:p.Item2),new Input(true,p.Item1,p.Item2),new Input(X:p.Item1,Y:p.Item2)}));
  foreach(int fx in new[]{0,18}){
   traces.Add(Trace("workbench-hover-"+fx,18,fx,Enumerable.Repeat(new Input(),8).ToArray()));
   traces.Add(Trace("workbench-click-hold-"+fx,18,fx,new[]{new Input(),new Input(true),new Input(true),new Input(),new Input(true),new Input(),new Input(true),new Input()},release:true));
   traces.Add(Trace("workbench-inactive-"+fx,18,fx,new[]{new Input(),new Input(true),new Input()},active:false,release:true));
   traces.Add(Trace("workbench-actuated-"+fx,18,fx,new[]{new Input(),new Input(true),new Input()},actuated:true,release:true));
   traces.Add(Trace("workbench-gates-"+fx,18,fx,new[]{new Input(Map:true),new Input(Bestiary:true),new Input(Local:false),new Input(Net:2),new Input(Paused:true),new Input(true,Paused:true),new Input(true,Wires:true),new Input(true,Owned:1),new Input(true,Smart:true),new Input(true,Smart:true,SmartX:256),new Input(Gamepad:true),new Input(true,Gamepad:true,HoverNPC:true),new Input(UI:true),new Input(true),new Input()},release:true));
   traces.Add(Trace("workbench-preserve-text-push-"+fx,18,fx,new[]{new Input(),new Input(true),new Input(Gamepad:true),new Input(),new Input(true)},release:true,iconText:"kept",iconPush:7));
   foreach(var p in new[]{(251,256),(250,256),(262,256),(263,256),(256,253),(256,252),(256,261),(256,262)})traces.Add(Trace("workbench-range-"+fx+"-"+p,18,fx,new[]{new Input(X:p.Item1,Y:p.Item2),new Input(true,p.Item1,p.Item2),new Input(X:p.Item1,Y:p.Item2)},release:true));
  }
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{sha256=args[1],traces});Console.WriteLine("captured "+traces.Count+" continuous full LookFor/UpdateRelease scenarios");
 }
}
