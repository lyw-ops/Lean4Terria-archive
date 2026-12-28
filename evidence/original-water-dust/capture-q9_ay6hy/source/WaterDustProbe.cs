using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Native probe for the eleven dustWater() types. Everything runs the UNMODIFIED original
// Rain.Update, Dust.NewDust, Dust.UpdateDust, Dust.GetAlpha/GetColor and Main.DrawDust of a
// physical private Terraria.exe copy. Declared seams: Lighting.AddLight entry recorder, the
// recording FNA SpriteBatch (SpriteInfo kept, no GPU flush), EffectPass.Apply counter, a
// 1000x120 Images/Dust texture object without pixels, a LightMap filled with declared colours.
// Each scenario declares its initial state (seed, statics, poked objects) and a list of
// operations; after each operation the probe logs every Main.dust entry (0..6000) whose
// fields changed, the 56-entry random table and cursor, dCount, Collision.honey/shimmer,
// the returned slot (NewDust) and the FNA sprite records (DrawDust).
static class WaterDustProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,dustT,rainT,collisionT;static object[] dust;
 public static int lightCalls;public static void LightEntry(int x,int y,float r,float g,float b){lightCalls++;}
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 // ---- Dust field records -------------------------------------------------------------
 static FieldInfo fActive,fType,fPos,fVel,fFade,fNoGrav,fScale,fRot,fNoLight,fNoEmit,fFull,fColor,fAlpha,fFrame,fShader,fCustom,fFirst;
 static void Fields(){fActive=Field(dustT,"active");fType=Field(dustT,"type");fPos=Field(dustT,"position");fVel=Field(dustT,"velocity");fFade=Field(dustT,"fadeIn");fNoGrav=Field(dustT,"noGravity");fScale=Field(dustT,"scale");fRot=Field(dustT,"rotation");fNoLight=Field(dustT,"noLight");fNoEmit=Field(dustT,"noLightEmittance");fFull=Field(dustT,"fullBright");fColor=Field(dustT,"color");fAlpha=Field(dustT,"alpha");fFrame=Field(dustT,"frame");fShader=Field(dustT,"shader");fCustom=Field(dustT,"customData");fFirst=Field(dustT,"firstFrame");}
 static string Key(object d){var p=(Vector2)fPos.GetValue(d);var v=(Vector2)fVel.GetValue(d);var r=(Rectangle)fFrame.GetValue(d);
  return $"{(bool)fActive.GetValue(d)}|{(int)fType.GetValue(d)}|{U(p.X)}|{U(p.Y)}|{U(v.X)}|{U(v.Y)}|{U((float)fFade.GetValue(d))}|{(bool)fNoGrav.GetValue(d)}|{U((float)fScale.GetValue(d))}|{U((float)fRot.GetValue(d))}|{(bool)fNoLight.GetValue(d)}|{(bool)fNoEmit.GetValue(d)}|{(bool)fFull.GetValue(d)}|{((Color)fColor.GetValue(d)).PackedValue}|{(int)fAlpha.GetValue(d)}|{r.X}|{r.Y}|{r.Width}|{r.Height}|{fShader.GetValue(d)==null}|{fCustom.GetValue(d)==null}|{(bool)fFirst.GetValue(d)}";}
 static object Rec(int slot){var d=dust[slot];var p=(Vector2)fPos.GetValue(d);var v=(Vector2)fVel.GetValue(d);var r=(Rectangle)fFrame.GetValue(d);
  return new{slot,active=(bool)fActive.GetValue(d),type=(int)fType.GetValue(d),position=V(p),velocity=V(v),fadeIn=U((float)fFade.GetValue(d)),noGravity=(bool)fNoGrav.GetValue(d),scale=U((float)fScale.GetValue(d)),rotation=U((float)fRot.GetValue(d)),noLight=(bool)fNoLight.GetValue(d),noLightEmittance=(bool)fNoEmit.GetValue(d),fullBright=(bool)fFull.GetValue(d),color=((Color)fColor.GetValue(d)).PackedValue,alpha=(int)fAlpha.GetValue(d),frame=new[]{r.X,r.Y,r.Width,r.Height},shaderNull=fShader.GetValue(d)==null,customNull=fCustom.GetValue(d)==null,firstFrame=(bool)fFirst.GetValue(d)};}
 static string[] shadow=new string[6001];
 static List<object> Changed(){var list=new List<object>();for(int i=0;i<6001;i++){var k=Key(dust[i]);if(k!=shadow[i]){shadow[i]=k;list.Add(Rec(i));}}return list;}
 static object State()=>new{changed=Changed(),random=Rng(),density=U((float)G(dustT,"dCount")),honey=(bool)G(collisionT,"honey"),shimmer=(bool)G(collisionT,"shimmer"),lights=lightCalls};
 // ---- World --------------------------------------------------------------------------
 const int W=260,H=320;static Array tiles;static List<object> tileList=new();
 static object Tile(int x,int y)=>tiles.GetValue(x,y);
 static void Put(int x,int y,int type,bool half=false,int slope=0,bool actuated=false){var t=Tile(x,y);Call(t,"active",true);S(t,"type",(ushort)type);Call(t,"halfBrick",half);Call(t,"slope",(byte)slope);Call(t,"inActive",actuated);}
 static void Liquid(int x,int y,int amount,int kind){var t=Tile(x,y);S(t,"liquid",(byte)amount);Call(t,"liquidType",kind);}
 static void BuildWorld(){
  S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",100d);S(main,"rockLayer",200d);tiles=Array.CreateInstance(T("Terraria.Tile"),W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  for(int x=40;x<=220;x++)for(int y=150;y<=156;y++)Put(x,y,1);
  Put(70,150,1,half:true);Put(71,150,1,half:true);Put(75,150,1,actuated:true);Put(76,150,1,actuated:true);for(int x=80;x<=82;x++)Put(x,150,19);
  Put(86,150,1,slope:1);Liquid(86,149,255,0);Put(87,150,1,slope:2);Put(150,150,1,slope:3);Liquid(150,149,255,2);Put(151,150,1,slope:4);Liquid(151,149,180,3);
  for(int x=100;x<=119;x++){Liquid(x,140,100,0);for(int y=141;y<=149;y++)Liquid(x,y,255,0);}
  for(int x=122;x<=129;x++)for(int y=144;y<=149;y++)Liquid(x,y,y==144?200:255,2);
  for(int x=132;x<=139;x++)for(int y=144;y<=149;y++)Liquid(x,y,y==144?60:255,3);
  for(int x=142;x<=147;x++)for(int y=146;y<=149;y++)Liquid(x,y,255,1);
  for(int y=120;y<=149;y++){Put(160,y,1);Put(161,y,1);}
  for(int x=0;x<W;x++)for(int y=0;y<H;y++){var t=Tile(x,y);bool act=(bool)Call(t,"active");int liq=(byte)G(t,"liquid");if(act||liq>0)tileList.Add(new{x,y,active=act,type=(int)(ushort)G(t,"type"),actuated=(bool)Call(t,"inActive"),half=(bool)Call(t,"halfBrick"),slope=(int)(byte)Call(t,"slope"),liquid=liq,liquidType=Convert.ToInt32(Call(t,"liquidType"))});}
 }
 static object Rules(){var solid=(bool[])G(main,"tileSolid");var top=(bool[])G(main,"tileSolidTop");return new[]{0,1,19}.Select(k=>new{type=k,solid=solid[k],solidTop=top[k]}).ToArray();}
 // ---- Lighting / drawing seams -------------------------------------------------------
 static SpriteBatch batch;static Texture2D dustTexture;static Vector3[] lightColors;
 static void SetupLighting(){var engine=G(T("Terraria.Lighting"),"_activeEngine");if(engine.GetType()!=T("Terraria.Graphics.Light.LightingEngine"))throw new Exception("expected original LightingEngine");var map=G(engine,"_activeLightMap");Call(map,"SetSize",W,H);lightColors=(Vector3[])G(map,"_colors");S(engine,"_activeProcessedArea",new Rectangle(0,0,W,H));}
 static void SetLight(string mode){for(int k=0;k<lightColors.Length;k++)lightColors[k]=mode=="black"?Vector3.Zero:mode=="pattern"?new Vector3(((k*37)%100)/100f,((k*13)%101)/100f,((k*7)%103)/100f):mode=="dim"?new Vector3(.02f,.01f,0f):new Vector3(1f,.5f,.25f);}
 static uint[] LightTable(){var values=new uint[W*H];for(int x=0;x<W;x++)for(int y=0;y<H;y++)values[x*H+y]=((Color)C(T("Terraria.Lighting"),null,"GetColor",x,y)).PackedValue;return values;}
 static void SetupDraw(){
  var field=Field(T("Terraria.GameContent.TextureAssets"),"Dust");dustTexture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(dustTexture);S(dustTexture,"<Width>k__BackingField",1000);S(dustTexture,"<Height>k__BackingField",120);
  var asset=N(field.FieldType,"Images/Dust");field.FieldType.GetProperty("Value",F).SetValue(asset,dustTexture);field.FieldType.GetProperty("State",F).SetValue(asset,Enum.Parse(field.FieldType.GetProperty("State",F).PropertyType,"Loaded"));field.SetValue(null,asset);
  var mf=Field(main,"GameViewMatrix");var matrix=N(mf.FieldType,new object[]{null});mf.SetValue(null,matrix);S(matrix,"_viewport",new Viewport(0,0,1920,1080));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",Vector2.One);S(matrix,"_translation",Vector2.Zero);foreach(var name in new[]{"_zoomMatrix","_transformationMatrix","_normalizedTransformationMatrix","_effectMatrix"})S(matrix,name,Matrix.Identity);
  batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);foreach(var n in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var f=Field(typeof(SpriteBatch),n);f.SetValue(batch,Array.CreateInstance(f.FieldType.GetElementType(),16384));}S(batch,"beginCalled",false);S(main,"spriteBatch",batch);
  var effect=(Effect)RuntimeHelpers.GetUninitializedObject(typeof(Effect));GC.SuppressFinalize(effect);var pass=N(typeof(EffectPass),"declared-default-pass",null,effect,IntPtr.Zero,(uint)0);var passes=N(typeof(EffectPassCollection),pass);var technique=N(typeof(EffectTechnique),"declared-default",IntPtr.Zero,passes,null);S(effect,"INTERNAL_currentTechnique",technique);
  var pf=Field(main,"PixelShaderRef");var pixel=N(pf.FieldType,"declared-GPU-restoration-only");pf.FieldType.GetProperty("Value",F).SetValue(pixel,effect);pf.FieldType.GetProperty("State",F).SetValue(pixel,Enum.Parse(pf.FieldType.GetProperty("State",F).PropertyType,"Loaded"));pf.SetValue(null,pixel);
 }
 static object[] Sprites(){int count=(int)G(batch,"numSprites");var infos=(Array)G(batch,"spriteInfos");return Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var fields=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)U(z):v is Color c?c.PackedValue:v;});if(Convert.ToInt32(fields["textureHash"])!=dustTexture.GetHashCode())throw new Exception("unexpected texture");return (object)new{texture="Images/Dust",values=fields};}).ToArray();}
 // ---- Scenario machinery ---------------------------------------------------------------
 static List<object> ops;static string lightMode="uniform";static HashSet<string> emittedLights=new();
 static void Statics(Dictionary<string,object> s){foreach(var kv in s){switch(kv.Key){
  case "maxDustToDraw":S(main,"maxDustToDraw",Convert.ToInt32(kv.Value));break;case "dCount":S(dustT,"dCount",Convert.ToSingle(kv.Value));break;
  case "gameMenu":S(main,"gameMenu",(bool)kv.Value);break;case "gamePaused":S(main,"gamePaused",(bool)kv.Value);break;case "netMode":S(main,"netMode",Convert.ToInt32(kv.Value));break;
  case "generating":S(T("Terraria.WorldGen"),"isGeneratingOrLoadingWorld",(bool)kv.Value);break;case "childSafetyDisabled":S(T("Terraria.GameContent.ChildSafety"),"Disabled",(bool)kv.Value);break;
  case "gfxQuality":S(main,"gfxQuality",Convert.ToSingle(kv.Value));break;case "waterStyle":S(main,"waterStyle",Convert.ToInt32(kv.Value));break;case "remixWorld":S(main,"remixWorld",(bool)kv.Value);break;
  case "screenX":S(main,"screenPosition",new Vector2(Convert.ToSingle(kv.Value),((Vector2)G(main,"screenPosition")).Y));break;case "screenY":S(main,"screenPosition",new Vector2(((Vector2)G(main,"screenPosition")).X,Convert.ToSingle(kv.Value)));break;
  case "screenWidth":S(main,"screenWidth",Convert.ToInt32(kv.Value));break;case "screenHeight":S(main,"screenHeight",Convert.ToInt32(kv.Value));break;
  case "light":lightMode=(string)kv.Value;SetLight(lightMode);break;default:throw new Exception("unknown static "+kv.Key);}}}
 static Dictionary<string,object> D(params (string,object)[] p)=>p.ToDictionary(x=>x.Item1,x=>x.Item2);
 static void Op(string kind,object input,object result){ops.Add(new{kind,input,result});}
 static void SetStatics(params (string,object)[] p){var d=D(p);Statics(d);bool fresh=d.ContainsKey("light")&&emittedLights.Add(lightMode);Op("statics",d.ToDictionary(k=>k.Key,k=>k.Value is float f?(object)U(f):k.Value),new{state=State(),lightTable=fresh?LightTable():null});}
 static int NewDust(Vector2 pos,int w,int h,int type,float sx=0,float sy=0,int alpha=0,Color color=default,float scale=1){int slot=(int)C(dustT,null,"NewDust",pos,w,h,type,sx,sy,alpha,color,scale);Op("newDust",new{position=V(pos),width=w,height=h,type,speed=new[]{U(sx),U(sy)},alpha,color=color.PackedValue,scale=U(scale)},new{slot,state=State()});return slot;}
 static void Rain(Vector2 pos,Vector2 vel,float scale=1,float rot=0,int alpha=0,int type=0){var r=N(rainT);S(r,"position",pos);S(r,"velocity",vel);S(r,"scale",scale);S(r,"rotation",rot);S(r,"alpha",alpha);S(r,"type",(byte)type);S(r,"active",true);
  C(rainT,r,"Update");Op("rain",new{position=V(pos),velocity=V(vel),scale=U(scale),rotation=U(rot),alpha,type},new{drop=new{position=V((Vector2)G(r,"position")),velocity=V((Vector2)G(r,"velocity")),active=(bool)G(r,"active")},state=State()});}
 static void Update(){C(dustT,null,"UpdateDust");Op("update",null,new{state=State()});}
 static void Draw(){S(batch,"numSprites",0);int gpu=(int)G(typeof(EffectPass),"ProbeGpuApplyCalls");C(main,G(main,"instance"),"DrawDust");Op("draw",null,new{sprites=Sprites(),gpuRestoreCalls=(int)G(typeof(EffectPass),"ProbeGpuApplyCalls")-gpu,state=State()});}
 static void Poke(int slot,Action<object> set){var d=dust[slot];set(d);Op("poke",Rec(slot),new{state=State()});}
 static void Colors(){var list=new List<object>();foreach(int i in Enumerable.Range(0,6000).Where(i=>(bool)fActive.GetValue(dust[i])))foreach(var light in new[]{Color.White,new Color(96,128,192,255),new Color(17,201,40,123),new Color(0,0,0,0)}){var d=dust[i];var a=(Color)Call(d,"GetAlpha",light);list.Add(new{slot=i,light=light.PackedValue,alpha=a.PackedValue,overlay=((Color)Call(d,"GetColor",a)).PackedValue});}Op("colors",null,new{colors=list,state=State()});}
 static object Scenario(string name,int seed,Action body){
  var arr=(Array)G(main,"dust");for(int i=0;i<arr.Length;i++){var d=N(dustT);S(d,"dustIndex",i);arr.SetValue(d,i);}dust=Enumerable.Range(0,arr.Length).Select(i=>arr.GetValue(i)).ToArray();
  for(int i=0;i<6001;i++)shadow[i]=Key(dust[i]);var fresh=Rec(0);bool uniform=Enumerable.Range(0,6001).All(i=>shadow[i]==shadow[0]);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(collisionT,"honey",false);S(collisionT,"shimmer",false);lightCalls=0;
  var statics=D(("maxDustToDraw",6000),("dCount",0f),("gameMenu",false),("gamePaused",false),("netMode",0),("generating",false),("childSafetyDisabled",true),("gfxQuality",1f),("waterStyle",0),("remixWorld",false),("screenX",1000f),("screenY",1700f),("screenWidth",1920),("screenHeight",1080),("light","uniform"));Statics(statics);emittedLights=new HashSet<string>{"uniform"};
  ops=new List<object>();var initial=new{freshDust=fresh,allSlotsFresh=uniform,random=Rng(),statics=statics.ToDictionary(k=>k.Key,k=>k.Value is float f?(object)U(f):k.Value),density=U((float)G(dustT,"dCount")),lightTable=LightTable()};
  string failure=null;try{body();}catch(Exception e){failure=e.ToString();}
  Console.WriteLine($"scenario {name}: {ops.Count} ops"+(failure==null?"":" FAILED"));
  return JsonSerializer.SerializeToElement(new{name,seed,initial,ops,failure});
 }
 // ---- Scenarios ------------------------------------------------------------------------
 static Random fixtureRandom;
 static float FX(float lo,float hi)=>lo+(float)fixtureRandom.NextDouble()*(hi-lo);
 static void Frame(int draws=1){Update();for(int k=0;k<draws;k++)Draw();}
 static void RainLifecycle(int styleMode,int frames,int perFrame,Func<int,int,Vector2> where,Func<int,int,Vector2> vel,int draws=1,Action<int> between=null){
  for(int f=0;f<frames;f++){
   if(styleMode>=0)SetStatics(("waterStyle",styleMode==99?f%15:styleMode));
   for(int j=0;j<perFrame;j++)Rain(where(f,j),vel(f,j),FX(.8f,1.2f),FX(-.3f,.3f),j*7%256,j%3);
   between?.Invoke(f);Update();for(int k=0;k<(draws<0?(f%3==0?0:2):draws);k++)Draw();
   if(f%17==3)Colors();
  }
 }
 static List<object> All(){var list=new List<object>();int seed=7100;fixtureRandom=new Random(20261119);
  // 1. every waterStyle 0..14 over the floor and the special tiles; floor splashes, lifecycle.
  list.Add(Scenario("rain-all-styles",seed++,()=>RainLifecycle(99,70,3,(f,j)=>new Vector2(1000+(f*53+j*211)%1800,2388+j),(f,j)=>new Vector2(FX(-4,4),FX(12,15)))));
  // 2. into water / honey / shimmer / lava / sloped tiles with liquid above.
  list.Add(Scenario("rain-liquids",seed++,()=>RainLifecycle(0,80,4,(f,j)=>{int[] xs={1600,1700,1880,1960,2040,2120,2200,2300,2390,1376,2400,2416,1150,1290};return new Vector2(xs[(f*4+j)%xs.Length]+FX(0,14),j%2==0?2236+FX(0,6):2340+FX(0,40));},(f,j)=>new Vector2(FX(-2,2),FX(10,14)))));
  // 3. off-camera splashes: drops below the screen edge, births refused, the sentinel modified again and again.
  list.Add(Scenario("rain-sentinel-chain",seed++,()=>{SetStatics(("screenY",900f));RainLifecycle(5,30,4,(f,j)=>new Vector2(1500+j*90,900+1080+(j%2==0?101:700)+f),(f,j)=>new Vector2(FX(-3,3),14));}));
  // 4. gates: menu, paused, generating, server, gfxQuality 0 and .5, remix world.
  list.Add(Scenario("rain-gates",seed++,()=>{var gates=new (string,object)[][]{new[]{("gameMenu",(object)true)},new[]{("gamePaused",(object)true)},new[]{("generating",(object)true)},new[]{("netMode",(object)2)},new[]{("gfxQuality",(object)0f)},new[]{("gfxQuality",(object).5f)},new[]{("remixWorld",(object)true)},new[]{("netMode",(object)1)},new[]{("childSafetyDisabled",(object)false)}};
   foreach(var g in gates){SetStatics(g);for(int j=0;j<6;j++)Rain(new Vector2(1300+j*150,2390),new Vector2(FX(-3,3),14));Frame();SetStatics(("gameMenu",false),("gamePaused",false),("generating",false),("netMode",0),("gfxQuality",1f),("remixWorld",false),("childSafetyDisabled",true));Frame();}
   for(int f=0;f<25;f++)Frame();}));
  // 5. pressure: maxDustToDraw 20, births up to and past the budget (slots >= budget die in UpdateDust, skipped by DrawDust).
  list.Add(Scenario("pressure-cap20",seed++,()=>{SetStatics(("maxDustToDraw",20));for(int f=0;f<60;f++){for(int j=0;j<6;j++)Rain(new Vector2(1200+j*130+f,2390),new Vector2(FX(-2,2),14));if(f%5==2)for(int j=0;j<4;j++)NewDust(new Vector2(1500+j*40,2000),16,16,f%2==0?33:288,FX(-1,1),FX(-2,0));Update();for(int j=0;j<3;j++)NewDust(new Vector2(1700+j*30,2100),8,8,101);Draw();}}));
  // 6. each pressure threshold exactly: foreign type-0 dust fills the table up to a chosen first free slot.
  list.Add(Scenario("pressure-thresholds",seed++,()=>{foreach(int cap in new[]{10,37,100}){SetStatics(("maxDustToDraw",cap));
    for(int first=0;first<=cap+2;first++){for(int i=0;i<6001;i++)if((bool)fActive.GetValue(dust[i])){fActive.SetValue(dust[i],false);}Op("clearActive",null,new{state=State()});
     for(int i=0;i<first;i++){fActive.SetValue(dust[i],true);fType.SetValue(dust[i],0);fPos.SetValue(dust[i],new Vector2(1500,2000));fScale.SetValue(dust[i],1f);}Op("fillForeignActive",new{count=first,setFields=new[]{"active","type","position","scale"}},new{state=State()});
     for(int k=0;k<4;k++)NewDust(new Vector2(1400+k*13,2000),2,2,new[]{33,98,123,288}[(first+k)%4]);}
    for(int i=0;i<6001;i++)fActive.SetValue(dust[i],false);Op("clearActive",null,new{state=State()});}}));
  // 7. full table: all 6000 active (foreign), births refused without a draw, rain posts go to the sentinel.
  list.Add(Scenario("full-table",seed++,()=>{for(int i=0;i<6000;i++){fActive.SetValue(dust[i],true);fType.SetValue(dust[i],0);}Op("fillForeignActive",new{count=6000,setFields=new[]{"active","type"}},new{state=State()});
   for(int j=0;j<10;j++)NewDust(new Vector2(1500+j,2000),2,2,33);for(int j=0;j<10;j++)Rain(new Vector2(1300+j*150,2390),new Vector2(FX(-3,3),14));
   fActive.SetValue(dust[4321],false);Op("freeOne",new{slot=4321},new{state=State()});for(int j=0;j<3;j++)NewDust(new Vector2(1500+j,2000),2,2,105);}));
  // 8. direct births of all eleven types with assorted sizes, speeds, alpha, colours and scales; gravity lifecycle.
  list.Add(Scenario("direct-all-types",seed++,()=>{int[] types={33,98,99,100,101,102,103,104,105,123,288};int[] sizes={0,1,2,4,5,6,16,30};int[] alphas={-5,0,100,170,250};var colors=new[]{Color.Transparent,new Color(200,40,90,128),new Color(255,255,255,255),new Color(10,250,30,0)};float[] scales={.5f,1f,2.5f,9.95f};
   for(int f=0;f<90;f++){if(f<12)for(int k=0;k<11;k++){int n=f*11+k;NewDust(new Vector2(1100+(n*37)%1700,2000+(n*19)%300),sizes[n%8],sizes[(n/8)%8],types[k],FX(-3,3),FX(-4,1),alphas[n%5],colors[n%4],scales[n%4]);}Frame(f%4==1?2:1);if(f%10==0)Colors();}}));
  // 9. declared objects that reach every data branch of the water block and the tail.
  list.Add(Scenario("poked-branches",seed++,()=>{int slot=0;
   void P(int type,Vector2 pos,Vector2 vel,float scale,int alpha,bool noGrav,float fade=0,float rot=0,bool full=false,Color color=default){int s=slot++;Poke(s,d=>{fActive.SetValue(d,true);fType.SetValue(d,type);fPos.SetValue(d,pos);fVel.SetValue(d,vel);fScale.SetValue(d,scale);fAlpha.SetValue(d,alpha);fNoGrav.SetValue(d,noGrav);fFade.SetValue(d,fade);fRot.SetValue(d,rot);fFull.SetValue(d,full);fColor.SetValue(d,color);var t=type;var fx=10*t;var fy=0;while(t>=100){t-=100;fx-=1000;fy+=30;}fFrame.SetValue(d,new Rectangle(fx,fy,8,8));fFirst.SetValue(d,true);});}
   P(33,new Vector2(1408,2399),Vector2.Zero,1f,170,false);P(98,new Vector2(1500,2000),Vector2.Zero,1f,170,false);P(99,new Vector2(1500,2010),new Vector2(0,-1),.6f,38,true);
   P(100,new Vector2(1610,2250),new Vector2(.5f,.3f),1f,170,false);P(101,new Vector2(1990,2350),new Vector2(-.5f,0),1f,38,true);P(102,new Vector2(2140,2350),new Vector2(.2f,.1f),.9f,38,true);
   P(103,new Vector2(1500,2020),new Vector2(1,0),1f,250,false);P(104,new Vector2(1500,2030),new Vector2(1,0),10.5f,170,false);P(105,new Vector2(1500,2040),new Vector2(.3f,6),1f,170,false);
   P(123,new Vector2(1500,2050),new Vector2(-.7f,-2),.6f,38,true);P(288,new Vector2(1500,2060),new Vector2(0,0),.6f,38,true);P(33,new Vector2(1500,2070),new Vector2(.1f,0),.4f,0,false,fade:.5f);
   P(33,new Vector2(1500,2080),new Vector2(.1f,0),1f,0,false,fade:150f);P(98,new Vector2(1500,2090),new Vector2(.1f,0),1f,0,true,fade:-1f);P(123,new Vector2(1500,2100),new Vector2(.1f,0),.4f,0,true,fade:.2f);
   P(288,new Vector2(1500,2110),new Vector2(.1f,0),1f,0,false,full:true,color:new Color(50,60,70,80));P(105,new Vector2(1500,2120),new Vector2(.1f,0),1f,300,false);P(33,new Vector2(1500,2779),new Vector2(0,1.5f),1f,0,false);
   P(33,new Vector2(1240,2397),new Vector2(0,1f),1f,170,false);P(33,new Vector2(1312,2399),new Vector2(0,1f),1f,170,false);P(33,new Vector2(1281,2398),new Vector2(0,.5f),1f,170,false);P(98,new Vector2(1378,2235),Vector2.Zero,1f,0,true);
   P(103,new Vector2(2405,2385),Vector2.Zero,1f,0,true);P(103,new Vector2(2418,2385),Vector2.Zero,1f,0,true);P(123,new Vector2(2565,2390),Vector2.Zero,1f,0,true,color:new Color(255,0,0,255));
   P(288,new Vector2(1500,2140),new Vector2(-0f,0),1f,0,true);P(101,new Vector2(1500,2150),new Vector2(float.Epsilon,0),1f,0,false);P(33,new Vector2(1500,2160),new Vector2(-.0001f,0),1f,253,true);
   Colors();for(int f=0;f<60;f++){Frame();if(f%9==0)Colors();}}));
  // 10. dCount fixtures: the running counter hits 0.5 exactly (only that equality is reachable from Single values).
  foreach(float d0 in new[]{-0.5f,-1.5f,-0.4f,0.25f,-2.5f})list.Add(Scenario($"dcount-{U(d0)}",seed++,()=>{for(int j=0;j<5;j++)NewDust(new Vector2(1500+j*20,2000),2,2,j%2==0?33:288);for(int j=0;j<4;j++)Rain(new Vector2(1300+j*150,2390),new Vector2(FX(-3,3),14));
   for(int f=0;f<25;f++){SetStatics(("dCount",d0));Frame();}}));
  // 11. mixed cohorts: foreign type-0 births interleaved with water births and splashes.
  list.Add(Scenario("mixed-foreign",seed++,()=>{for(int f=0;f<80;f++){if(f<40){NewDust(new Vector2(1500+f*7,2000),16,16,0);Rain(new Vector2(1200+(f*97)%1500,2390),new Vector2(FX(-3,3),14));NewDust(new Vector2(1550+f*5,2050),4,4,f%2==0?33:102,FX(-1,1),FX(-2,0));if(f%3==0)NewDust(new Vector2(1600,2100),16,16,0,0,0,40,new Color(30,40,50,60));}Frame(f%5==4?2:1);}}));
  // 12. draw-only variations: camera moved between update and draw, 0 / 2 draws, black / dim / pattern light, tinted dust.
  list.Add(Scenario("draw-edges",seed++,()=>{for(int j=0;j<30;j++)NewDust(new Vector2(1100+j*60,1800+j*25),8,8,new[]{33,288,123,104}[j%4],FX(-1,1),FX(-3,-1),j%3==0?60:0,j%2==0?new Color(120,200,255,200):Color.Transparent);
   (float,float)[] cams={(1000,1700),(-650,1700),(2560,1700),(1000,500),(1000,3200),(4000,1700),(1000,1700)};string[] lights={"uniform","pattern","dim","black","uniform","pattern","uniform"};
   for(int f=0;f<56;f++){SetStatics(("screenX",1000f),("screenY",1700f));Update();var c=cams[(f/8)%cams.Length];SetStatics(("screenX",c.Item1+(f%8)*3.25f),("screenY",c.Item2+(f%8)*2.5f),("light",lights[(f/8)%lights.Length]));for(int k=0;k<(f%4==3?0:f%4==2?2:1);k++)Draw();if(f%7==0)Colors();}}));
  // 13. server-side UpdateDust (netMode 2 returns before touching anything) and a short screen.
  list.Add(Scenario("server-and-short-screen",seed++,()=>{for(int j=0;j<10;j++)NewDust(new Vector2(1300+j*50,2000),8,8,j%2==0?98:123,0,FX(1,3));SetStatics(("netMode",2));Frame();Frame();NewDust(new Vector2(1500,2000),8,8,33);SetStatics(("netMode",0),("screenHeight",400));for(int f=0;f<40;f++)Frame();}));
  // 14. long splash storm with every style, wind both ways, births and deaths reusing slots.
  list.Add(Scenario("storm-reuse",seed++,()=>RainLifecycle(99,200,5,(f,j)=>new Vector2(1000+(f*71+j*389)%1900,j%3==0?2236+FX(0,4):2388+FX(0,3)),(f,j)=>new Vector2(f<100?FX(1,6):FX(-6,-1),FX(11,16)),draws:-1)));
  // 15. direct NewDust under every gate, and off-camera requests (no Rain.Update in between).
  list.Add(Scenario("gates-direct",seed++,()=>{var gates=new (string,object)[][]{new[]{("gameMenu",(object)true)},new[]{("gamePaused",(object)true)},new[]{("generating",(object)true)},new[]{("netMode",(object)2)},new[]{("netMode",(object)1)},new[]{("childSafetyDisabled",(object)false)}};
   foreach(var g in gates){SetStatics(g);foreach(int t in new[]{33,104,123,288})NewDust(new Vector2(1500+t,2000),6,6,t,1,-1,0,default,1);SetStatics(("gameMenu",false),("gamePaused",false),("generating",false),("netMode",0),("childSafetyDisabled",true));}
   foreach(var pos in new[]{new Vector2(1000-410,2000),new Vector2(1000-409,2000),new Vector2(2920+399,2000),new Vector2(2920+400,2000),new Vector2(1500,1700-410),new Vector2(1500,1700-409),new Vector2(1500,2780+399),new Vector2(1500,2780+400),new Vector2(-30000,2000)})NewDust(pos,2,2,98);
   for(int f=0;f<20;f++)Frame();}));
  // 16. opaque-black removal: alpha <= 0 under a black light map, drawn before and after updates.
  list.Add(Scenario("black-light",seed++,()=>{SetStatics(("light","black"));int[] alphas={0,-40,-300,1,170};int n=0;foreach(int t in new[]{123,288,33,98,123,288})foreach(int a in alphas)NewDust(new Vector2(1300+(n++)*23,2000),8,8,t,FX(-1,1),FX(-2,0),a,n%3==0?new Color(90,20,200,255):default,1);
   Draw();Draw();for(int f=0;f<40;f++){Update();if(f==20)SetStatics(("light","dim"));Draw();}}));
  // 17. births while dCount != 0: the low-pressure reset and the widened/narrowed creation rectangle.
  list.Add(Scenario("dcount-birth",seed++,()=>{foreach(float d0 in new[]{0.7f,-0.5f,0.5f,0.9f}){SetStatics(("dCount",d0));foreach(var pos in new[]{new Vector2(1000-500,2000),new Vector2(1000-300,2000),new Vector2(1000-30,2000),new Vector2(1500,2000)})NewDust(pos,2,2,33);
   SetStatics(("dCount",d0),("maxDustToDraw",8));for(int j=0;j<10;j++)NewDust(new Vector2(1500+j,2000),2,2,123);SetStatics(("maxDustToDraw",6000));Update();}}));
  // 18. fractional dCount with foreign dust BELOW water dust (running counter shared by all cohorts).
  list.Add(Scenario("dcount-foreign",seed++,()=>{NewDust(new Vector2(1500,2000),16,16,0);NewDust(new Vector2(1500,2010),16,16,0);for(int j=0;j<4;j++)NewDust(new Vector2(1520+j*20,2000),2,2,j%2==0?33:288);
   for(int f=0;f<20;f++){SetStatics(("dCount",f%2==0?-2.5f:-3.5f));Frame();}}));
  // 19. a water record left inactive, its slot reused by foreign dust, then new water births and passes.
  list.Add(Scenario("stale-reuse",seed++,()=>{for(int j=0;j<5;j++)NewDust(new Vector2(1500+j*10,2000),2,2,j%2==0?98:123,0,0,0,default,0.12f);for(int f=0;f<3;f++)Frame();
   for(int j=0;j<5;j++)NewDust(new Vector2(1600+j*10,2000),16,16,0);for(int j=0;j<4;j++)NewDust(new Vector2(1700+j*10,2000),2,2,33);for(int f=0;f<30;f++)Frame();}));
  // 20. exact draw-rectangle boundaries at the default camera (x0 = 0, y0 = 650, w = 3920, h = 3180).
  list.Add(Scenario("draw-boundaries",seed++,()=>{int slot=0;foreach(var pos in new[]{new Vector2(-4,2000),new Vector2(-3,2000),new Vector2(3919,2000),new Vector2(3920,2000),new Vector2(1500,646),new Vector2(1500,647),new Vector2(1500,3829),new Vector2(1500,3830),new Vector2(-3.5f,2000),new Vector2(3919.9f,2000)}){int s=slot++;Poke(s,d=>{fActive.SetValue(d,true);fType.SetValue(d,33);fPos.SetValue(d,pos);fVel.SetValue(d,Vector2.Zero);fScale.SetValue(d,1f);fAlpha.SetValue(d,0);fNoGrav.SetValue(d,true);fFrame.SetValue(d,new Rectangle(330,0,8,8));fFirst.SetValue(d,true);});}
   Draw();SetStatics(("screenX",3.5f),("screenY",653.5f));Draw();}));
  // 21. vx == 0 over actuated / half / platform tiles and boxes inside sloped tiles under liquid.
  list.Add(Scenario("poked-collision",seed++,()=>{int slot=0;
   void P(Vector2 pos,Vector2 vel,bool noGrav){int s=slot++;Poke(s,d=>{fActive.SetValue(d,true);fType.SetValue(d,98);fPos.SetValue(d,pos);fVel.SetValue(d,vel);fScale.SetValue(d,1f);fAlpha.SetValue(d,0);fNoGrav.SetValue(d,noGrav);fFrame.SetValue(d,new Rectangle(980,0,8,8));fFirst.SetValue(d,true);});}
   foreach(float y in new[]{2398f,2401f,2404f,2405f,2409f})foreach(float x in new[]{1205f,1221f,1125f,1141f,1285f,1250f})P(new Vector2(x,y),new Vector2(0,0.5f),false);
   foreach(float x in new[]{1378f,1386f,2402f,2410f,2418f,2426f})foreach(float y in new[]{2398f,2400f,2403f,2410f})P(new Vector2(x,y),new Vector2(0.1f,0),true);
   for(int f=0;f<4;f++)Frame();}));
  return list;}
 static object[] AlphaMatrix(){var list=new List<object>();foreach(int type in new[]{33,98,99,100,101,102,103,104,105,123,288})foreach(int alpha in new[]{-4,0,1,38,170,200,255,256,300})foreach(bool full in new[]{false,true})foreach(var light in new[]{Color.White,new Color(96,128,192,255),new Color(17,201,40,123),new Color(0,0,0,255)})foreach(var own in new[]{Color.Transparent,new Color(200,40,90,128),new Color(255,255,255,255)}){
  var d=N(dustT);S(d,"type",type);S(d,"alpha",alpha);S(d,"color",own);S(d,"fullBright",full);var a=(Color)Call(d,"GetAlpha",light);list.Add(new{type,alpha,fullBright=full,light=light.PackedValue,color=own.PackedValue,result=a.PackedValue,overlay=((Color)Call(d,"GetColor",a)).PackedValue,visualScale=U((float)Call(d,"GetVisualScale")),visualRotation=U((float)Call(d,"GetVisualRotation"))});
 }return list.ToArray();}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");dustT=T("Terraria.Dust");rainT=T("Terraria.Rain");collisionT=T("Terraria.Collision");Fields();S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"gamePaused",false);
  BuildWorld();var player=N(T("Terraria.Player"));S(player,"active",true);S(player,"position",new Vector2(1900,2300));((Array)G(main,"player")).SetValue(player,0);SetupDraw();SetupLighting();
  var safe=new[]{33,98,99,100,101,102,103,104,105,123,288}.Select(t=>new{type=t,dangerous=(bool)C(T("Terraria.GameContent.ChildSafety"),null,"DangerousDust",t)}).ToArray();
  var noPooling=(bool)G(main,"NoPooling");var defaultDisabled=(bool)G(T("Terraria.GameContent.ChildSafety"),"Disabled");
  string mode=args.Length>2?args[2]:"all";if(mode=="meta"){File.WriteAllText(args[0],JsonSerializer.Serialize(new{safe,noPooling,defaultDisabled}));return;}
  var scenarios=All();if(mode!="all")scenarios=scenarios.Where(s=>((JsonElement)s).GetProperty("name").GetString().Contains(mode)).ToList();
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],childSafety=safe,noPooling,defaultChildSafetyDisabled=defaultDisabled,world=new{width=W,height=H,tiles=tileList,rules=Rules()},scenarios,alphaMatrix=AlphaMatrix()});Console.WriteLine("captured "+scenarios.Count+" scenarios");
 }
}
