using System;
using System.IO;
using System.Linq;
using System.Collections;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
static class MouseProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game;static Type main;static object instance,player;static SpriteBatch batch;static Dictionary<Texture2D,string> textures=new();
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n)=>t.GetField(n,F)??throw new MissingFieldException(t.FullName,n);
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Invoke(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint Bits(float x)=>BitConverter.SingleToUInt32Bits(x);
 static object Random(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static object Cache()=>new{time=(int)G(main,"_itemIconCacheTime"),item=(int)G(main,"_itemIconCacheSelectedItemID"),position=new[]{Bits(((Vector2)G(main,"_itemIconCacheScreenPosition")).X),Bits(((Vector2)G(main,"_itemIconCacheScreenPosition")).Y)}};
 static void Texture(int id,int w,int h){
  var array=(Array)G(T("Terraria.GameContent.TextureAssets"),"Cursors");var type=array.GetType().GetElementType();
  var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",w);S(texture,"<Height>k__BackingField",h);
  var name="Images/UI/Cursor_"+id;var asset=N(type,name);type.GetProperty("Value",F).SetValue(asset,texture);var state=type.GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));array.SetValue(asset,id);textures[texture]=name;
 }

 static object Clock()=>new{alpha=Bits((float)G(main,"cursorAlpha")),direction=(int)G(main,"cursorColorDirection"),scale=Bits((float)G(main,"cursorScale")),color=((Color)G(main,"cursorColor")).PackedValue};
 static object DrawOne(float scale,Color color,Color border,int x,int y,bool menu=false,bool grabbing=false,bool dead=false,bool ui=false){
  S(main,"cursorScale",scale);S(main,"cursorColor",color);S(main,"MouseBorderColor",border);S(main,"mouseX",x);S(main,"mouseY",y);S(main,"gameMenu",menu);S(main,"alreadyGrabbingSunOrMoon",grabbing);S(player,"dead",dead);S(player,"mouseInterface",ui);S(player,"hasRainbowCursor",false);
  var randomBefore=Random();S(batch,"numSprites",0);var offset=(Vector2)C(main,null,"DrawThickCursor",false);var thickCount=(int)G(batch,"numSprites");C(main,null,"DrawCursor",offset,false);
  var infos=(Array)G(batch,"spriteInfos");var count=(int)G(batch,"numSprites");
  var sprites=Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var values=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)Bits(z):v is Color c?c.PackedValue:v;});var hash=Convert.ToInt32(values["textureHash"]);var texture=textures.Single(t=>t.Key.GetHashCode()==hash).Value;return new{texture,values};}).ToArray();
  var renderer=G(main,"ParticleSystem_OverCursor");var settings=G(renderer,"Settings");var anchor=(Vector2)G(settings,"AnchorPosition");
  return new{scale=Bits(scale),color=color.PackedValue,border=border.PackedValue,x,y,menu,grabbing,dead,ui,thick=(bool)C(main,null,"get_ThickMouse"),offset=new[]{Bits(offset.X),Bits(offset.Y)},thickCount,sprites,anchor=new[]{Bits(anchor.X),Bits(anchor.Y)},randomBefore,randomAfter=Random()};
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var initial=new{mouse=((Color)G(main,"mouseColor")).PackedValue,border=((Color)G(main,"MouseBorderColor")).PackedValue,cursor=((Color)G(main,"cursorColor")).PackedValue,thick=(bool)C(main,null,"get_ThickMouse"),clock=Clock()};
  Console.WriteLine("initial "+JsonSerializer.Serialize(initial));
  instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);((Array)G(main,"player")).SetValue(player,0);S(main,"mouseItem",N(T("Terraria.Item")));
  S(main,"ParticleSystem_OverCursor",N(T("Terraria.Graphics.Renderers.ParticleRenderer")));
  Texture(0,14,14);Texture(11,18,18);
  batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);foreach(var n in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var field=Field(typeof(SpriteBatch),n);field.SetValue(batch,Array.CreateInstance(field.FieldType.GetElementType(),1024));}S(batch,"beginCalled",true);S(batch,"numSprites",0);S(main,"spriteBatch",batch);
  var draws=new List<object>();
  foreach(var scale in new[]{0f,.98f,1.1f,1.234567f})foreach(var mouse in new[]{(0,0),(100,200),(-32,700),(1119,703),(16777217,-16777217)})foreach(var color in new[]{Color.White,new Color(17,200,255,149),new Color(255,0,37,0),new Color(0,1,2,255)})foreach(var border in new[]{Color.Transparent,Color.Black,new Color(200,40,90,128),new Color(255,255,255,1),new Color(64,64,64,64),new Color(255,0,0,0)})
   draws.Add(DrawOne(scale,color,border,mouse.Item1,mouse.Item2));
  foreach(var menu in new[]{false,true})foreach(var grab in new[]{false,true})foreach(var dead in new[]{false,true})foreach(var ui in new[]{false,true})foreach(var border in new[]{Color.Transparent,Color.Black})
   draws.Add(DrawOne(.98f,new Color(153,153,153,224),border,100,200,menu,grab,dead,ui));
  var steps=new List<object>();S(main,"cursorAlpha",0f);S(main,"cursorColorDirection",1);S(main,"cursorScale",0f);
  S(main,"cursorColor",new Color{PackedValue=(uint)initial.GetType().GetProperty("cursor").GetValue(initial)});
  var mouseColors=new[]{Color.White,new Color(255,50,95,255),new Color(37,149,251,23),new Color(0,1,2,0)};
  for(int tick=0;tick<240;tick++){
   var mouse=mouseColors[tick/15%4];S(main,"mouseColor",mouse);int updates=tick%11==0?3:tick%7==0?0:1;
   var before=Clock();var randomBefore=Random();for(int k=0;k<updates;k++)C(main,null,"CursorColor");var after=Clock();int count=tick%5==0?0:tick%3==0?2:1;
   var row=new List<object>();for(int k=0;k<count;k++)row.Add(DrawOne((float)G(main,"cursorScale"),(Color)G(main,"cursorColor"),tick%2==0?Color.Black:Color.Transparent,100+tick%7,200));
   steps.Add(new{tick,mouse=mouse.PackedValue,updates,before,after,draws=row,afterDraw=Clock(),randomBefore,randomAfter=Random()});
  }
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{sha256=args[1],initial,draws,steps});Console.WriteLine("captured "+draws.Count+" pointer calls and "+steps.Count+" continuous cursor-color rows");
 }
}
