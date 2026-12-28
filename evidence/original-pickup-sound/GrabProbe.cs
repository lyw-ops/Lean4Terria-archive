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
using Microsoft.Xna.Framework.Audio;
public static class GrabProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object legacy;static int serial;static List<object> ops=new();
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float x)=>BitConverter.SingleToUInt32Bits(x);
 static int ID(object sound)=>sound==null?0:(int)G(sound,"probeID");
 public static SoundEffectInstance AudioCreate(){var sound=(SoundEffectInstance)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(sound);S(sound,"probeID",++serial);S(sound,"probeVolume",1f);VoiceOp("create",sound);return sound;}
 public static void VoiceOp(string kind,SoundEffectInstance sound){ops.Add(new{kind,id=ID(sound)});}
 static object Random(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static IList Tracked()=>(IList)G(T("Terraria.Audio.SoundInstanceGarbageCollector"),"_activeSounds");
 static object Snapshot()=>new{random=Random(),serial,grab=ID(G(legacy,"SoundInstanceGrab")),coins=((Array)G(legacy,"SoundInstanceCoin")).Cast<object>().Select(ID).ToArray(),tracked=Tracked().Count};
 static void Init(int seed){
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));legacy=RuntimeHelpers.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));serial=0;ops=new();Tracked().Clear();
  object Asset(Type t,string label){var a=N(t,label);var effect=(SoundEffect)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);a.GetType().GetProperty("Value",F).SetValue(a,effect);return a;}
  var grab=Field(legacy.GetType(),"SoundGrab");grab.SetValue(legacy,Asset(grab.FieldType,"fixture-Grab"));
  var coin=Field(legacy.GetType(),"SoundCoin");var coins=Array.CreateInstance(coin.FieldType.GetElementType(),5);for(int k=0;k<5;k++)coins.SetValue(Asset(coin.FieldType.GetElementType(),"fixture-Coin_"+k),k);coin.SetValue(legacy,coins);S(legacy,"SoundInstanceCoin",new SoundEffectInstance[5]);S(T("Terraria.Audio.SoundEngine"),"LegacySoundPlayer",legacy);
 }
 record Input(int typeId=7,bool dedicated=false,bool audio=true,uint volume=1065353216,int net=0,bool menu=false,bool generating=false,bool paused=false,bool focus=true,uint ambient=1065353216,bool star=false,bool stopDrops=false,bool effectOnly=false,int phase=0);
 static object Run(Input input){
  S(main,"dedServ",input.dedicated);S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",input.audio);S(main,"soundVolume",BitConverter.UInt32BitsToSingle(input.volume));S(main,"netMode",input.net);S(main,"gameMenu",input.menu);S(main,"gamePaused",input.paused);S(T("Terraria.FocusHelper"),"IsSelectedApplication",input.focus);S(main,"ambientVolume",BitConverter.UInt32BitsToSingle(input.ambient));S(main,"starGame",input.star);S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",input.generating);S(T("Terraria.WorldGen"),"stopDrops",input.stopDrops);
  S(main,"screenPosition",new Vector2(1000000,-1000000));S(main,"screenWidth",640);S(main,"screenHeight",480);
  var before=Snapshot();ops=new();SoundEffectInstance sound=null;string failure=null;try{sound=(SoundEffectInstance)C(T("Terraria.Audio.SoundEngine"),null,"PlaySound",input.typeId,-1,-1,1,1f,0f);}catch(Exception e){failure=e.ToString();}
  int variant=0;if(sound!=null&&input.typeId==38)variant=Enumerable.Range(0,5).Single(k=>ReferenceEquals(((Array)G(legacy,"SoundInstanceCoin")).GetValue(k),sound));
  object result=sound==null?null:new{id=ID(sound),typeId=input.typeId,variation=variant,volume=U((float)G(sound,"probeVolume")),pan=U((float)G(sound,"probePan")),pitch=U((float)G(sound,"probePitch"))};
  return new{input,before,result,ops=ops.ToArray(),after=Snapshot(),failure};
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  Init(42);var meta=new{ambientGrab=(bool)C(legacy.GetType(),legacy,"DoesSoundScaleWithAmbientVolume",7),ambientCoin=(bool)C(legacy.GetType(),legacy,"DoesSoundScaleWithAmbientVolume",38),isFna=(bool)G(T("Terraria.Program"),"IsFna"),requests=new[]{new{typeId=7,x=-1,y=-1,style=1,volumeScale=U(1),pitchOffset=U(0)},new{typeId=38,x=-1,y=-1,style=1,volumeScale=U(1),pitchOffset=U(0)}}};
  var matrix=new List<object>();int seed=5000;
  foreach(int kind in new[]{7,38})foreach(bool dedicated in new[]{false,true})foreach(bool audio in new[]{false,true})foreach(float volume in new[]{-.125f,BitConverter.UInt32BitsToSingle(0x80000000),0f,BitConverter.UInt32BitsToSingle(1),.0001f,.5f,1f,1.5f})foreach(int net in new[]{0,1,2})foreach(bool star in kind==38?new[]{false,true}:new[]{false}){
   Init(seed);var input=new Input(kind,dedicated,audio,U(volume),net,star:star);matrix.Add(new{seed,row=Run(input)});seed++;
  }
  foreach(int kind in new[]{7,38})foreach(bool menu in new[]{false,true})foreach(bool gen in new[]{false,true})foreach(bool pause in new[]{false,true})foreach(bool focus in new[]{false,true})foreach(float ambient in new[]{0f,1f})foreach(bool stopDrops in new[]{false,true})foreach(bool star in kind==38?new[]{false,true}:new[]{false}){
   Init(seed);var input=new Input(kind,volume:U(.7f),net:2,menu:menu,generating:gen,paused:pause,focus:focus,ambient:U(ambient),star:star,stopDrops:stopDrops,effectOnly:gen!=pause);matrix.Add(new{seed,row=Run(input)});seed++;
  }
  var traces=new List<object>();foreach(string name in new[]{"grab-repeat","coin-repeat","mixed-gates","same-phase-bursts"}){
   int traceSeed=name=="grab-repeat"?42:name=="coin-repeat"?1147:name=="mixed-gates"?-17:271828;Init(traceSeed);var initial=Snapshot();var rows=new List<object>();int count=name=="same-phase-bursts"?512:name=="mixed-gates"?360:300;
   for(int k=0;k<count;k++){
    int kind=name=="grab-repeat"?7:name=="coin-repeat"?38:k%4<2?7:38;bool gates=name=="mixed-gates";
    var input=new Input(kind,dedicated:gates&&k%9==0,audio:!gates||k%11!=0,volume:U(gates&&k%13==0?0f:k%19==0?BitConverter.UInt32BitsToSingle(1):.75f),net:k%3,menu:k%5==0,generating:k%7==0,paused:k%2==0,focus:k%3==0,ambient:U(k%2),star:kind==38&&k%17==0,stopDrops:k%4==0,effectOnly:k%6==0,phase:name=="same-phase-bursts"?k/8:k);rows.Add(Run(input));
   }
   traces.Add(new{name,seed=traceSeed,initial,rows});
  }
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],meta,matrix,traces});Console.WriteLine("captured "+matrix.Count+" full matrix calls and "+traces.Sum(t=>((JsonElement)JsonSerializer.SerializeToElement(t)).GetProperty("rows").GetArrayLength())+" continuous calls");
 }
}
