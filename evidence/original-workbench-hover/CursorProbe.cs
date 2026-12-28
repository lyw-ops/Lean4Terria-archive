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
static class CursorProbe {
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
  var array=(Array)G(T("Terraria.GameContent.TextureAssets"),"Item");var type=array.GetType().GetElementType();
  var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",w);S(texture,"<Height>k__BackingField",h);
  var name="Images/Item_"+id;var asset=N(type,name);type.GetProperty("Value",F).SetValue(asset,texture);var state=type.GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));array.SetValue(asset,id);textures[texture]=name;
 }
 static object DrawOne(int id=148,int held=3507,float scale=1,int x=100,int y=200,int push=0,bool enabled=true,bool npc=false,bool ui=false,bool reversed=false,int mouseType=0,int mouseStack=0,int fakeType=0,int fakeStack=0,int alpha=0,bool dead=false){
  var selected=((Array)G(player,"inventory")).GetValue(0);Invoke(selected,"SetDefaults",held);S(selected,"alpha",alpha);
  S(player,"cursorItemIconEnabled",enabled);S(player,"cursorItemIconID",id);S(player,"cursorItemIconPush",push);S(player,"cursorItemIconReversed",reversed);S(player,"cursorItemIconText","");S(player,"mouseInterface",ui);S(player,"dead",dead);
  S(main,"HoveringOverAnNPC",npc);S(main,"cursorScale",scale);S(main,"mouseX",x);S(main,"mouseY",y);
  Invoke(G(main,"mouseItem"),"SetDefaults",mouseType);S(G(main,"mouseItem"),"stack",mouseStack);
  C(T("Terraria.GameContent.FakeCursorItem"),null,"Reset");C(T("Terraria.GameContent.FakeCursorItem"),null,"Add",fakeType,fakeStack,0);
  var before=Cache();S(batch,"numSprites",0);Invoke(instance,"DrawInterface_40_InteractItemIcon");
  var infos=(Array)G(batch,"spriteInfos");var count=(int)G(batch,"numSprites");
  var sprites=Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var values=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)Bits(z):v is Color c?c.PackedValue:v;});var hash=Convert.ToInt32(values["textureHash"]);var texture=textures.Single(t=>t.Key.GetHashCode()==hash).Value;return new{texture,values};}).ToArray();
  return new{id,held,scale=Bits(scale),x,y,push,enabled,npc,ui,reversed,mouseType,mouseStack,fakeType,fakeStack,alpha,dead,before,after=Cache(),iconID=(int)G(player,"cursorItemIconID"),sprites,random=Random()};
 }
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);((Array)G(main,"player")).SetValue(player,0);S(main,"mouseItem",N(T("Terraria.Item")));
  Texture(36,32,18);Texture(148,12,20);Texture(3117,16,20);Texture(5322,12,20);Texture(3507,32,32);
  var samples=(IDictionary)G(T("Terraria.ID.ContentSamples"),"ItemsByType");foreach(var id in new[]{148,3117,5322,36,3507}){var sample=N(T("Terraria.Item"));Invoke(sample,"SetDefaults",id);samples[id]=sample;}
  batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);foreach(var n in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var field=Field(typeof(SpriteBatch),n);field.SetValue(batch,Array.CreateInstance(field.FieldType.GetElementType(),1024));}S(batch,"beginCalled",true);S(batch,"numSprites",0);S(main,"spriteBatch",batch);
  S(main,"_itemIconCacheTime",0);S(main,"_itemIconCacheSelectedItemID",0);S(main,"_itemIconCacheScreenPosition",Vector2.Zero);
  var initialClock=new{alpha=Bits((float)G(main,"cursorAlpha")),direction=(int)G(main,"cursorColorDirection"),scale=Bits((float)G(main,"cursorScale"))};
  var metadata=new[]{148,3117,5322,36}.Select(id=>{var it=samples[id];var rect=(Rectangle)C(T("Terraria.Item"),null,"GetDrawHitbox",id,null);return new{id,alpha=(int)G(it,"alpha"),color=((Color)G(it,"color")).PackedValue,glowMask=Convert.ToInt32(G(it,"glowMask")),animation=((Array)G(main,"itemAnimations")).GetValue(id)!=null,pulse=((bool[])G(T("Terraria.ID.ItemID+Sets"),"ItemIconPulse"))[id],hitbox=new[]{rect.X,rect.Y,rect.Width,rect.Height}};}).ToArray();
  var draws=new List<object>();
  foreach(var id in new[]{148,3117,5322,36})foreach(var scale in new[]{.98f,1f,1.1f,1.234567f})foreach(var mouse in new[]{(0,0),(100,200),(-32,700),(1119,703)})foreach(var push in new[]{-4,0,7})foreach(var reversed in new[]{false,true})foreach(var sameHeld in new[]{false,true})draws.Add(DrawOne(id,sameHeld?id:3507,scale,mouse.Item1,mouse.Item2,push,reversed:reversed));
  foreach(var id in new[]{148,3117,5322,36}){
   draws.Add(DrawOne(id,enabled:false));draws.Add(DrawOne(id,npc:true));draws.Add(DrawOne(id,ui:true));
   draws.Add(DrawOne(id,mouseType:9,mouseStack:1));draws.Add(DrawOne(id,mouseType:9,mouseStack:0));
   draws.Add(DrawOne(id,fakeType:9,fakeStack:1));draws.Add(DrawOne(id,fakeType:9,fakeStack:0));
   draws.Add(DrawOne(id,alpha:180));draws.Add(DrawOne(0,held:id,alpha:180));draws.Add(DrawOne(id,dead:true));draws.Add(DrawOne(id,scale:0));
  }
  var caches=new List<object>();
  void Remember(int x,int y,int item){S(main,"mouseX",x);S(main,"mouseY",y);C(main,null,"ItemIconCacheUpdate",item);}
  void Cached(string label,int x=100,int y=200,int held=148,int id=0,bool enabled=false,bool npc=false,bool ui=false,int mouseType=0,int mouseStack=0,int fakeType=0,int fakeStack=0,int? remember=null,int anchorX=100,int anchorY=200){
   if(remember.HasValue)Remember(anchorX,anchorY,remember.Value);
   caches.Add(new{label,remember,anchorX,anchorY,draw=DrawOne(id,held,x:x,y:y,enabled:enabled,npc:npc,ui:ui,mouseType:mouseType,mouseStack:mouseStack,fakeType:fakeType,fakeStack:fakeStack)});
  }
  for(int k=0;k<22;k++)Cached("stationary-"+k,remember:k==0?148:null);
  for(int k=0;k<12;k++)Cached("moved-still-"+k,x:101);
  Cached("exact-four",x:104,remember:148);Cached("over-four",x:105);
  Cached("diagonal-inside",x:103,y:202,remember:148);Cached("diagonal-outside",x:103,y:203);
  Cached("selection-changed",held:3117,remember:148);
  Cached("npc-does-not-verify",x:200,npc:true,remember:148);Cached("ui-does-not-verify",x:200,ui:true);Cached("resume-verify",x:101);
  Cached("empty-typed-mouse-stops-cache",mouseType:9,mouseStack:0);
  Cached("fake-item-does-not-stop-cached-path",fakeType:9,fakeStack:1);
  Cached("raw-icon-local-before-swap",id:148,held:3117,remember:3117);
  Cached("raw-present-active",id:5322,enabled:true,held:3117);
  S(main,"_itemIconCacheTime",0);S(main,"_itemIconCacheSelectedItemID",0);S(main,"_itemIconCacheScreenPosition",Vector2.Zero);
  S(main,"cursorAlpha",0f);S(main,"cursorColorDirection",1);S(main,"cursorScale",0f);
  var clockRows=new List<object>();object Clock()=>new{alpha=Bits((float)G(main,"cursorAlpha")),direction=(int)G(main,"cursorColorDirection"),scale=Bits((float)G(main,"cursorScale"))};
  for(int tick=0;tick<240;tick++){
   int updates=tick%11==0?3:tick%7==0?0:1;var before=Clock();for(int k=0;k<updates;k++)C(main,null,"CursorColor");var afterUpdate=Clock();
   int count=tick%5==0?0:tick%3==0?2:1;var icons=new List<object>();for(int k=0;k<count;k++)icons.Add(DrawOne(new[]{148,3117,5322,36}[tick/30%4],scale:(float)G(main,"cursorScale"),x:100+tick%9,y:200));
   clockRows.Add(new{tick,updates,before,afterUpdate,draws=icons,afterDraw=Clock()});
  }

  var clockCases=new List<object>();
  foreach(var start in new[]{(0.985f,1),(0.615f,-1),(0.6f,0),(1f,0),(1.2f,-1),(.4f,1)}){
   S(main,"cursorAlpha",start.Item1);S(main,"cursorColorDirection",start.Item2);S(main,"cursorScale",0f);var initial=Clock();var values=new List<object>();
   for(int k=0;k<6;k++){C(main,null,"CursorColor");values.Add(Clock());}
   clockCases.Add(new{alpha=Bits(start.Item1),direction=start.Item2,initial,values,random=Random()});
  }
  var batchFields=typeof(SpriteBatch).GetFields(F).Select(f=>new{name=f.Name,type=f.FieldType.FullName});
  var texInfo=(Array)G(batch,"textureInfo");var textureFields=texInfo.GetType().GetElementType().GetFields(F).Select(f=>new{name=f.Name,type=f.FieldType.FullName});
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{sha256=args[1],initialClock,batchFields,textureFields,metadata,draws,caches,clockRows,clockCases});Console.WriteLine("captured "+draws.Count+" matrix Draw40 calls plus "+caches.Count+" cache operations and "+clockRows.Count+" clock rows");
 }
}
