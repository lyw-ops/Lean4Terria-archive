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

public static class RefillProbe {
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
 static List<object> lights=new();
 public static void CaptureLight(int x,int y,float r,float g,float b){lights.Add(new{x,y,rgb=new[]{Bits(r),Bits(g),Bits(b)}});}
 static object Dusts(){var dust=(Array)G(main,"dust");var result=new List<object>();
  for(int slot=0;slot<6000;slot++){var d=dust.GetValue(slot);if(!(bool)G(d,"active")||(int)G(d,"type")!=45)continue;
   var p=(Vector2)G(d,"position");var v=(Vector2)G(d,"velocity");var r=(Rectangle)G(d,"frame");var c=(Color)G(d,"color");
   result.Add(new{slot,type=(int)G(d,"type"),position=new[]{Bits(p.X),Bits(p.Y)},velocity=new[]{Bits(v.X),Bits(v.Y)},frame=new[]{r.X,r.Y,r.Width,r.Height},color=c.PackedValue,
    alpha=(int)G(d,"alpha"),scale=Bits((float)G(d,"scale")),fadeIn=Bits((float)G(d,"fadeIn")),rotation=Bits((float)G(d,"rotation")),
    active=(bool)G(d,"active"),noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),noLightEmittance=(bool)G(d,"noLightEmittance"),
    firstFrame=(bool)G(d,"firstFrame"),customPlayer=G(d,"customData")!=null,shader=G(d,"shader")!=null});
  }return result;
 }
 public static Color FixtureLight(int x,int y)=>new Color(96,128,192,255);
 static int sounds;
 public static void CaptureSound(int id){if(id==25)sounds++;}
 static object State()=>new{mana=(int)G(player,"statMana"),maximum=(int)G(player,"statManaMax2"),count=(int)G(player,"manaRegenCount"),regen=(int)G(player,"manaRegen"),random=Random()};
 static bool Occupied(string kind,int slot)=>kind=="full" || kind=="last"&&slot!=5999 || kind=="mixed"&&slot%2==0 || kind.StartsWith("prefix-")&&slot<int.Parse(kind.Substring(7));
 static object Trace(string name,int seed,int frames,bool updates,string occupied="none",float px=100,float py=200,float density=0,bool enabled=true,bool local=true,bool manaV2=true,int animation=0,int reuse=0,bool moving=false,bool wet=false,int initialMana=19){
  player=N(T("Terraria.Player"));((Array)G(main,"player")).SetValue(player,0);S(player,"whoAmI",local?0:1);S(player,"active",true);
  S(player,"position",new Vector2(px,py));S(player,"oldPosition",new Vector2(px,py));S(player,"width",20);S(player,"height",42);
  S(player,"statMana",initialMana);S(player,"statManaMax",20);S(player,"statManaMax2",20);S(player,"manaRegenCount",119);S(player,"manaRegenDelay",0f);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"gameMenu",!enabled);S(main,"gamePaused",false);S(main,"dedServ",false);
  S(main,"screenPosition",Vector2.Zero);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(T("Terraria.Dust"),"dCount",density);
  S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);S(T("Terraria.Testing.DebugOptions"),"ManaV2",manaV2);
  var dust=(Array)G(main,"dust");for(int slot=0;slot<dust.Length;slot++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",slot);S(d,"active",slot<6000&&Occupied(occupied,slot));S(d,"type",4);dust.SetValue(d,slot);}
  var initial=State();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   int delta=tick>0&&tick%40==0?-1:0;if(delta!=0)S(player,"statMana",(int)G(player,"statMana")+delta);
   S(player,"itemAnimation",animation);S(player,"reuseDelay",reuse);S(player,"velocity",Vector2.Zero);S(player,"wet",wet);
   var before=State();var particlesBefore=Dusts();sounds=0;C(player,"UpdateManaRegen");var after=State();var particlesAfter=Dusts();
   var movement=moving?new Vector2(tick<90?1.5f:-.75f,tick%13==0?.25f:0):Vector2.Zero;
   S(player,"velocity",movement);var pos=(Vector2)G(player,"position");S(player,"oldPosition",pos);S(player,"position",pos+movement);
   lights=new();if(updates)Invoke(T("Terraria.Dust"),null,"UpdateDust");
   var drawAlpha=new Color(96,128,192,255);var colors=new List<object>();foreach(var d in dust)if((bool)G(d,"active")&&(int)G(d,"type")==45){var c=(Color)C(d,"GetAlpha",drawAlpha);colors.Add(new{slot=(int)G(d,"dustIndex"),value=c.PackedValue});}
   rows.Add(JsonSerializer.SerializeToElement(new{tick,delta,animation,reuse,before,particlesBefore,after,particlesAfter,sounds,movement=new[]{Bits(movement.X),Bits(movement.Y)},afterDust=State(),particlesAfterDust=Dusts(),lights,colors,density=Bits((float)G(T("Terraria.Dust"),"dCount"))}));
  }
  return new{name,seed,frames,updates,occupied,position=new[]{px,py},density,enabled,local,manaV2,animation,reuse,moving,wet,initialMana,initial,rows};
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
  var result=new List<object>();var d0=dust.GetValue(0);S(d0,"type",45);S(d0,"active",true);S(d0,"frame",new Rectangle(450,10,8,8));
  foreach(var camera in new[]{Vector2.Zero,new Vector2(.5f,-.25f),new Vector2(-.5f,.25f)})foreach(var color in new[]{Color.Transparent})foreach(var scale in new[]{.4f,1f,1.2f})foreach(var rotation in new[]{0f,.3f,1.5f})foreach(var position in new[]{new Vector2(100.25f,200.5f),new Vector2(-1004,200),new Vector2(-1003,200),new Vector2(20,-1054),new Vector2(20,-1053)}){
   S(d0,"color",color);S(d0,"scale",scale);S(d0,"rotation",rotation);S(d0,"position",position);S(d0,"alpha",255);S(d0,"active",true);S(d0,"shader",null);S(d0,"noLight",true);S(d0,"noGravity",true);
   S(main,"screenPosition",camera);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(batch,"numSprites",0);
   var rngBefore=Random();C(G(main,"instance"),"DrawDust");
   var infos=(Array)G(batch,"spriteInfos");var count=(int)G(batch,"numSprites");var sprites=Enumerable.Range(0,count).Select(i=>{var info=infos.GetValue(i);var values=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float x?(object)Bits(x):v is Color c?c.PackedValue:v;});return(object)new{texture="Images/Dust",values};}).ToArray();
   result.Add(new{color=color.PackedValue,scale=Bits(scale),rotation=Bits(rotation),position=new[]{Bits(position.X),Bits(position.Y)},camera=new[]{Bits(camera.X),Bits(camera.Y)},active=(bool)G(d0,"active"),rngBefore,rngAfter=Random(),sprites});
  }return result.ToArray();
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));Invoke(main,null,"Initialize_TileAndNPCData1");
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"gameMenu",true);S(main,"maxDustToDraw",6000);
  Invoke(T("Terraria.Lighting"),null,"Initialize");
  var traces=new List<object>();int seed=15000;
  foreach(bool local in new[]{true,false})foreach(bool v2 in new[]{true,false})foreach(int anim in new[]{0,10})foreach(int reuse in new[]{0,3})
   traces.Add(Trace("gates-"+seed,seed++,1,false,local:local,manaV2:v2,animation:anim,reuse:reuse));
  foreach(string occupied in new[]{"none","full","last","mixed","prefix-3100","prefix-3700","prefix-4300","prefix-4900","prefix-5500"})foreach(int k in new[]{0,1,2,3})
   traces.Add(Trace(occupied+"-"+k,seed++,3,false,occupied));
  foreach(float px in new[]{-410f,-409.75f,-400f,1519f,1520f,20000f})traces.Add(Trace("viewport-"+px,seed++,1,false,px:px));
  traces.Add(Trace("headless",seed++,1,false,enabled:false));
  traces.Add(Trace("not-yet-full",seed++,1,false,initialMana:18));
  traces.Add(Trace("already-full",seed++,1,false,initialMana:20));
  traces.Add(Trace("continuous-still",seed++,240,true));
  traces.Add(Trace("continuous-moving",seed++,240,true,moving:true));
  traces.Add(Trace("continuous-wet",seed++,240,true,moving:true,wet:true));
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],traces,draws=DrawCases()});
 }
}
