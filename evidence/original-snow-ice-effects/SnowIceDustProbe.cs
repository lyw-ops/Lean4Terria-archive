using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
static class SnowIceDustProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;static int[] types={51,80};public static List<object> lightCalls=new();public static void LightEntry(int x,int y,float r,float g,float b){lightCalls.Add(new{x,y,rgb=new[]{U(r),U(g),U(b)}});}
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static object Particle(object d)=>new{slot=(int)G(d,"dustIndex"),type=(int)G(d,"type"),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),scale=U((float)G(d,"scale")),rotation=U((float)G(d,"rotation")),alpha=(int)G(d,"alpha"),color=((Color)G(d,"color")).PackedValue,fadeIn=U((float)G(d,"fadeIn")),noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),noLightEmittance=(bool)G(d,"noLightEmittance"),firstFrame=(bool)G(d,"firstFrame"),customNull=G(d,"customData")==null,shaderNull=G(d,"shader")==null,frame=new[]{((Rectangle)G(d,"frame")).X,((Rectangle)G(d,"frame")).Y,((Rectangle)G(d,"frame")).Width,((Rectangle)G(d,"frame")).Height}};
 static object Particles(){var a=(Array)G(main,"dust");return Enumerable.Range(0,6000).Where(k=>(bool)G(a.GetValue(k),"active")).Select(k=>Particle(a.GetValue(k))).ToArray();}
 static object Snapshot()=>new{particles=Particles(),density=U((float)G(T("Terraria.Dust"),"dCount")),random=Rng()};
 static void Clear(){var a=(Array)G(main,"dust");for(int i=0;i<a.Length;i++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",i);a.SetValue(d,i);}S(T("Terraria.Dust"),"dCount",0f);}
 static object Scenario(string name,int seed,int[] kinds,int frames=150,bool noGravity=false,int cap=6000,int height=1080,float wind=0,bool floor=false,bool moving=false,float scale=1,int draws=1,bool black=false,int alpha=0,bool tinted=false,bool farCamera=false,bool blackAfter=false,float drawCamX=float.NaN,float drawCamY=float.NaN,bool pattern=false,bool late=false){
  Clear();S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"maxDustToDraw",cap);S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",height);S(main,"windSpeedCurrent",wind);S(main,"windSpeedTarget",wind);
  var tiles=(Array)G(main,"tile");for(int x=45;x<62;x++){var tile=tiles.GetValue(x,102);Call(tile,"active",floor);S(tile,"type",(ushort)1);}
  var initial=Snapshot();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   var camera=new Vector2(farCamera&&tick>=30?4000:(moving&&tick>=60?150.5f:0),900);S(main,"screenPosition",camera);if(pattern)SetPattern();else SetLight(black||blackAfter&&tick>=30);
   lightCalls=new();var before=Snapshot();var requests=new List<object>();
   if(tick==0 || kinds.Length>1&&tick%35==0){foreach(int type in kinds){
    int count=cap<30?3:2;for(int j=0;j<count;j++){
     var pos=new Vector2(800+type*3,1588+j*3);var own=tinted?new Color(200,40,90,128):Color.Transparent;var beforeRng=Rng();var slot=(int)C(T("Terraria.Dust"),null,"NewDust",pos,16,16,type,0f,0f,alpha,own,scale);var d=((Array)G(main,"dust")).GetValue(slot);if(slot<6000&&noGravity)S(d,"noGravity",true);
     requests.Add(new{type,position=V(pos),width=16,height=16,alpha,color=own.PackedValue,scale=U(scale),speed=V(Vector2.Zero),noGravity,beforeRandom=beforeRng,slot,born=slot<6000?Particle(d):null,afterRandom=Rng()});
    }
   }}
   var afterBirth=Snapshot();C(T("Terraria.Dust"),null,"UpdateDust");var after=Snapshot();
   var lateRequests=new List<object>();if(late&&tick%10==5){for(int j=0;j<6;j++){int type=kinds[j%kinds.Length];var pos=new Vector2(800+type*3,1588+j*3);var beforeRng=Rng();var slot=(int)C(T("Terraria.Dust"),null,"NewDust",pos,16,16,type,0f,0f,alpha,Color.Transparent,scale);
     lateRequests.Add(new{type,position=V(pos),width=16,height=16,alpha,color=Color.Transparent.PackedValue,scale=U(scale),speed=V(Vector2.Zero),noGravity=false,beforeRandom=beforeRng,slot,born=slot<6000?Particle(((Array)G(main,"dust")).GetValue(slot)):null,afterRandom=Rng()});}}
   var afterLate=Snapshot();var drawCamera=float.IsNaN(drawCamX)||tick<2?camera:new Vector2(drawCamX,drawCamY);S(main,"screenPosition",drawCamera);
   var drawRows=new List<object>();for(int copy=0;copy<(draws<0?(tick%3==0?0:2):draws);copy++)drawRows.Add(Draw());var afterDraw=Snapshot();
   var colors=new List<object>();foreach(var d in (Array)G(main,"dust"))if((bool)G(d,"active"))foreach(var light in new[]{Color.White,new Color(96,128,192,255),new Color(17,201,40,123)})colors.Add(new{slot=(int)G(d,"dustIndex"),light=light.PackedValue,alpha=((Color)Call(d,"GetAlpha",light)).PackedValue,overlay=((Color)Call(d,"GetColor",(Color)Call(d,"GetAlpha",light))).PackedValue});
   rows.Add(JsonSerializer.SerializeToElement(new{tick,lights=lightCalls.ToArray(),lateRequests,afterLate,drawCamera=V(drawCamera),camera=V(camera),before,requests,afterBirth,after,draws=drawRows,afterDraw,colors,light=((Color)C(T("Terraria.Lighting"),null,"GetColor",50,100)).PackedValue}));
  }
  return new{name,seed,kinds,frames,noGravity,cap,height,wind=U(wind),floor,moving,scale=U(scale),draws,black,alpha,tinted,farCamera,blackAfter,late,lightTable=pattern?LightTable():null,initial,rows};
 }
 static object KillScenario(string name,int seed,(int tick,int id,int x,int y,bool fail,int paint)[] steps,int frames,int cap=6000,int draws=1,bool paused=false){
  Clear();S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),seed));S(main,"maxDustToDraw",cap);S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);S(main,"windSpeedCurrent",0f);S(main,"windSpeedTarget",0f);SetLight(false);S(main,"mapEnabled",false);
  var tiles=(Array)G(main,"tile");for(int x=45;x<62;x++)Call(tiles.GetValue(x,102),"active",false);
  var initial=Snapshot();var rows=new List<object>();
  for(int tick=0;tick<frames;tick++){
   var camera=new Vector2(0,900);S(main,"screenPosition",camera);lightCalls=new();var before=Snapshot();var kills=new List<object>();
   foreach(var step in steps.Where(k=>k.tick==tick)){
    var tile=tiles.GetValue(step.x,step.y);Call(tile,"active",true);S(tile,"type",(ushort)step.id);S(tile,"frameX",(short)0);S(tile,"frameY",(short)0);Call(tile,"color",(byte)step.paint);
    S(main,"gamePaused",paused&&step.tick%2==1);var beforeRandom=Rng();string failure=null;try{C(T("Terraria.WorldGen"),null,"KillTile",step.x,step.y,step.fail,false,true);}catch(Exception e){failure=e.ToString();}
    S(main,"gamePaused",false);kills.Add(new{step.id,step.x,step.y,step.fail,step.paint,paused=paused&&step.tick%2==1,beforeRandom,afterRandom=Rng(),activeAfter=(bool)Call(tile,"active"),failure});Call(tile,"active",false);
   }
   var afterBirth=Snapshot();C(T("Terraria.Dust"),null,"UpdateDust");var after=Snapshot();var drawRows=new List<object>();for(int copy=0;copy<(draws<0?(tick%3==0?0:2):draws);copy++)drawRows.Add(Draw());var afterDraw=Snapshot();
   var colors=new List<object>();foreach(var d in (Array)G(main,"dust"))if((bool)G(d,"active"))foreach(var light in new[]{Color.White,new Color(96,128,192,255)})colors.Add(new{slot=(int)G(d,"dustIndex"),light=light.PackedValue,alpha=((Color)Call(d,"GetAlpha",light)).PackedValue,overlay=((Color)Call(d,"GetColor",(Color)Call(d,"GetAlpha",light))).PackedValue});
   rows.Add(JsonSerializer.SerializeToElement(new{tick,lights=lightCalls.ToArray(),camera=V(camera),before,requests=new object[0],kills,afterBirth,after,draws=drawRows,afterDraw,colors,light=((Color)C(T("Terraria.Lighting"),null,"GetColor",50,100)).PackedValue}));
  }
  return new{name,seed,kinds=types,frames,noGravity=false,cap,height=1080,initial,rows};
 }
 static SpriteBatch batch;static Texture2D dustTexture;
 static object lightMap;static Vector3[] lightColors;
 static void SetupLighting(){var engine=G(T("Terraria.Lighting"),"_activeEngine");if(engine.GetType()!=T("Terraria.Graphics.Light.LightingEngine"))throw new Exception("expected original LightingEngine");lightMap=G(engine,"_activeLightMap");Call(lightMap,"SetSize",600,400);lightColors=(Vector3[])G(lightMap,"_colors");S(engine,"_activeProcessedArea",new Rectangle(-200,-100,600,400));}
 static void SetPattern(){for(int k=0;k<lightColors.Length;k++)lightColors[k]=new Vector3(((k*37)%100)/100f,((k*13)%101)/100f,((k*7)%103)/100f);}
 static object LightTable(){var values=new List<uint>();for(int x=30;x<=110;x++)for(int y=80;y<=130;y++)values.Add(((Color)C(T("Terraria.Lighting"),null,"GetColor",x,y)).PackedValue);return new{x0=30,y0=80,w=81,h=51,values};}
 static void SetLight(bool black){Array.Fill(lightColors,black?Vector3.Zero:new Vector3(1f,.5f,.25f));}
 static void SetupDraw(){
  var field=Field(T("Terraria.GameContent.TextureAssets"),"Dust");dustTexture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(dustTexture);S(dustTexture,"<Width>k__BackingField",1000);S(dustTexture,"<Height>k__BackingField",120);
  var asset=N(field.FieldType,"Images/Dust");field.FieldType.GetProperty("Value",F).SetValue(asset,dustTexture);field.FieldType.GetProperty("State",F).SetValue(asset,Enum.Parse(field.FieldType.GetProperty("State",F).PropertyType,"Loaded"));field.SetValue(null,asset);
  var mf=Field(main,"GameViewMatrix");var matrix=N(mf.FieldType,new object[]{null});mf.SetValue(null,matrix);S(matrix,"_viewport",new Viewport(0,0,1920,1080));S(matrix,"_overrideSystemViewport",true);S(matrix,"_needsRebuild",false);S(matrix,"_zoom",Vector2.One);S(matrix,"_translation",Vector2.Zero);foreach(var name in new[]{"_zoomMatrix","_transformationMatrix","_normalizedTransformationMatrix","_effectMatrix"})S(matrix,name,Matrix.Identity);
  batch=(SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));GC.SuppressFinalize(batch);foreach(var n in new[]{"spriteInfos","textureInfo","sortedSpriteInfos","vertexInfo"}){var f=Field(typeof(SpriteBatch),n);f.SetValue(batch,Array.CreateInstance(f.FieldType.GetElementType(),4096));}S(batch,"beginCalled",false);S(main,"spriteBatch",batch);
  var effect=(Effect)RuntimeHelpers.GetUninitializedObject(typeof(Effect));GC.SuppressFinalize(effect);var pass=N(typeof(EffectPass),"declared-default-pass",null,effect,IntPtr.Zero,(uint)0);var passes=N(typeof(EffectPassCollection),pass);var technique=N(typeof(EffectTechnique),"declared-default",IntPtr.Zero,passes,null);S(effect,"INTERNAL_currentTechnique",technique);
  var pf=Field(main,"PixelShaderRef");var pixel=N(pf.FieldType,"declared-GPU-restoration-only");pf.FieldType.GetProperty("Value",F).SetValue(pixel,effect);pf.FieldType.GetProperty("State",F).SetValue(pixel,Enum.Parse(pf.FieldType.GetProperty("State",F).PropertyType,"Loaded"));pf.SetValue(null,pixel);
 }
 static object Draw(){
  S(batch,"numSprites",0);var before=Rng();int calls=(int)G(typeof(EffectPass),"ProbeGpuApplyCalls");C(main,G(main,"instance"),"DrawDust");int count=(int)G(batch,"numSprites");var infos=(Array)G(batch,"spriteInfos");
  var sprites=Enumerable.Range(0,count).Select(k=>{var info=infos.GetValue(k);var fields=info.GetType().GetFields(F).ToDictionary(f=>f.Name,f=>{var v=f.GetValue(info);return v is float z?(object)U(z):v is Color c?c.PackedValue:v;});if(Convert.ToInt32(fields["textureHash"])!=dustTexture.GetHashCode())throw new Exception("unexpected texture");return new{texture="Images/Dust",values=fields};}).ToArray();
  return new{sprites,beforeRandom=before,afterRandom=Rng(),gpuRestoreCalls=(int)G(typeof(EffectPass),"ProbeGpuApplyCalls")-calls,light=((Color)C(T("Terraria.Lighting"),null,"GetColor",50,100)).PackedValue,after=Snapshot()};
 }
 static object[] AlphaMatrix(){var list=new List<object>();foreach(int type in types)foreach(int alpha in new[]{-4,0,1,75,128,255,256})foreach(var light in new[]{Color.White,new Color(96,128,192,255),new Color(17,201,40,123)})foreach(var own in new[]{Color.Transparent,new Color(200,40,90,128)}){
  var d=N(T("Terraria.Dust"));S(d,"type",type);S(d,"alpha",alpha);S(d,"color",own);list.Add(new{type,alpha,light=light.PackedValue,color=own.PackedValue,result=((Color)Call(d,"GetAlpha",light)).PackedValue,overlay=((Color)Call(d,"GetColor",(Color)Call(d,"GetAlpha",light))).PackedValue});
 }return list.ToArray();}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"gamePaused",false);S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  S(main,"maxTilesX",120);S(main,"maxTilesY",260);S(main,"worldSurface",80d);S(main,"rockLayer",160d);var tiles=Array.CreateInstance(T("Terraria.Tile"),120,260);for(int x=0;x<120;x++)for(int y=0;y<260;y++)tiles.SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tiles);
  player=N(T("Terraria.Player"));S(player,"active",true);S(player,"position",new Vector2(800,1550));((Array)G(main,"player")).SetValue(player,0);
  SetupDraw();SetupLighting();SetLight(false);
  if(args.Length>2&&args[2]=="draw-test"){S(main,"screenPosition",new Vector2(0,900));S(main,"screenWidth",1920);S(main,"screenHeight",1080);Clear();C(T("Terraria.Dust"),null,"NewDust",new Vector2(800,1588),16,16,0,0f,0f,0,Color.Transparent,1f);Console.WriteLine(JsonSerializer.Serialize(Draw()));return;}
  if(args.Length>2&&args[2]=="meta"){Console.WriteLine("metadata-only");return;}
  var scenarios=new List<object>();int seed=3000;foreach(int type in types)scenarios.Add(Scenario("basic-"+type,seed++,new[]{type}));
  scenarios.Add(Scenario("mixed-reuse",seed++,types,frames:180));scenarios.Add(Scenario("mixed-low-cap",seed++,types,frames:180,cap:8));scenarios.Add(Scenario("mixed-floor",seed++,types,floor:true));scenarios.Add(Scenario("mixed-wind",seed++,types,wind:.8f));scenarios.Add(Scenario("mixed-camera",seed++,types,moving:true));scenarios.Add(Scenario("mixed-bottom",seed++,types,height:720));
  foreach(int type in types)scenarios.Add(Scenario("no-gravity-"+type,seed++,new[]{type},80,noGravity:true));
  scenarios.Add(Scenario("black-light",seed++,types,frames:100,black:true));scenarios.Add(Scenario("black-transition",seed++,types,frames:100,blackAfter:true));scenarios.Add(Scenario("far-camera",seed++,types,frames:100,farCamera:true));scenarios.Add(Scenario("multiple-draws",seed++,types,frames:100,draws:-1));scenarios.Add(Scenario("no-draws",seed++,types,frames:150,draws:0));scenarios.Add(Scenario("tinted-alpha75",seed++,types,frames:120,alpha:75,tinted:true));scenarios.Add(Scenario("alpha255-black",seed++,types,frames:100,alpha:255,black:true));
  scenarios.Add(Scenario("edge-left",seed++,types,frames:80,drawCamX:1990,drawCamY:900));scenarios.Add(Scenario("edge-right",seed++,types,frames:80,drawCamX:-1940,drawCamY:900));scenarios.Add(Scenario("edge-top",seed++,types,frames:80,drawCamX:0,drawCamY:2640));scenarios.Add(Scenario("edge-bottom",seed++,types,frames:80,drawCamX:0,drawCamY:-530));scenarios.Add(Scenario("edge-top-out",seed++,types,frames:80,drawCamX:0,drawCamY:2700));
  scenarios.Add(Scenario("light-pattern",seed++,types,frames:150,pattern:true));scenarios.Add(Scenario("light-pattern-camera",seed++,types,frames:150,pattern:true,moving:true));scenarios.Add(Scenario("late-births-cap8",seed++,types,frames:120,cap:8,late:true));scenarios.Add(Scenario("late-births-cap30",seed++,types,frames:120,cap:30,late:true));
  var mixed=new[]{(0,147,50,100,false,0),(0,161,52,100,false,0),(7,147,54,98,true,1),(7,161,50,100,true,31),(20,147,50,100,false,0),(21,161,58,96,false,0),(40,147,60,101,true,0),(41,147,60,101,true,0),(42,147,60,101,false,0),(70,161,48,99,true,0),(71,161,48,99,false,31),(110,147,50,100,false,0),(111,161,51,100,false,0)};
  scenarios.Add(KillScenario("kill-mixed",seed++,mixed,220));scenarios.Add(KillScenario("kill-lowcap",seed++,mixed,220,cap:24));scenarios.Add(KillScenario("kill-draws",seed++,mixed,160,draws:-1));scenarios.Add(KillScenario("kill-paused",seed++,mixed,160,paused:true));
  scenarios.Add(KillScenario("kill-snow-only",seed++,new[]{(0,147,50,100,false,0),(15,147,50,100,true,0),(30,147,50,100,false,0)},140));scenarios.Add(KillScenario("kill-ice-only",seed++,new[]{(0,161,50,100,false,0),(15,161,50,100,true,0),(30,161,50,100,false,0)},140));
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],scenarios,alphaMatrix=AlphaMatrix()});Console.WriteLine("captured "+scenarios.Count+" continuous scenarios");
 }
}
