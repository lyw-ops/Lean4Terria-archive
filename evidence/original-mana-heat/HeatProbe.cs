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

public static class HeatProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] args)=>args.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,args,null);
 static object Invoke(Type t,object o,string n,params object[] args)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,args);
 static object C(object o,string n,params object[] args)=>Invoke(o.GetType(),o,n,args);
 static uint Bits(float v)=>BitConverter.SingleToUInt32Bits(v);
 static object Random(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static object State()=>new{heat=Bits((float)G(player,"manaHeat")),bonus=Bits((float)G(player,"latestManaPotionDamageBonus")),duration=Bits((float)G(player,"latestManaPotionDuration")),types=((int[])G(player,"buffType")).Clone(),times=((int[])G(player,"buffTime")).Clone(),random=Random()};
 static List<object> lights=new();
 public static void CaptureLight(int x,int y,float r,float g,float b){lights.Add(new{x,y,rgb=new[]{Bits(r),Bits(g),Bits(b)}});}
 static object Dusts(){var dust=(Array)G(main,"dust");var result=new List<object>();
  for(int slot=0;slot<6000;slot++){var d=dust.GetValue(slot);if(!(bool)G(d,"active")||(int)G(d,"type")!=267)continue;
   var p=(Vector2)G(d,"position");var v=(Vector2)G(d,"velocity");var r=(Rectangle)G(d,"frame");var c=(Color)G(d,"color");
   result.Add(new{slot,type=(int)G(d,"type"),position=new[]{Bits(p.X),Bits(p.Y)},velocity=new[]{Bits(v.X),Bits(v.Y)},frame=new[]{r.X,r.Y,r.Width,r.Height},color=c.PackedValue,
    alpha=(int)G(d,"alpha"),scale=Bits((float)G(d,"scale")),fadeIn=Bits((float)G(d,"fadeIn")),rotation=Bits((float)G(d,"rotation")),
    active=(bool)G(d,"active"),noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),noLightEmittance=(bool)G(d,"noLightEmittance"),
    firstFrame=(bool)G(d,"firstFrame"),customPlayer=ReferenceEquals(G(d,"customData"),player),shader=G(d,"shader")!=null});
  }return result;
 }
 static object ClientTrace(string name,int seed,int frames,bool updates,string occupied="none",float px=100,float py=200,float density=0){
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",0);S(player,"active",true);
  S(player,"position",new Vector2(px,py));S(player,"oldPosition",new Vector2(px,py));S(player,"width",20);S(player,"height",42);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"gameMenu",false);S(main,"gamePaused",false);S(main,"dedServ",false);
  S(main,"screenPosition",Vector2.Zero);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(T("Terraria.Dust"),"dCount",density);
  S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  var dust=(Array)G(main,"dust");
  for(int slot=0;slot<dust.Length;slot++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",slot);S(d,"active",slot<6000&&(occupied=="full"||(occupied=="last"&&slot!=5999)||(occupied=="first"&&slot!=0)));dust.SetValue(d,slot);}
  var initial=State();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   var before=State();var particlesBefore=Dusts();C(player,"ProbeManaHeatVisuals",0);var afterVisuals=State();var particlesAfterVisuals=Dusts();
   C(player,"ResetEffects");C(player,"UpdateBuffs",0);
   float[] request=tick==0?new[]{.2f,2f}:null;if(request!=null)C(player,"TryApplyManaHeat",request[0],request[1]);
   var old=(Vector2)G(player,"position");S(player,"oldPosition",old);
   var movement=new Vector2(tick<40?2f:tick<80?-1.5f:0,(tick%10==0)?.5f:0);S(player,"position",old+movement);
   lights=new();if(updates)Invoke(T("Terraria.Dust"),null,"UpdateDust");
   rows.Add(JsonSerializer.SerializeToElement(new{tick,before,particlesBefore,afterVisuals,particlesAfterVisuals,request,movement=new[]{Bits(movement.X),Bits(movement.Y)},after=State(),particlesAfterDust=Dusts(),lights,density=Bits((float)G(T("Terraria.Dust"),"dCount"))}));
  }
  return new{name,seed,frames,updates,occupied,position=new[]{px,py},density,initial,rows};
 }
 static object Trace(string name,int seed,float heat,float bonus,float duration,int frames,Dictionary<int,float[]> pickups,int deathAt=int.MaxValue){
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",0);
  S(player,"position",new Vector2(100,200));S(player,"width",20);S(player,"height",42);
  S(player,"manaHeat",heat);S(player,"latestManaPotionDamageBonus",bonus);S(player,"latestManaPotionDuration",duration);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));
  var initial=State();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   var before=State();C(player,"ProbeManaHeatVisuals",0);var afterVisuals=State();
   if(tick>=deathAt){S(player,"dead",true);S(player,"respawnTimer",9999);S(main,"blockInput",true);C(player,"UpdateDead");}
   else{C(player,"ResetEffects");C(player,"UpdateBuffs",0);}
   var afterEffects=State();
   if(pickups.TryGetValue(tick,out var request))C(player,"TryApplyManaHeat",request[0],request[1]);
   // Force a JSON snapshot now: field arrays are mutated by subsequent calls.
   rows.Add(JsonSerializer.SerializeToElement(new{tick,before,afterVisuals,afterEffects,request=pickups.GetValueOrDefault(tick),after=State()}));
  }
  return new{name,seed,heat,bonus,duration,frames,pickups,deathAt,initial,rows};
 }
 static object[] DrawCases(){
  var dust=(Array)G(main,"dust");foreach(var d in dust)S(d,"active",false);
  var field=Field(T("Terraria.GameContent.TextureAssets"),"Dust");var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);
  Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,1000);Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,120);
  var asset=N(field.FieldType,"Images/Dust");field.FieldType.GetProperty("Value",F).SetValue(asset,texture);var state=field.FieldType.GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));field.SetValue(null,asset);
  var matrixField=Field(main,"GameViewMatrix");var matrix=N(matrixField.FieldType,new object[]{null});matrixField.SetValue(null,matrix);
  S(matrix,"_viewport",new Viewport(0,0,1120,704));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);
  S(matrix,"_zoom",Vector2.One);S(matrix,"_translation",Vector2.Zero);
  foreach(var name in new[]{"_zoomMatrix","_transformationMatrix","_normalizedTransformationMatrix","_effectMatrix"})S(matrix,name,Matrix.Identity);
  var batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);
  foreach(var n in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var f=Field(typeof(SpriteBatch),n);f.SetValue(batch,Array.CreateInstance(f.FieldType.GetElementType(),1024));}
  S(batch,"beginCalled",false);S(batch,"numSprites",0);S(main,"spriteBatch",batch);
  var result=new List<object>();var d0=dust.GetValue(0);S(d0,"type",267);S(d0,"active",true);S(d0,"frame",new Rectangle(670,70,8,8));
  foreach(var color in new[]{Color.Blue,Color.White})foreach(var scale in new[]{.4f,1f,1.2f})foreach(var rotation in new[]{0f,.3f,1.5f})foreach(var position in new[]{new Vector2(100.25f,200.5f),new Vector2(-1004,200),new Vector2(-1003,200),new Vector2(20,-1054),new Vector2(20,-1053)}){
   S(d0,"color",color);S(d0,"scale",scale);S(d0,"rotation",rotation);S(d0,"position",position);S(d0,"alpha",200);S(d0,"active",true);S(d0,"shader",null);
   S(main,"screenPosition",Vector2.Zero);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(batch,"numSprites",0);
   C(G(main,"instance"),"DrawDust");
   var infos=(Array)G(batch,"spriteInfos");var count=(int)G(batch,"numSprites");var sprites=Enumerable.Range(0,count).Select(i=>{var info=infos.GetValue(i);var values=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float x?(object)Bits(x):v is Color c?c.PackedValue:v;});return(object)new{texture="Images/Dust",values};}).ToArray();
   result.Add(new{color=color.PackedValue,scale=Bits(scale),rotation=Bits(rotation),position=new[]{Bits(position.X),Bits(position.Y)},active=(bool)G(d0,"active"),sprites});
  }return result.ToArray();
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));Invoke(main,null,"Initialize_TileAndNPCData1");
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);
  S(main,"maxDustToDraw",6000);var dust=(Array)G(main,"dust");
  for(int i=0;i<dust.Length;i++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",i);dust.SetValue(d,i);}
  var traces=args.Length>2&&(args[2]=="draw"||args[2]=="pressure")?Array.Empty<object>():new[]{
   Trace("star-expiry",42,0,0,0,150,new(){{7,new[]{.2f,2f}}}),
   Trace("refresh-shorter",918,0,0,0,210,new(){{0,new[]{.2f,2f}},{30,new[]{.1f,.5f}},{50,new[]{.3f,2.5f}}}),
   Trace("zero-bonus",71,0,0,0,20,new(){{0,new[]{0f,2f}},{7,new[]{.2f,0f}}}),
   Trace("zero-duration-active",12,1,0,0,30,new(){{0,new[]{.2f,2f}},{4,new[]{.4f,0f}}}),
   Trace("death-after-star",123,0,0,0,24,new(){{0,new[]{.2f,2f}}},8)
  };
  // Lighting's dedicated initialization avoids creating a GPU screenshot
  // camera; AddLight and every dust method remain original.
  S(main,"dedServ",true);Invoke(T("Terraria.Lighting"),null,"Initialize");
  var clients=args.Length>2&&args[2]=="draw"?Array.Empty<object>():args.Length>2&&args[2]=="pressure"?new[]{ClientTrace("only-last-success",1,24,false,"last")}:new[]{ClientTrace("client-moving",813,180,true),ClientTrace("client-still",12,150,true),
   ClientTrace("outside-viewport",77,20,false,px:20000),ClientTrace("pool-full",32,20,false,"full"),
   ClientTrace("only-last-slot",93,140,false,"last"),ClientTrace("only-first-slot",111,24,false,"first"),
   ClientTrace("density-half",124,30,false,density:.5f)};
  var draws=args.Length>2&&args[2]=="pressure"?Array.Empty<object>():DrawCases();
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],allocationDisabledBy="gameMenu",traces,clients,draws});
 }
}
