using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
public static class SelectProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Invoke(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static System.Collections.Generic.List<object> sounds=new();
 public static Microsoft.Xna.Framework.Audio.SoundEffectInstance CaptureSound(int type,int x,int y,int style,float volume,float pitch){sounds.Add(new{type,x,y,style,volume=BitConverter.SingleToUInt32Bits(volume),pitch=BitConverter.SingleToUInt32Bits(pitch)});return (Microsoft.Xna.Framework.Audio.SoundEffectInstance)C(T("Terraria.Audio.SoundEngine"),null,"PlaySound",type,x,y,style,volume,pitch);}
 static object Snapshot(){var v=G(player,"selectedItemState");var r=G(main,"rand");return new{selection=v.GetType().GetFields(F).Where(f=>f.FieldType==typeof(int)).ToDictionary(f=>f.Name,f=>f.GetValue(v)),
  context=new{itemAnimation=(int)G(player,"itemAnimation"),itemTime=(int)G(player,"itemTime"),itemTimeMax=(int)G(player,"itemTimeMax"),reuseDelay=(int)G(player,"reuseDelay"),channel=(bool)G(player,"channel"),pendingItemReuse=(bool)G(player,"pendingItemReuse"),controlUseItem=(bool)G(player,"controlUseItem"),releaseUseItem=(bool)G(player,"releaseUseItem"),blockMouse=(bool)G(main,"blockMouse"),lastItemUseAttemptSuccess=(bool)G(player,"lastItemUseAttemptSuccess"),afkCounter=(int)G(player,"afkCounter"),afkCounterForKiting=(int)G(player,"afkCounterForKiting")},
  selected=(int)Invoke(player,"get_selectedItem"),lastNonOverridden=(int)Invoke(v,"get_LastNonOverridenSelection"),hotbar=(int)Invoke(v,"get_Hotbar"),hasOverride=(bool)Invoke(v,"get_HasActiveOverride"),hasBuffered=(bool)Invoke(v,"get_HasBufferedChange"),
  usingOrReusing=(bool)Invoke(player,"get_UsingOrReusingItem"),itemTimeZero=(bool)Invoke(player,"get_ItemTimeIsZero"),random=new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))}};}
 record Cmd(int Request=-1,int Cursor=0,int Animation=0,int Time=0,int Reuse=0,bool Channel=false,bool Pending=false,bool Use=false,bool Release=true,bool Block=false,bool Inventory=false,bool Local=true,int DeleteSlot=-1,int CursorStack=1);
 static object Trace(string name,int seed,Cmd[] commands){
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);((Array)G(main,"player")).SetValue(player,0);var remote=N(T("Terraria.Player"));S(remote,"whoAmI",1);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));
  var ids=new[]{1,148,3117,5322,9,148,0,3117,5322,1,148,1,3117,5322};var inventory=(Array)G(player,"inventory");for(int i=0;i<ids.Length;i++)Invoke(inventory.GetValue(i),"SetDefaults",ids[i]);
  var initial=Snapshot();var rows=new System.Collections.Generic.List<object>();
  for(int tick=0;tick<commands.Length;tick++){
   var cmd=commands[tick];((Array)G(main,"player")).SetValue(cmd.Local?player:remote,0);S(main,"playerInventory",cmd.Inventory);
   var mouse=N(T("Terraria.Item"));Invoke(mouse,"SetDefaults",cmd.Cursor);if(cmd.Cursor!=0)S(mouse,"stack",cmd.CursorStack);S(main,"mouseItem",mouse);inventory.SetValue(mouse,58);if(cmd.DeleteSlot>=0)Invoke(inventory.GetValue(cmd.DeleteSlot),"SetDefaults",0);
   S(player,"itemAnimation",cmd.Animation);S(player,"itemTime",cmd.Time);S(player,"itemTimeMax",19);S(player,"reuseDelay",cmd.Reuse);S(player,"channel",cmd.Channel);S(player,"pendingItemReuse",cmd.Pending);S(player,"controlUseItem",cmd.Use);S(player,"releaseUseItem",cmd.Release);S(main,"blockMouse",cmd.Block);S(player,"lastItemUseAttemptSuccess",false);S(player,"afkCounter",137);S(player,"afkCounterForKiting",251);S(player,"selectedKite",-1);
   var before=Snapshot();sounds=new();if(cmd.Request>=0)Invoke(player,"ProbeSelectedSelect",cmd.Request);var afterSelect=Snapshot();
   Invoke(player,"ProbeSelectedUpdate");var after=Snapshot();
   var scene=N(T("Terraria.SceneMetrics"));Invoke(scene,"AddPlayerEffects",player);
   rows.Add(JsonSerializer.SerializeToElement(new{tick,command=cmd,before,afterSelect,after,sounds,heldType=(int)G(Invoke(player,"get_HeldItem"),"type"),heldAir=(bool)Invoke(Invoke(player,"get_HeldItem"),"get_IsAir"),zones=new{water=(bool)G(scene,"ZoneWaterCandle"),peace=(bool)G(scene,"ZonePeaceCandle"),shadow=(bool)G(scene,"ZoneShadowCandle")}}));
  }
  return new{name,seed,inventoryIds=ids,initial,rows};
 }
 static object Traces(){
  var list=new System.Collections.Generic.List<object>();int seed=70;
  list.Add(Trace("mouse-candles-alternate",seed++,new[]{new Cmd(Cursor:148),new Cmd(Cursor:3117),new Cmd(Cursor:5322),new Cmd(Cursor:1),new Cmd(),new Cmd(Request:1),new Cmd(Cursor:9),new Cmd(),new Cmd(Cursor:148),new Cmd()}));
  foreach(int cursor in new[]{148,3117,5322,1})foreach(int kind in new[]{0,1,2,3,4,5}){
   Cmd Busy(int request=-1,int item=0)=>new Cmd(Request:request,Cursor:item,Animation:kind==0?12:0,Time:kind==1?12:kind==5?-1:0,Reuse:kind==2?3:0,Channel:kind==3,Pending:kind==4);
   list.Add(Trace("busy-"+kind+"-cursor-"+cursor,seed++,new[]{Busy(item:cursor),Busy(request:1,item:cursor),new Cmd(Cursor:cursor),Busy(item:0),new Cmd(),new Cmd(Request:0),new Cmd(Cursor:cursor),new Cmd()}));
  }
  foreach(bool use in new[]{false,true})foreach(bool release in new[]{false,true})foreach(bool blocked in new[]{false,true})foreach(bool inv in new[]{false,true}){
   list.Add(Trace("controls-"+use+"-"+release+"-"+blocked+"-"+inv,seed++,new[]{new Cmd(Request:1,Use:use,Release:release,Block:blocked,Inventory:inv),new Cmd(Cursor:148,Use:use,Release:release,Block:blocked,Inventory:inv),new Cmd(Request:2,Cursor:148,Use:use,Release:release,Block:blocked,Inventory:inv),new Cmd(Use:use,Release:release,Block:blocked,Inventory:inv),new Cmd(Request:0,Use:use,Release:release,Block:blocked,Inventory:inv)}));
  }
  list.Add(Trace("selected58-air-and-explicit",seed++,new[]{new Cmd(Request:58),new Cmd(Cursor:148),new Cmd(Cursor:3117,Request:58),new Cmd(Cursor:0,Animation:12),new Cmd(),new Cmd(Request:14),new Cmd(Request:9),new Cmd(Cursor:5322),new Cmd(Request:9,Cursor:5322),new Cmd()}));
  list.Add(Trace("delete-prior-and-empty-hotbar",seed++,new[]{new Cmd(Request:1),new Cmd(Cursor:1),new Cmd(DeleteSlot:1),new Cmd(Request:6),new Cmd(Cursor:148),new Cmd(),new Cmd(Request:7),new Cmd(Cursor:5322),new Cmd(DeleteSlot:7)}));
  list.Add(Trace("remote-local-boundary",seed++,new[]{new Cmd(Request:1,Local:false),new Cmd(Cursor:5322,Local:false),new Cmd(Request:58,Local:false),new Cmd(Local:false),new Cmd(),new Cmd(Cursor:148),new Cmd(Request:2,Local:false),new Cmd()}));
  list.Add(Trace("cursor-air-stack0",seed++,new[]{new Cmd(Cursor:148,CursorStack:0),new Cmd(Cursor:148),new Cmd(Cursor:148,CursorStack:0,Animation:12),new Cmd(Cursor:3117,CursorStack:0),new Cmd(Cursor:5322),new Cmd(Cursor:1,CursorStack:0),new Cmd()}));
  list.Add(Trace("non-hotbar-prior-restoration",seed++,new[]{new Cmd(Request:10),new Cmd(Cursor:148),new Cmd(),new Cmd(Request:13),new Cmd(Cursor:1),new Cmd(),new Cmd(Cursor:5322),new Cmd(DeleteSlot:13),new Cmd(Request:11),new Cmd(Cursor:3117),new Cmd()}));
  return list;
 }
 static object MouseCases(){
  var rows=new System.Collections.Generic.List<object>();var trigger=N(T("Terraria.GameInput.TriggersSet"));var keys=(System.Collections.IDictionary)G(trigger,"KeyStatus");
  foreach(bool blocked in new[]{false,true})foreach(bool left in new[]{false,true})foreach(bool ui in new[]{false,true}){
   keys["MouseLeft"]=left;S(main,"blockMouse",blocked);S(player,"controlUseItem",false);S(player,"mouseInterface",ui);Invoke(trigger,"ProbeMouseGate",player);
   rows.Add(new{blocked,left,ui,afterBlock=(bool)G(main,"blockMouse"),afterUse=(bool)G(player,"controlUseItem")});
  }
  return rows;
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);((Array)G(main,"player")).SetValue(player,0);
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],initial=Snapshot(),traces=Traces(),mouseCases=MouseCases()});
 }
}
