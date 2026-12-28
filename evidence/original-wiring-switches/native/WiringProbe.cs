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
// Native wiring capture for desktop Terraria 1.4.5.8: Wiring.HitSwitch on an in-memory world, two presses per switch.
// Recording hooks (WiringPatch) only append events. args: out.json desktop-sha256 scenarios.json
public static class WiringProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static List<object> events=new();static bool recording;static object tileArray;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n){var t=o.GetType();for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(o);}return t.GetProperty(n,F)?.GetValue(o)??throw new MissingMemberException(t.FullName,n);}
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static int I(object x)=>Convert.ToInt32(x);static uint U(float x)=>BitConverter.SingleToUInt32Bits(x);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),inext=I(G(r,"inext"))};}
 static void Add(string kind,object data){if(recording)events.Add(new Dictionary<string,object>{{"kind",kind},{"data",data},{"inext",I(G(G(main,"rand"),"inext"))}});}
 public static SoundEffectInstance AudioCreate(){var s=(SoundEffectInstance)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(s);return s;}
 static void InitAudio(){var se=T("Terraria.Audio.SoundEngine");S(se,"<IsAudioSupported>k__BackingField",true);var legacy=RuntimeHelpers.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));
  var sizes=new Dictionary<string,int>{{"Drip",3},{"Liquid",2},{"Mech",1},{"Dig",3},{"Thunder",6},{"Research",4},{"Tink",3},{"Coin",5},{"PlayerHit",3},{"FemaleHit",3},{"NpcHit",59},{"Zombie",131},
   {"Item",I(G(T("Terraria.ID.SoundID"),"ItemSoundCount"))},{"NpcKilled",I(G(T("Terraria.ID.SoundID"),"NPCDeathCount"))}};
  foreach(var f in legacy.GetType().GetFields(F).Where(f=>!f.IsStatic)){
   if(f.FieldType.IsArray&&f.FieldType.GetElementType().Name.StartsWith("Asset")){var key=f.Name.Substring(5);int n=sizes.TryGetValue(key,out var k)?k:200;var arr=Array.CreateInstance(f.FieldType.GetElementType(),n);
    for(int i=0;i<n;i++)arr.SetValue(FakeAsset(f.FieldType.GetElementType(),f.Name+i),i);f.SetValue(legacy,arr);
    var inst=legacy.GetType().GetField("SoundInstance"+key,F);if(inst!=null)inst.SetValue(legacy,new SoundEffectInstance[n]);}
   else if(f.FieldType.Name.StartsWith("Asset"))f.SetValue(legacy,FakeAsset(f.FieldType,f.Name));}
  S(se,"LegacySoundPlayer",legacy);}
 static object FakeAsset(Type assetType,string name){var a=N(assetType,name);var effect=(SoundEffect)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);assetType.GetProperty("Value",F).SetValue(a,effect);return a;}
 // ---- hooks ----
 public static void HitSwitchEntry(int x,int y){Add("hitSwitch",new{x,y});}
 public static void TripWireEntry(int x,int y,int w,int h){Add("tripWire",new{x,y,w,h});}
 public static void HitWireEntry(object list,int color){Add("hitWire",new{color,starts=I(list.GetType().GetProperty("Count",F).GetValue(list))});}
 public static void VisitEntry(int x,int y){Add("visit",new{x,y});}
 public static void ActuateForcedEntry(int x,int y){Add("actuateForced",new{x,y});}
 public static void ActuateEntry(int x,int y){Add("actuate",new{x,y});}
 public static void ReActiveEntry(int x,int y){Add("reActive",new{x,y});}
 public static void DeActiveEntry(int x,int y){Add("deActive",new{x,y});}
 public static void SkipEntry(int x,int y){Add("skip",new{x,y});}
 public static void SquareEntry(int x,int y,bool reset){Add("square",new{x,y,reset});}
 public static void TileFrameEntry(int x,int y,bool reset,bool noBreak){Add("tileFrame",new{x,y,reset,noBreak});}
 public static void KillEntry(int x,int y,bool fail,bool effectOnly,bool noItem){Add("kill",new{x,y,fail,effectOnly,noItem});}
 public static void AddWaterEntry(int x,int y){Add("addWater",new{x,y});}
 public static void SoundEntry(int type,int x,int y,int style,float volume,float pitch){Add("soundRequest",new{type,x,y,style,volume=U(volume),pitch=U(pitch)});}
 public static void SoundReturned(SoundEffectInstance s){if(s==null){Add("soundReturn",new{played=false});return;}Add("soundReturn",new{played=true,volume=U((float)G(s,"probeVolume")),pan=U((float)G(s,"probePan")),pitch=U((float)G(s,"probePitch"))});}
 // ---- snapshots ----
 static object Tile(int x,int y){var t=((Array)tileArray).GetValue(x,y);return new[]{x,y,(bool)Call(t,"active")?1:0,I(G(t,"type")),I(G(t,"frameX")),I(G(t,"frameY")),(bool)Call(t,"inActive")?1:0,(bool)Call(t,"actuator")?1:0,
  ((bool)Call(t,"wire")?1:0)|((bool)Call(t,"wire2")?2:0)|((bool)Call(t,"wire3")?4:0)|((bool)Call(t,"wire4")?8:0),I(G(t,"wall")),I(G(t,"liquid")),(bool)Call(t,"halfBrick")?1:0,I(Call(t,"slope"))};}
 static void Reset(JsonElement sc){
  int w=sc.GetProperty("maxTilesX").GetInt32(),h=sc.GetProperty("maxTilesY").GetInt32();S(main,"maxTilesX",w);S(main,"maxTilesY",h);S(main,"worldSurface",sc.GetProperty("worldSurface").GetDouble());S(main,"rockLayer",sc.GetProperty("worldSurface").GetDouble()+50);
  tileArray=Array.CreateInstance(T("Terraria.Tile"),w,h);for(int x=0;x<w;x++)for(int y=0;y<h;y++)((Array)tileArray).SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tileArray);
  // [x, y, type or -1, wires bitmask (red 1, blue 2, green 4, yellow 8), actuator, inActive, frameX, frameY, wall]
  foreach(var e in sc.GetProperty("tiles").EnumerateArray()){var a=e.EnumerateArray().Select(v=>v.GetInt32()).ToArray();var t=((Array)tileArray).GetValue(a[0],a[1]);
   if(a[2]>=0){Call(t,"active",true);S(t,"type",(ushort)a[2]);}
   Call(t,"wire",(a[3]&1)!=0);Call(t,"wire2",(a[3]&2)!=0);Call(t,"wire3",(a[3]&4)!=0);Call(t,"wire4",(a[3]&8)!=0);Call(t,"actuator",a[4]!=0);Call(t,"inActive",a[5]!=0);
   S(t,"frameX",(short)a[6]);S(t,"frameY",(short)a[7]);S(t,"wall",(ushort)a[8]);}
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),sc.GetProperty("seed").GetInt32()));
 }
 static object RunScenario(JsonElement sc){
  Reset(sc);var box=sc.GetProperty("box").EnumerateArray().Select(v=>v.GetInt32()).ToArray();
  object Box(){var o=new List<object>();for(int x=box[0];x<=box[2];x++)for(int y=box[1];y<=box[3];y++)o.Add(Tile(x,y));return o;}
  var start=new{rng=Rng(),box=Box()};var presses=new List<object>();
  foreach(var p in sc.GetProperty("presses").EnumerateArray()){var a=p.EnumerateArray().Select(v=>v.GetInt32()).ToArray();
   var before=Rng();events=new();recording=true;string failure=null;
   try{C(T("Terraria.Wiring"),null,"HitSwitch",a[0],a[1]);}catch(Exception e){failure=(e.InnerException??e).ToString();}
   recording=false;
   presses.Add(new{x=a[0],y=a[1],before,events=events.ToArray(),failure,after=new{rng=Rng(),box=Box(),running=(bool)G(T("Terraria.Wiring"),"running")}});
   if(failure!=null)break;}
  return new{name=sc.GetProperty("name").GetString(),scenario=sc,start,presses};
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));
  C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);S(main,"netMode",0);S(main,"gameMenu",false);S(main,"mapEnabled",false);
  var players=(Array)G(main,"player");for(int k=0;k<players.Length;k++){var v=N(T("Terraria.Player"));S(v,"whoAmI",k);players.SetValue(v,k);}S(players.GetValue(0),"active",true);
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var v=N(T("Terraria.NPC"));S(v,"whoAmI",i);npcs.SetValue(v,i);}
  var items=(Array)G(main,"item");for(int i=0;i<items.Length;i++)items.SetValue(N(items.GetType().GetElementType()),i);
  var dust=(Array)G(main,"dust");for(int i=0;i<dust.Length;i++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",i);dust.SetValue(d,i);}
  C(T("Terraria.Wiring"),null,"Initialize");
  InitAudio();S(main,"soundVolume",0.7f);S(main,"screenWidth",1920);S(main,"screenHeight",1080);
  var svm=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.SpriteViewMatrix"));S(svm,"_zoom",Vector2.One);S(svm,"_translation",Vector2.Zero);S(svm,"_needsRebuild",false);S(svm,"_overrideSystemViewport",true);S(main,"GameViewMatrix",svm);
  int[] TrueIds(Type t,string n){var a=(bool[])G(t,n);return Enumerable.Range(0,a.Length).Where(i=>a[i]).ToArray();}
  var sets=T("Terraria.ID.TileID+Sets");
  var tables=new{tileSolid=TrueIds(main,"tileSolid"),notReallySolid=TrueIds(sets,"NotReallySolid"),preventsActuationUnder=TrueIds(sets,"PreventsActuationUnder"),tileFrameImportant=TrueIds(main,"tileFrameImportant")};
  var scenarios=JsonDocument.Parse(File.ReadAllText(args[2])).RootElement;var results=new List<object>();
  foreach(var sc in scenarios.EnumerateArray()){
   var sp=sc.GetProperty("screenPosition").EnumerateArray().Select(v=>v.GetSingle()).ToArray();S(main,"screenPosition",new Vector2(sp[0],sp[1]));
   object r;try{r=RunScenario(sc);}catch(Exception e){r=new{name=sc.GetProperty("name").GetString(),setupFailure=(e.InnerException??e).ToString()};}
   results.Add(r);Console.WriteLine("scenario "+sc.GetProperty("name").GetString());}
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],soundVolume=U((float)G(main,"soundVolume")),tables,results});
 }
}
