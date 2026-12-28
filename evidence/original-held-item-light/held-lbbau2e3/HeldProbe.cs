using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

// Runs ORIGINAL desktop 1.4.5.8 methods of a private patched copy (HeldPatch.cs: recording calls at the entry of
// Lighting.AddLight only) by reflection:
//   Item.SetDefaults, Player.AnimatePlayerAndGetItemFrame (Item.GetDrawHitbox + ItemCheck_ApplyHoldStyle /
//   ItemCheck_ApplyUseStyle), Player.ItemCheck_EmitHeldItemLight, Dust.NewDust (inside it), Dust.UpdateDust.
// Everything written to Player / Main statics before a call is a declared scenario input (scenario.json).
public static class HeldProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] args)=>args.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,args,null);
 static MethodInfo M(Type t,string n,int count=-1){var ms=t.GetMethods(F).Where(m=>m.Name==n&&(count<0||m.GetParameters().Length==count)).ToArray();if(ms.Length!=1)throw new Exception($"{t.Name}.{n}: {ms.Length} candidates");return ms[0];}
 static int I(object o)=>Convert.ToInt32(o);
 static uint Bits(float v)=>BitConverter.SingleToUInt32Bits(v);
 static float Flt(JsonElement e)=>BitConverter.UInt32BitsToSingle(e.GetUInt32());
 static Vector2 Vec(JsonElement e)=>new Vector2(Flt(e[0]),Flt(e[1]));
 static uint[] VB(Vector2 v)=>new[]{Bits(v.X),Bits(v.Y)};
 static object Random(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}

 // ---- recording calls inserted by HeldPatch at the entry of the five Lighting.AddLight overloads ----
 static List<object> lights=new();
 static MethodInfo torchColor;
 static float[] Torch(int id){var a=new object[]{id,0f,0f,0f};torchColor.Invoke(null,a);return new[]{(float)a[1],(float)a[2],(float)a[3]};}
 public static void LightV(Vector2 p,float r,float g,float b){lights.Add(new{kind="v",pos=VB(p),rgb=new[]{Bits(r),Bits(g),Bits(b)}});}
 public static void LightVV3(Vector2 p,Vector3 c){lights.Add(new{kind="v3",pos=VB(p),rgb=new[]{Bits(c.X),Bits(c.Y),Bits(c.Z)}});}
 public static void LightI(int x,int y,float r,float g,float b){lights.Add(new{kind="i",x,y,rgb=new[]{Bits(r),Bits(g),Bits(b)}});}
 public static void LightTorch(int x,int y,int torch,float amount){var c=Torch(torch);float r=c[0]*amount,g=c[1]*amount,b=c[2]*amount;
  lights.Add(new{kind="t",x,y,torch,amount=Bits(amount),rgb=new[]{Bits(r),Bits(g),Bits(b)}});}
 public static void LightVTorch(Vector2 p,int torch){lights.Add(new{kind="vt",pos=VB(p),torch});}

 static HashSet<int> filler=new();
 // Declared light colours handed to the original Dust.GetAlpha(Color) of every recorded particle.
 static Color[] probeColors={new Color(255,255,255,255),new Color(40,90,200,255),new Color(10,20,30,60)};
 static MethodInfo getAlpha;
 static object Dusts(){var dust=(Array)G(main,"dust");var result=new List<object>();
  for(int slot=0;slot<6000;slot++){var d=dust.GetValue(slot);if(!(bool)G(d,"active")||filler.Contains(slot))continue;
   var p=(Vector2)G(d,"position");var v=(Vector2)G(d,"velocity");var r=(Rectangle)G(d,"frame");var c=(Color)G(d,"color");var data=G(d,"customData");
   result.Add(new{slot,type=I(G(d,"type")),position=VB(p),velocity=VB(v),frame=new[]{r.X,r.Y,r.Width,r.Height},color=c.PackedValue,
    alpha=I(G(d,"alpha")),scale=Bits((float)G(d,"scale")),fadeIn=Bits((float)G(d,"fadeIn")),rotation=Bits((float)G(d,"rotation")),
    noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),noLightEmittance=(bool)G(d,"noLightEmittance"),
    firstFrame=(bool)G(d,"firstFrame"),fullBright=(bool)G(d,"fullBright"),
    customData=data==null?"null":ReferenceEquals(data,player)?"player":data.GetType().Name,shader=G(d,"shader")!=null,
    getAlpha=probeColors.Select(light=>((Color)getAlpha.Invoke(d,new object[]{light})).PackedValue).ToArray()});
  }return result;
 }
 static Dictionary<int,object> items=new();
 static object Item(int type){if(!items.TryGetValue(type,out var item)){item=N(T("Terraria.Item"));T("Terraria.Item").InvokeMember("SetDefaults",F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,item,new object[]{type});items[type]=item;}return item;}
 static object ItemInfo(int type){var i=Item(type);return new{type,readType=I(G(i,"type")),holdStyle=I(G(i,"holdStyle")),useStyle=I(G(i,"useStyle")),useAnimation=I(G(i,"useAnimation")),
  useTime=I(G(i,"useTime")),createTile=I(G(i,"createTile")),placeStyle=I(G(i,"placeStyle")),width=I(G(i,"width")),height=I(G(i,"height")),
  autoReuse=(bool)G(i,"autoReuse"),useTurn=(bool)G(i,"useTurn"),noWet=(bool)G(i,"noWet"),flame=(bool)G(i,"flame"),consumable=(bool)G(i,"consumable"),maxStack=I(G(i,"maxStack")),fishingPole=I(G(i,"fishingPole")),claw=((bool[])G(T("Terraria.Item"),"claw"))[type],betterMelee=((bool[])G(T("Terraria.ID.ItemID").GetNestedType("Sets",F),"UsesBetterMeleeItemLocation"))[type],isFood=((bool[])G(T("Terraria.ID.ItemID").GetNestedType("Sets",F),"IsFood"))[type],animated=((Array)G(main,"itemAnimations")).GetValue(type)!=null};}

 static void Texture(int type,int width,int height){
  var field=Field(T("Terraria.GameContent.TextureAssets"),"Item");var array=(Array)field.GetValue(null);var element=field.FieldType.GetElementType();
  var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);
  Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,width);Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,height);
  var asset=N(element,"Images/Item_"+type);element.GetProperty("Value",F).SetValue(asset,texture);var state=element.GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));
  array.SetValue(asset,type);
 }
 static void Zone(string name,bool value){var p=T("Terraria.Player").GetProperty(name,F);p.SetValue(player,value);}

 static object Scenario(JsonElement sc){
  string name=sc.GetProperty("name").GetString(),mode=sc.GetProperty("mode").GetString(),hold=sc.GetProperty("hold").GetString();
  bool updates=sc.GetProperty("updates").GetBoolean();
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",0);S(player,"active",true);
  S(player,"width",20);S(player,"height",42);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),sc.GetProperty("seed").GetInt32()));
  S(main,"gamePaused",false);S(main,"gameMenu",mode=="sentinel-gameMenu");S(main,"netMode",mode=="sentinel-netMode2"?2:0);
  S(main,"dedServ",sc.GetProperty("dedServ").GetBoolean());
  var screen=sc.GetProperty("screen");S(main,"screenPosition",new Vector2(Flt(screen[0]),Flt(screen[1])));S(main,"screenWidth",screen[2].GetInt32());S(main,"screenHeight",screen[3].GetInt32());
  S(T("Terraria.Dust"),"dCount",0f);S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  var st=sc.GetProperty("statics");S(main,"DiscoR",st.GetProperty("discoR").GetInt32());S(main,"DiscoG",st.GetProperty("discoG").GetInt32());S(main,"DiscoB",st.GetProperty("discoB").GetInt32());
  S(main,"demonTorch",Flt(st.GetProperty("demonTorch")));S(main,"mouseTextColor",(byte)st.GetProperty("mouseTextColor").GetInt32());
  S(main,"worldSurface",st.GetProperty("worldSurface").GetDouble());S(main,"maxTilesY",st.GetProperty("maxTilesY").GetInt32());S(main,"remixWorld",st.GetProperty("remixWorld").GetBoolean());
  var occupied=sc.GetProperty("occupied");filler=new HashSet<int>();
  var free=new HashSet<int>(occupied.GetProperty("free").EnumerateArray().Select(e=>e.GetInt32()));int prefix=occupied.GetProperty("prefix").GetInt32();
  var dust=(Array)G(main,"dust");
  for(int slot=0;slot<dust.Length;slot++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",slot);bool on=slot<6000&&slot<prefix&&!free.Contains(slot);S(d,"active",on);if(on)filler.Add(slot);dust.SetValue(d,slot);}
  var initial=Random();var rows=new List<object>();int index=0;
  foreach(var t in sc.GetProperty("ticks").EnumerateArray()){
   int type=t.GetProperty("item").GetInt32();var item=Item(type);
   var before=(Vector2)G(player,"position");
   S(player,"oldPosition",before);S(player,"position",Vec(t.GetProperty("position")));S(player,"velocity",Vec(t.GetProperty("velocity")));
   S(player,"direction",t.GetProperty("direction").GetInt32());S(player,"gravDir",Flt(t.GetProperty("gravDir")));
   S(player,"itemAnimation",t.GetProperty("itemAnimation").GetInt32());S(player,"itemAnimationMax",t.GetProperty("itemAnimationMax").GetInt32());
   S(player,"wet",t.GetProperty("wet").GetBoolean());S(player,"pulley",t.GetProperty("pulley").GetBoolean());S(player,"happyFunTorchTime",t.GetProperty("happyFunTorchTime").GetBoolean());
   S(player,"stealth",Flt(t.GetProperty("stealth")));S(player,"gfxOffY",Flt(t.GetProperty("gfxOffY")));S(player,"fullRotation",Flt(t.GetProperty("fullRotation")));
   S(player,"unlockedBiomeTorches",t.GetProperty("biomeTorches").GetBoolean());
   foreach(var z in t.GetProperty("zones").EnumerateObject())Zone(z.Name,z.Value.GetBoolean());
   S(player,"lastVisualizedSelectedItem",item);
   if(index==0)S(player,"oldPosition",(Vector2)G(player,"position"));
   int[] hitbox=null;
   if(hold=="real"){
    float offset=(float)T("Terraria.Player").GetProperty("HeightOffsetHitboxCenter",F).GetValue(player);
    var r=(Rectangle)M(T("Terraria.Player"),"AnimatePlayerAndGetItemFrame").Invoke(player,new object[]{offset,item});
    hitbox=new[]{r.X,r.Y,r.Width,r.Height};
   } else S(player,"itemLocation",Vec(t.GetProperty("itemLocation")));
   var located=VB((Vector2)G(player,"itemLocation"));
   lights=new();
   M(T("Terraria.Player"),"ItemCheck_EmitHeldItemLight").Invoke(player,new object[]{item});
   var emit=new{random=Random(),itemLocation=VB((Vector2)G(player,"itemLocation")),lights,dusts=Dusts(),spelunkerTimer=I(G(player,"spelunkerTimer")),
    itemRotation=Bits((float)G(player,"itemRotation")),density=Bits((float)G(T("Terraria.Dust"),"dCount"))};
   object update=null;
   if(updates){lights=new();M(T("Terraria.Dust"),"UpdateDust").Invoke(null,null);
    update=new{random=Random(),lights,dusts=Dusts(),density=Bits((float)G(T("Terraria.Dust"),"dCount"))};}
   rows.Add(JsonSerializer.SerializeToElement(new{tick=index,hitbox,located,emit,update}));index++;
  }
  return new{scenario=sc,initial,rows};
 }

 static object Tables(JsonElement request){
  var sets=T("Terraria.ID.ItemID").GetNestedType("Sets",F);
  bool[] torches=(bool[])G(sets,"Torches"),water=(bool[])G(sets,"WaterTorches");
  int[] list(bool[] a)=>Enumerable.Range(0,a.Length).Where(i=>a[i]).ToArray();
  S(main,"DiscoR",request.GetProperty("discoR").GetInt32());S(main,"DiscoG",request.GetProperty("discoG").GetInt32());S(main,"DiscoB",request.GetProperty("discoB").GetInt32());
  var colors=new List<object>();
  foreach(var demon in new[]{0f,0.25f,1f})foreach(var mouse in new[]{175,200,255}){
   S(main,"demonTorch",demon);S(main,"mouseTextColor",(byte)mouse);
   colors.Add(new{demonTorch=Bits(demon),mouseTextColor=mouse,rgb=Enumerable.Range(-1,26).Select(i=>Torch(i).Select(Bits).ToArray()).ToArray()});}
  var infos=request.GetProperty("items").EnumerateArray().Select(e=>ItemInfo(e.GetInt32())).ToArray();
  return new{itemCount=torches.Length,torches=list(torches),waterTorches=list(water),torchDust=((Array)G(T("Terraria.ID.TorchID"),"Dust")).Cast<object>().Select(I).ToArray(),torchCount=I(G(T("Terraria.ID.TorchID"),"Count")),
   torchColors=colors,items=infos,childSafetyDisabled=(bool)G(T("Terraria.GameContent.ChildSafety"),"Disabled"),maxDustToDraw=I(G(main,"maxDustToDraw")),dustLength=((Array)G(main,"dust")).Length};
 }

 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");
  using var input=JsonDocument.Parse(File.ReadAllText(args[1]));var request=input.RootElement;
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));M(main,"Initialize_TileAndNPCData1").Invoke(null,null);
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  bool childSafetyDefault=(bool)G(T("Terraria.GameContent.ChildSafety"),"Disabled");int maxDustDefault=I(G(main,"maxDustToDraw"));
  S(main,"maxDustToDraw",6000);var dust=(Array)G(main,"dust");
  for(int i=0;i<dust.Length;i++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",i);dust.SetValue(d,i);}
  // Lighting's dedicated initialization avoids creating a GPU screenshot camera; AddLight stays original.
  M(T("Terraria.Lighting"),"Initialize").Invoke(null,null);
  torchColor=M(T("Terraria.ID.TorchID"),"TorchColor");getAlpha=M(T("Terraria.Dust"),"GetAlpha");
  if(G(T("Terraria.ID.TorchID"),"_lights")==null)M(T("Terraria.ID.TorchID"),"Initialize").Invoke(null,null);
  var helper=Field(main,"SpelunkerProjectileHelper");if(helper.GetValue(inst)==null)helper.SetValue(inst,N(helper.FieldType));
  var textures=Field(T("Terraria.GameContent.TextureAssets"),"Item");
  if(textures.GetValue(null)==null)textures.SetValue(null,Array.CreateInstance(textures.FieldType.GetElementType(),((bool[])G(T("Terraria.ID.ItemID").GetNestedType("Sets",F),"Torches")).Length));
  foreach(var t in request.GetProperty("textures").EnumerateObject())Texture(int.Parse(t.Name),t.Value.GetProperty("width").GetInt32(),t.Value.GetProperty("height").GetInt32());
  var tables=Tables(request.GetProperty("tables"));
  // One file per scenario (native/<name>.json); native.json holds the tables and the scenario list.
  var directory=Path.Combine(Path.GetDirectoryName(args[0]),"native");Directory.CreateDirectory(directory);var names=new List<string>();
  foreach(var sc in request.GetProperty("scenarios").EnumerateArray()){
   var name=sc.GetProperty("name").GetString();names.Add(name);
   using var one=new FileStream(Path.Combine(directory,name+".json"),FileMode.CreateNew);JsonSerializer.Serialize(one,Scenario(sc));
  }
  using var output=new FileStream(args[0],FileMode.CreateNew);
  JsonSerializer.Serialize(output,new{desktopSha256=args[2],childSafetyDefault,maxDustDefault,textures=request.GetProperty("textures"),tables,scenarios=names});
 }
}
