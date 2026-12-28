using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
using ReLogic.Graphics;
using System.Collections.Generic;
public static class BuffProbe {
 const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game;static Type main;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo F(Type t,string n){for(;t!=null;t=t.BaseType){var f=t.GetField(n,B|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(n);}
 static object G(object o,string n)=>o is Type t?F(t,n).GetValue(null):F(o.GetType(),n).GetValue(o);
 static void S(object o,string n,object v){if(o is Type t)F(t,n).SetValue(null,v);else F(o.GetType(),n).SetValue(o,v);}
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(object o,string n,params object[] a){try{return(o is Type t?t:o.GetType()).InvokeMember(n,B|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o is Type?null:o,a);}catch(TargetInvocationException e)when(e.InnerException!=null){System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}}
 public static void Main(string[] args){
  AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(AppContext.BaseDirectory,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"Terraria.exe"));Run(args);
 }
 static object instance,player;static SpriteBatch batch;static List<object> texts=new();static List<object> events=new();static Dictionary<object,string> fontNames=new();static Dictionary<object,string> textureNames=new();
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);
 static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 public static void CaptureText(SpriteBatch sb,DynamicSpriteFont font,string text,Vector2 position,Color color,float rotation,Vector2 origin,float scale,SpriteEffects effects,float depth,Vector2[] offsets,Color[] colors){
  texts.Add(new{kind="text",font=fontNames[font],text,position=V(position),rgba=color.PackedValue,rotation=U(rotation),origin=V(origin),scale=V(new Vector2(scale)),effects=(int)effects,depth=U(depth)});
  DynamicSpriteFontExtensionMethods.DrawString(sb,font,text,position,color,rotation,origin,scale,effects,depth,offsets,colors);
 }
 public static void CaptureTextVector(DynamicSpriteFont font,SpriteBatch sb,string text,Vector2 position,Color color,float rotation,Vector2 origin,Vector2 scale,SpriteEffects effects,float depth,Vector2[] offsets,Color[] colors){
  texts.Add(new{kind="text",font=fontNames[font],text,position=V(position),rgba=color.PackedValue,rotation=U(rotation),origin=V(origin),scale=V(scale),effects=(int)effects,depth=U(depth)});
  C(font,"DrawString",sb,text,position,color,rotation,origin,scale,effects,depth,offsets,colors);
 }
 public static void CaptureShadow(SpriteBatch sb,DynamicSpriteFont font,string text,Vector2 position,Color color,float rotation,Vector2 origin,Vector2 scale,float maxWidth,float spread){
  texts.Add(new{kind="shadow",font=fontNames[font],text,position=V(position),rgba=color.PackedValue,rotation=U(rotation),origin=V(origin),scale=V(scale),maxWidth=U(maxWidth),spread=U(spread)});
  C(T("Terraria.UI.Chat.ChatManager"),"DrawColorCodedStringWithShadow",sb,font,text,position,color,rotation,origin,scale,maxWidth,spread);
 }
 public static Microsoft.Xna.Framework.Audio.SoundEffectInstance CaptureSound(int type,int x,int y,int style,float volume,float pitch){events.Add(new{kind="sound",type});return (Microsoft.Xna.Framework.Audio.SoundEffectInstance)C(T("Terraria.Audio.SoundEngine"),"PlaySound",type,x,y,style,volume,pitch);}
 public static void CaptureRemoval(int slot){events.Add(new{kind="remove",slot});}
 static Texture2D Texture(string name,int w,int h){var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);F(typeof(Texture2D),"<Width>k__BackingField").SetValue(tex,w);F(typeof(Texture2D),"<Height>k__BackingField").SetValue(tex,h);textureNames[tex]=name;return tex;}
 static object Asset(Type kind,string name,object value){var asset=N(kind,name);kind.GetProperty("Value",B).SetValue(asset,value);var state=kind.GetProperty("State",B);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));return asset;}
 static int I(JsonElement j)=>j.GetInt32();static float Bits(JsonElement j)=>BitConverter.UInt32BitsToSingle(j.GetUInt32());
 static Rectangle Rect(JsonElement j){var a=j.EnumerateArray().Select(I).ToArray();return new Rectangle(a[0],a[1],a[2],a[3]);}
 static object Font(string name,JsonElement data){
  var relogic=typeof(DynamicSpriteFont).Assembly;var type=relogic.GetType("ReLogic.Graphics.FontPage",true);
  var pages=Array.CreateInstance(type,data.GetProperty("pages").GetArrayLength());int index=0;
  foreach(var page in data.GetProperty("pages").EnumerateArray()){
   var t=page.GetProperty("texture");var tex=Texture("Fonts/"+name+".page"+index,I(t.GetProperty("width")),I(t.GetProperty("height")));
   var glyphs=page.GetProperty("glyphs").EnumerateArray().Select(Rect).ToList();var padding=page.GetProperty("padding").EnumerateArray().Select(Rect).ToList();var chars=page.GetProperty("chars").EnumerateArray().Select(c=>c.GetString()[0]).ToList();
   var kern=page.GetProperty("kerning").EnumerateArray().Select(v=>{var a=v.EnumerateArray().Select(Bits).ToArray();return new Vector3(a[0],a[1],a[2]);}).ToList();
   pages.SetValue(N(type,tex,glyphs,padding,chars,kern),index++);
  }
  var font=N(typeof(DynamicSpriteFont),Bits(data.GetProperty("spacing_bits")),I(data.GetProperty("line_spacing")),data.GetProperty("default").GetString()[0]);C(font,"SetPages",pages);fontNames[font]="Fonts/"+name;return font;
 }
 static void Assets(){
  var data=JsonDocument.Parse(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,"assets.json"))).RootElement;
  var assets=T("Terraria.GameContent.TextureAssets");var buffs=(Array)G(assets,"Buff");
  foreach(var e in data.GetProperty("buffs").EnumerateObject()){int id=int.Parse(e.Name);var d=e.Value;var name="Images/Buff_"+id;buffs.SetValue(Asset(buffs.GetType().GetElementType(),name,Texture(name,I(d.GetProperty("width")),I(d.GetProperty("height")))),id);}
  foreach(var name in new[]{"Mouse_Text","Item_Stack"}){var f=F(T("Terraria.GameContent.FontAssets"),name=="Mouse_Text"?"MouseText":"ItemStack");f.SetValue(null,Asset(f.FieldType,"Fonts/"+name,Font(name,data.GetProperty("fonts").GetProperty(name))));}
 }
 static void Batch(){
  batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);
  foreach(var name in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var f=F(typeof(SpriteBatch),name);f.SetValue(batch,Array.CreateInstance(f.FieldType.GetElementType(),65536));}
  S(batch,"beginCalled",true);F(typeof(SpriteBatch),"sortMode").SetValue(batch,Enum.ToObject(F(typeof(SpriteBatch),"sortMode").FieldType,2));S(batch,"numSprites",0);S(main,"spriteBatch",batch);
 }
 static object[] Sprites(){var info=(Array)G(batch,"spriteInfos");var textures=(Array)G(batch,"textureInfo");return Enumerable.Range(0,(int)G(batch,"numSprites")).Select(i=>{var o=info.GetValue(i);var values=o.GetType().GetFields(B).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(o);return v is float x?(object)U(x):v is Color c?c.PackedValue:v;});return(object)new{texture=textureNames[textures.GetValue(i)],values};}).ToArray();}
 static object State()=>new{types=((int[])G(player,"buffType")).ToArray(),times=((int[])G(player,"buffTime")).ToArray(),alpha=((float[])G(main,"buffAlpha")).Take(44).Select(U).ToArray(),mouseInterface=(bool)G(player,"mouseInterface"),buffString=(string)G(main,"buffString")};
 static object Frame(bool inventory,int mx,int my,bool right=false,int equipPage=2,bool release=true,int width=1120,int height=704,int mapStyle=0,int mapOffset=0,bool honeyWet=false,bool thickMouse=true,bool holdingItem=false,int color=255,float manaHeat=1f){
  S(player,"manaHeat",manaHeat);
  S(main,"playerInventory",inventory);S(main,"EquipPage",equipPage);S(main,"mouseX",mx);S(main,"mouseY",my);S(main,"mouseRight",right);S(main,"mouseRightRelease",release);S(main,"screenWidth",width);S(main,"screenHeight",height);S(main,"mapStyle",mapStyle);S(main,"mH",mapOffset);S(player,"honeyWet",honeyWet);S(main,"MouseBorderColor",thickMouse?Color.White:Color.Transparent);S(main,"mouseTextColor",(byte)color);var held=N(T("Terraria.Item"));if(holdingItem)C(held,"SetDefaults",9);S(main,"mouseItem",held);S(player,"mouseInterface",false);S(batch,"numSprites",0);texts=new();events=new();
  var input=T("Terraria.GameInput.PlayerInput");foreach(var v in new[]{("_originalScreenWidth",width),("_originalScreenHeight",height),("_originalMouseX",mx),("_originalMouseY",my)})S(input,v.Item1,v.Item2);
  S(instance,"_mouseTextCache",RuntimeHelpers.GetUninitializedObject(F(main,"_mouseTextCache").FieldType));
  var before=State();C(instance,"DrawInterface_Resources_ClearBuffs");C(instance,inventory?"ProbeInventoryBuffs":"DrawInterface_Resources_Buffs");
  var cache=G(instance,"_mouseTextCache");if((bool)G(cache,"isValid"))C(instance,"MouseTextInner",cache);
  return new{inventory,equipPage,mx,my,right,release,width,height,mapStyle,mapOffset,honeyWet,thickMouse,holdingItem,color,manaHeat=U(manaHeat),before,after=State(),sprites=Sprites(),texts,events};
 }
 static List<object> CandleCases(){
  var result=new List<object>();
  void Case(string name,int[] types,int[] times,Func<List<object>> run){
   Array.Clear((int[])G(player,"buffType"));Array.Clear((int[])G(player,"buffTime"));
   for(int i=0;i<types.Length;i++){((int[])G(player,"buffType"))[i]=types[i];((int[])G(player,"buffTime"))[i]=times[i];}
   Array.Fill((float[])G(main,"buffAlpha"),0.4f);var initial=State();var rows=run();result.Add(new{name,initial,rows});
  }
  foreach(int id in new[]{86,157,350}){
   Case("candle-hover-"+id,new[]{id},new[]{1},()=>Enumerable.Range(0,30).Select(t=>Frame(t>=18,t<3?0:t<18?45:1045,t<3?0:t<18?90:435)).ToList());
   foreach(int time in new[]{0,1,2,3,59,60,61,119,120,3600})
    Case("candle-time-"+id+"-"+time,new[]{id},new[]{time},()=>new(){Frame(false,0,0),Frame(false,45,90),Frame(true,1045,435)});
   Case("candle-cancel-"+id,new[]{id,396,2,23,24,48},new[]{1,120,240,300,420,1800},()=>new(){Frame(false,45,90,true,release:false),Frame(false,45,90,true),Frame(false,45,90),Frame(true,1045,435,true)});
  }
  Case("candle-three-mixed",new[]{86,157,350,396,23,2,24,48},new[]{1,1,1,120,300,420,600,1800},()=>new(){Frame(false,45,90,true),Frame(false,83,90,true),Frame(false,121,90,true),Frame(true,1045,435,true),Frame(true,1083,435,true)});
  var full=Enumerable.Range(0,44).Select(i=>new[]{86,157,350,396,2,23,24,48}[i%8]).ToArray();var timers=Enumerable.Range(0,44).Select(i=>i%3==0?1:240).ToArray();
  foreach(int width in new[]{800,1120,1920})foreach(int height in new[]{600,704,1080})
   Case("candle-full-"+width+"-"+height,full,timers,()=>new(){Frame(false,45,90,true,width:width,height:height),Frame(true,width-75,435,true,width:width,height:height),Frame(false,0,0,width:width,height:height)});
  var last=new int[44];var lastTimes=new int[44];last[43]=86;lastTimes[43]=1;
  Case("candle-last-only",last,lastTimes,()=>new(){Frame(false,45,90,true),Frame(true,1045,435,true)});
  Case("candle-hidden-page",new[]{86,157,350},new[]{1,1,1},()=>new(){Frame(true,1045,435,equipPage:0),Frame(true,1045,435,equipPage:1),Frame(true,1045,435)});
  return result;
 }
 static List<object> Mana396Cases(){
  var result=new List<object>();
  void Case(string name,int[] types,int[] times,Func<List<object>> run){
   Array.Clear((int[])G(player,"buffType"));Array.Clear((int[])G(player,"buffTime"));
   for(int i=0;i<types.Length;i++){((int[])G(player,"buffType"))[i]=types[i];((int[])G(player,"buffTime"))[i]=times[i];}
   Array.Fill((float[])G(main,"buffAlpha"),0.4f);var initial=State();var rows=run();result.Add(new{name,initial,rows});
  }
  Case("mana396-hover",new[]{396},new[]{120},()=>Enumerable.Range(0,30).Select(t=>Frame(t>=18,t<3?0:t<18?45:1045,t<3?0:t<18?90:435,manaHeat:1.2f)).ToList());
  foreach(int time in new[]{0,1,2,3,59,60,61,119,120,121,3599,3600})
   Case("mana396-time-"+time,new[]{396},new[]{time},()=>new(){Frame(false,0,0,manaHeat:1.2f),Frame(false,45,90,manaHeat:1.2f),Frame(true,1045,435,manaHeat:1.2f)});
  var heats=new[]{0f,0.5f,1f,MathF.BitIncrement(1f),1.001f,1.01f,1.1f,MathF.BitDecrement(1.15f),1.15f,MathF.BitIncrement(1.15f),MathF.BitDecrement(1.2f),1.2f,MathF.BitIncrement(1.2f),1.5f,2f};
  Case("mana396-changing-heat",new[]{396,2,23,24,48},new[]{120,240,300,420,1800},()=>heats.SelectMany(h=>new[]{Frame(false,45,90,manaHeat:h),Frame(true,1045,435,manaHeat:h)}).ToList());
  Case("mana396-cancel-first",new[]{396,23,24,48,2},new[]{120,300,420,1800,600},()=>new(){Frame(false,45,90,true,release:false),Frame(false,45,90,true),Frame(false,45,90),Frame(true,1045,435,true)});
  Case("mana396-cancel-middle",new[]{23,396,24,48,2},new[]{300,120,420,1800,600},()=>new(){Frame(false,83,90,true),Frame(false,83,90),Frame(true,1045,435)});
  Case("mana396-cancel-inventory",new[]{396,23,24,48,2},new[]{120,300,420,1800,600},()=>new(){Frame(true,1045,435,true,release:false),Frame(true,1045,435,true),Frame(true,1045,435)});
  var last=new int[44];var lastTimes=new int[44];last[43]=396;lastTimes[43]=120;
  Case("mana396-last-only",last,lastTimes,()=>new(){Frame(false,45,90,true),Frame(false,45,90)});
  var full=Enumerable.Repeat(23,44).ToArray();full[43]=396;var times=Enumerable.Repeat(240,44).ToArray();times[43]=120;
  Case("mana396-full-last",full,times,()=>new(){Frame(false,423,240,true),Frame(false,423,240)});
  Case("mana396-page-hidden",new[]{396},new[]{120},()=>new(){Frame(true,1045,435,equipPage:0),Frame(true,1045,435,equipPage:1),Frame(true,1045,435)});
  return result;
 }
 static List<object> Cases(bool supplement){
  var result=new List<object>();
  void Case(string name,int[] types,int[] times,Func<List<object>> run,float alpha=0.4f){
   Array.Clear((int[])G(player,"buffType"));Array.Clear((int[])G(player,"buffTime"));
   for(int i=0;i<types.Length;i++){((int[])G(player,"buffType"))[i]=types[i];((int[])G(player,"buffTime"))[i]=times[i];}
   Array.Fill((float[])G(main,"buffAlpha"),alpha);var initial=State();var rows=run();result.Add(new{name,initial,rows});
  }
  if(supplement){
   var last=new int[44];var lastTimes=new int[44];last[43]=48;lastTimes[43]=1800;
   Case("last-slot-only",last,lastTimes,()=>new(){Frame(false,45,90,true),Frame(false,45,90)});
   var fullLast=Enumerable.Repeat(23,44).ToArray();fullLast[43]=48;var fullTimes=Enumerable.Repeat(240,44).ToArray();
   Case("full-last-slot",fullLast,fullTimes,()=>new(){Frame(false,413,227,true),Frame(false,413,227)});
   return result;
  }
  Case("empty",Array.Empty<int>(),Array.Empty<int>(),()=>new(){Frame(false,40,80),Frame(true,40,80),Frame(true,40,80,equipPage:0)});
  foreach(int id in new[]{2,23,24,48}){
   Case("hover-"+id,new[]{id},new[]{240},()=>Enumerable.Range(0,24).Select(t=>Frame(t>=14, t<4?0:t<14?45:1045, t<4?0:t<14?90:435)).ToList());
   foreach(int time in new[]{0,1,2,3,59,60,61,119,3599,3600,3659,216000,5184000})
    Case("time-"+id+"-"+time,new[]{id},new[]{time},()=>new(){Frame(false,0,0),Frame(false,45,90)});
   Case("cancel-"+id,new[]{id,23,24,48,2},new[]{240,300,420,1800,600},()=>new(){Frame(false,45,90,true),Frame(false,45,90,true,release:false),Frame(false,45,90),Frame(true,1045,435,true),Frame(true,1045,435,true,release:false)});
  }
  var full=Enumerable.Range(0,44).Select(i=>new[]{2,23,24,48}[i%4]).ToArray();var durations=Enumerable.Range(0,44).Select(i=>60*(i+1)).ToArray();
  foreach(int width in new[]{800,1120,1920})foreach(int height in new[]{600,630,631,680,681,704,730,731,1080})foreach(int map in new[]{0,1})
   Case("layout-"+width+"-"+height+"-"+map,full,durations,()=>new(){Frame(false,0,0,width:width,height:height,mapStyle:map),Frame(true,width-75,435,width:width,height:height,mapStyle:map),Frame(true,0,0,equipPage:0,width:width,height:height,mapStyle:map)});
  Case("edges",new[]{23,24,48},new[]{240,300,420},()=>new(){Frame(false,32,90),Frame(false,33,90),Frame(false,63,90),Frame(false,64,90),Frame(false,45,76),Frame(false,45,77),Frame(false,45,107),Frame(false,45,108)});
  Case("last-retained",full,durations,()=>new(){Frame(false,45,90,true),Frame(false,45,90),Frame(false,45,90,true),Frame(true,1045,435,true)});
  Case("honey-contact",new[]{48,23,24},new[]{1800,3,2},()=>new(){Frame(false,45,90,honeyWet:true),Frame(false,45,90,honeyWet:false)});
  Case("cursor-style",new[]{48},new[]{1800},()=>new(){Frame(false,45,90,thickMouse:false),Frame(false,45,90,holdingItem:true),Frame(true,1045,435,color:160),Frame(true,1045,435,mapOffset:260)});
  Case("slot-holes",new[]{0,23,0,24,0,48,0,2},new[]{0,240,0,1800,0,600,0,900},()=>new(){Frame(false,45,90),Frame(true,1045,435)});
  foreach(float alpha in new[]{0f,0.35f,0.4f,0.65f,0.95f,1f})
   Case("alpha-"+alpha,new[]{23},new[]{240},()=>new(){Frame(false,45,90),Frame(false,0,0),Frame(true,0,0)},alpha);
  return result;
 }
 [MethodImpl(MethodImplOptions.NoInlining)]static void Run(string[] args){
  Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"save"));S(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));
  main=T("Terraria.Main");instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,"Initialize_TileAndNPCData1");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(main,"screenPosition",Vector2.Zero);S(main,"_uiScaleUsed",1f);S(main,"mouseTextColor",(byte)255);S(main,"mH",0);S(main,"mapStyle",0);S(main,"inventoryScale",0.85f);S(instance,"mouseNPCType",-1);S(main,"mouseItem",N(T("Terraria.Item")));S(main,"HoverItem",N(T("Terraria.Item")));
  player=N(T("Terraria.Player"));S(player,"whoAmI",0);S(player,"active",true);((Array)G(main,"player")).SetValue(player,0);
  var language=T("Terraria.Localization.LanguageManager");C(G(language,"Instance"),"SetLanguage",1);C(T("Terraria.Lang"),"InitializeLegacyLocalization");C(T("Terraria.Initializers.UILinksInitializer"),"Load");Assets();Batch();
  Array.Fill((float[])G(main,"buffAlpha"),0.4f);((int[])G(player,"buffType"))[0]=23;((int[])G(player,"buffTime"))[0]=240;
  var result=args.Length>2&&args[2]=="keys"?new List<object>():args.Length>2&&args[2]=="candles"?CandleCases():args.Length>2&&args[2]=="mana396"?Mana396Cases():Cases(args.Length>2&&args[2]=="supplement");
  var durations=new[]{0,1,2,3,59,60,61,119,3599,3600,3659,216000,5184000}.Select(t=>new{ticks=t,text=(string)C(T("Terraria.Lang"),"LocalizedDuration",new TimeSpan(0,0,t/60),true,false)}).ToArray();
  var metadata=new[]{2,23,24,48,86,157,350,396}.Select(id=>new{id,name=(string)C(T("Terraria.Lang"),"GetBuffName",id),description=(string)C(T("Terraria.Lang"),"GetBuffDescription",id),debuff=((bool[])G(main,"debuff"))[id],noTime=((bool[])G(main,"buffNoTimeDisplay"))[id],hasTextHandler=((System.Collections.IDictionary)G(T("Terraria.ID.BuffID+Sets"),"BuffTextHandlers")).Contains(id)}).ToArray();
  var key396=T("Terraria.ID.BuffID").GetFields(B).Single(f=>f.IsLiteral&&f.FieldType==typeof(int)&&Convert.ToInt32(f.GetRawConstantValue())==396).Name;
  var keys=new[]{"Regeneration","Cursed","OnFire","Honey","WaterCandle","PeaceCandle","ShadowCandle",key396}.Select(key=>new{key,name=(string)C(T("Terraria.Localization.Language"),"GetTextValue","BuffName."+key),description=(string)C(T("Terraria.Localization.Language"),"GetTextValue","BuffDescription."+key)}).ToArray();
  using var stream=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(stream,new{desktopSha256=args[1],result,durations,metadata,keys});
 }
}
