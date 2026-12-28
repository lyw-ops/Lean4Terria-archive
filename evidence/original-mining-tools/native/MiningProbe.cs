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
// Native pickaxe capture for desktop Terraria 1.4.5.8: one real Player.ItemCheck() per frame on a private
// in-memory world. Recording hooks (MiningPatch) only append events. args: out.json desktop-sha256 scenarios.json
public static class MiningProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;static object player;static List<object> events=new();static bool recording;static object tileArray;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);
 static object G(object o,string n){var t=o.GetType();for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(o);}return t.GetProperty(n,F)?.GetValue(o)??throw new MissingMemberException(t.FullName,n);}
 static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance,null,a,null);
 static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static int I(object x)=>Convert.ToInt32(x);static uint U(float x)=>BitConverter.SingleToUInt32Bits(x);static uint[] V(Vector2 x)=>new[]{U(x.X),U(x.Y)};
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),inext=I(G(r,"inext"))};}
 static object Ev(string kind,object data){var e=new Dictionary<string,object>{{"kind",kind},{"data",data},{"rng",Rng()}};return e;}
 static void Add(string kind,object data){if(recording)events.Add(Ev(kind,data));}
 // ---- audio fixture: every legacy asset array holds stand-in SoundEffects, instances record volume/pan/pitch ----
 public static SoundEffectInstance AudioCreate(){var s=(SoundEffectInstance)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffectInstance));GC.SuppressFinalize(s);return s;}
 static object legacy;
 static void InitAudio(){var se=T("Terraria.Audio.SoundEngine");S(se,"<IsAudioSupported>k__BackingField",true);legacy=RuntimeHelpers.GetUninitializedObject(T("Terraria.Audio.LegacySoundPlayer"));
  var sizes=new Dictionary<string,int>{{"Drip",3},{"Liquid",2},{"Mech",1},{"Dig",3},{"Thunder",6},{"Research",4},{"Tink",3},{"Coin",5},{"PlayerHit",3},{"FemaleHit",3},{"NpcHit",59},{"Zombie",131},
   {"Item",I(G(T("Terraria.ID.SoundID"),"ItemSoundCount"))},{"NpcKilled",I(G(T("Terraria.ID.SoundID"),"NPCDeathCount"))}};
  foreach(var f in legacy.GetType().GetFields(F).Where(f=>!f.IsStatic)){
   if(f.FieldType.IsArray&&f.FieldType.GetElementType().Name.StartsWith("Asset")){var key=f.Name.Substring(5);int n=sizes.TryGetValue(key,out var k)?k:200;var arr=Array.CreateInstance(f.FieldType.GetElementType(),n);
    for(int i=0;i<n;i++)arr.SetValue(FakeAsset(f.FieldType.GetElementType(),f.Name+i),i);f.SetValue(legacy,arr);
    var inst=legacy.GetType().GetField("SoundInstance"+key,F);if(inst!=null)inst.SetValue(legacy,new SoundEffectInstance[n]);}
   else if(f.FieldType.Name.StartsWith("Asset"))f.SetValue(legacy,FakeAsset(f.FieldType,f.Name));}
  S(se,"LegacySoundPlayer",legacy);}
 static object FakeAsset(Type assetType,string name){var a=N(assetType,name);var effect=(SoundEffect)RuntimeHelpers.GetUninitializedObject(typeof(SoundEffect));GC.SuppressFinalize(effect);assetType.GetProperty("Value",F).SetValue(a,effect);return a;}
 // ---- item textures: real sprite sizes read from the shipped XNB (LZX via FNA's own decoder), no GPU texture ----
 static int Read7(Stream s){int r=0,sh=0;while(true){int b=s.ReadByte();r|=(b&127)<<sh;sh+=7;if((b&128)==0)return r;}}
 static (int w,int h) XnbTextureSize(string path){var f=File.OpenRead(path);var br=new BinaryReader(f);var magic=new string(br.ReadChars(3));br.ReadByte();br.ReadByte();int flags=br.ReadByte();int fileSize=br.ReadInt32();Stream body=f;
  if((flags&0x80)!=0){int outSize=br.ReadInt32();var outS=new MemoryStream();var dt=typeof(Microsoft.Xna.Framework.Game).Assembly.GetType("Microsoft.Xna.Framework.Content.LzxDecoder",true);var dec=Activator.CreateInstance(dt,F,null,new object[]{16},null);var decompress=dt.GetMethod("Decompress",F);
   long start=f.Position,pos=start;int compressed=fileSize-14;while(pos-start<compressed){int hi=f.ReadByte(),lo=f.ReadByte();int block=(hi<<8)|lo,frame=0x8000;if(hi==0xFF){hi=lo;lo=f.ReadByte();frame=(hi<<8)|lo;hi=f.ReadByte();lo=f.ReadByte();block=(hi<<8)|lo;pos+=5;}else pos+=2;if(block==0||frame==0)break;decompress.Invoke(dec,new object[]{f,block,outS,frame});pos+=block;f.Seek(pos,SeekOrigin.Begin);}
   outS.Position=0;body=outS;}
  var b=new BinaryReader(body);int readers=Read7(body);for(int i=0;i<readers;i++){int len=Read7(body);b.ReadBytes(len);b.ReadInt32();}Read7(body);Read7(body);b.ReadInt32();int w=b.ReadInt32(),h=b.ReadInt32();return (w,h);}
 static List<object> textures=new();
 static void InstallItemTexture(int type,string path){var (w,h)=XnbTextureSize(path);var ta=T("Terraria.GameContent.TextureAssets");var field=Field(ta,"Item");var arr=(Array)field.GetValue(null);
  if(arr==null){arr=Array.CreateInstance(field.FieldType.GetElementType(),I(G(T("Terraria.ID.ItemID"),"Count")));field.SetValue(null,arr);}
  var assetType=field.FieldType.GetElementType();var tex=(Microsoft.Xna.Framework.Graphics.Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Microsoft.Xna.Framework.Graphics.Texture2D));GC.SuppressFinalize(tex);
  foreach(var fi in typeof(Microsoft.Xna.Framework.Graphics.Texture2D).GetFields(F))if(fi.Name.Contains("Width"))fi.SetValue(tex,w);else if(fi.Name.Contains("Height"))fi.SetValue(tex,h);
  var a=N(assetType,"Images/Item_"+type);assetType.GetProperty("Value",F).SetValue(a,tex);var st=assetType.GetProperty("State",F);st.SetValue(a,Enum.Parse(st.PropertyType,"Loaded"));arr.SetValue(a,type);
  textures.Add(new{type,path=Path.GetFileName(path),width=w,height=h,readBack=new[]{tex.Width,tex.Height}});}
 // ---- hooks ----
 public static void MineEntry(object item){Add("mineEntry",new{toolTime=I(G(player,"toolTime")),itemAnimation=I(G(player,"itemAnimation")),itemTime=I(G(player,"itemTime")),controlUseItem=(bool)G(player,"controlUseItem"),releaseUseItem=(bool)G(player,"releaseUseItem"),poundRelease=(bool)G(player,"poundRelease"),tx=I(G(T("Terraria.Player"),"tileTargetX")),ty=I(G(T("Terraria.Player"),"tileTargetY")),dust=ActiveDust()});}
 public static void MineExit(){Add("mineExit",null);}
 public static void ActualEntry(object item,int x,int y){Add("actual",new{x,y});}
 public static void PickEntry(int x,int y,int power,int asIf){Add("pick",new{x,y,power,asIf});}
 public static void AddDamageEntry(int slot,int damage,bool update){Add("addDamage",new{slot,damage,update});}
 public static void AddDamageExit(int result){Add("addDamageResult",new{result});}
 public static void KillEntry(int x,int y,bool fail,bool effectOnly,bool noItem){Add("kill",new{x,y,fail,effectOnly,noItem});}
 public static void SquareEntry(int x,int y,bool reset){Add("square",new{x,y,reset});}
 public static void TileFrameEntry(int x,int y,bool reset,bool noBreak){if(reset)Add("tileFrameReset",new{x,y});}
 public static void AddWaterEntry(int x,int y){Add("addWater",new{x,y});}
 public static void DustEntry(Vector2 p,int width,int height,int type,float speedX,float speedY,int alpha,Color color,float scale){Add("dustRequest",new{position=V(p),width,height,type,speedX=U(speedX),speedY=U(speedY),alpha,color=color.PackedValue,scale=U(scale)});}
 public static void DustReturned(int slot){Add("dustReturn",new{slot,particle=slot<6000?Particle(slot):null});}
 public static void ItemReturned(int slot){Add("itemReturn",new{slot,item=Item(slot)});}
 public static void SoundEntry(int type,int x,int y,int style,float volume,float pitch){Add("soundRequest",new{type,x,y,style,volume=U(volume),pitch=U(pitch)});}
 public static void SoundReturned(SoundEffectInstance s){if(s==null){Add("soundReturn",new{played=false});return;}Add("soundReturn",new{played=true,volume=U((float)G(s,"probeVolume")),pan=U((float)G(s,"probePan")),pitch=U((float)G(s,"probePitch"))});}
 // ---- snapshots ----
 static object Particle(int slot){var d=((Array)G(main,"dust")).GetValue(slot);var r=(Rectangle)G(d,"frame");return new{slot,active=(bool)G(d,"active"),type=I(G(d,"type")),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),scale=U((float)G(d,"scale")),rotation=U((float)G(d,"rotation")),alpha=I(G(d,"alpha")),noGravity=(bool)G(d,"noGravity"),noLight=(bool)G(d,"noLight"),color=((Color)G(d,"color")).PackedValue,frame=new[]{r.X,r.Y,r.Width,r.Height}};}
 static int[] ActiveDust(){var a=(Array)G(main,"dust");var o=new List<int>();for(int i=0;i<6000;i++)if((bool)G(a.GetValue(i),"active"))o.Add(i);return o.ToArray();}
 static object Item(int slot){var d=((Array)G(main,"item")).GetValue(slot);return new{slot,active=(bool)G(d,"active"),type=I(G(d,"type")),stack=I(G(d,"stack")),position=V((Vector2)G(d,"position")),velocity=V((Vector2)G(d,"velocity")),width=I(G(d,"width")),height=I(G(d,"height"))};}
 static object Tile(int x,int y){var t=((Array)tileArray).GetValue(x,y);return new{x,y,active=(bool)Call(t,"active"),type=I(G(t,"type")),frameX=I(G(t,"frameX")),frameY=I(G(t,"frameY")),frameNumber=I(Call(t,"frameNumber")),half=(bool)Call(t,"halfBrick"),slope=I(Call(t,"slope")),wall=I(G(t,"wall")),liquid=I(G(t,"liquid")),lava=(bool)Call(t,"lava")};}
 static object HitTileState(){var h=G(player,"hitTile");var data=(Array)G(h,"data");var slots=new List<object>();for(int i=0;i<data.Length;i++){var e=data.GetValue(i);int type=I(G(e,"type")),damage=I(G(e,"damage")),ttl=I(G(e,"timeToLive")),x=I(G(e,"X")),y=I(G(e,"Y"));if(type!=0||damage!=0||ttl!=0||x!=0||y!=0)slots.Add(new[]{i,x,y,damage,type,ttl});}
  return new{slots,order=((int[])G(h,"order")).Clone(),buffer=I(G(h,"bufferLocation"))};}
 static object PlayerState()=>new{itemAnimation=I(G(player,"itemAnimation")),itemAnimationMax=I(G(player,"itemAnimationMax")),itemTime=I(G(player,"itemTime")),itemTimeMax=I(G(player,"itemTimeMax")),toolTime=I(G(player,"toolTime")),controlUseItem=(bool)G(player,"controlUseItem"),releaseUseItem=(bool)G(player,"releaseUseItem"),poundRelease=(bool)G(player,"poundRelease"),cursorItemIconEnabled=(bool)G(player,"cursorItemIconEnabled"),direction=I(G(player,"direction")),position=V((Vector2)G(player,"position")),statLife=I(G(player,"statLife"))};
 // ---- world ----
 static object SetTile(int x,int y,int type,bool active=true){var t=((Array)tileArray).GetValue(x,y);Call(t,"ClearEverything");if(active){Call(t,"active",true);S(t,"type",(ushort)type);}return t;}
 static void Reset(JsonElement sc){
  int w=I(sc.GetProperty("maxTilesX").GetInt32()),h=sc.GetProperty("maxTilesY").GetInt32();S(main,"maxTilesX",w);S(main,"maxTilesY",h);S(main,"worldSurface",sc.GetProperty("worldSurface").GetDouble());S(main,"rockLayer",sc.GetProperty("rockLayer").GetDouble());
  S(main,"bottomWorld",(float)(h*16));S(main,"rightWorld",(float)(w*16));S(main,"leftWorld",0f);S(main,"topWorld",0f);
  tileArray=Array.CreateInstance(T("Terraria.Tile"),w,h);for(int x=0;x<w;x++)for(int y=0;y<h;y++)((Array)tileArray).SetValue(N(T("Terraria.Tile")),x,y);S(main,"tile",tileArray);
  foreach(var t in sc.GetProperty("tiles").EnumerateArray()){var a=t.EnumerateArray().Select(v=>v.GetInt32()).ToArray();SetTile(a[0],a[1],a[2]);}
  foreach(var wl in sc.GetProperty("walls").EnumerateArray()){var a=wl.EnumerateArray().Select(v=>v.GetInt32()).ToArray();S(((Array)tileArray).GetValue(a[0],a[1]),"wall",(ushort)a[2]);}
  // vanilla frames for the start state (resetFrame false: no random draw; Main.rand is reseeded below)
  var box=sc.GetProperty("box").EnumerateArray().Select(v=>v.GetInt32()).ToArray();
  for(int x=box[0];x<=box[2];x++)for(int y=box[1];y<=box[3];y++)C(T("Terraria.WorldGen"),null,"TileFrame",x,y,false,false);
  var items=(Array)G(main,"item");for(int i=0;i<items.Length;i++)items.SetValue(N(items.GetType().GetElementType()),i);
  var dust=(Array)G(main,"dust");for(int i=0;i<dust.Length;i++){var d=N(T("Terraria.Dust"));S(d,"dustIndex",i);dust.SetValue(d,i);}S(T("Terraria.Dust"),"dCount",0f);
  var players=(Array)G(main,"player");for(int k=0;k<players.Length;k++){var v=N(T("Terraria.Player"));S(v,"whoAmI",k);players.SetValue(v,k);}
  player=players.GetValue(0);S(player,"active",true);S(player,"name","Probe");
  var pos=sc.GetProperty("playerPosition").EnumerateArray().Select(v=>v.GetSingle()).ToArray();S(player,"position",new Vector2(pos[0],pos[1]));
  var item=N(T("Terraria.Item"));Call(item,"SetDefaults",sc.GetProperty("pick").GetInt32());((Array)G(player,"inventory")).SetValue(item,0);S(player,"lastVisualizedSelectedItem",item);
  if(sc.TryGetProperty("pickSpeed",out var ps))S(player,"pickSpeed",ps.GetSingle());
  S(main,"getGoodWorld",sc.TryGetProperty("getGoodWorld",out var gw)&&gw.GetBoolean());
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),sc.GetProperty("seed").GetInt32()));
 }
 static object CameraCenter(){try{var cam=main.GetProperty("Camera",F)?.GetValue(null)??main.GetField("Camera",F)?.GetValue(null);if(cam==null)return "no-camera";var c=cam.GetType().GetProperty("Center",F)?.GetValue(cam)??cam.GetType().GetField("Center",F)?.GetValue(cam);return c==null?"no-center":V((Vector2)c);}catch(Exception e){return "camera: "+(e.InnerException??e).Message;}}
 static object ItemStats(object it)=>new{type=I(G(it,"type")),pick=I(G(it,"pick")),axe=I(G(it,"axe")),hammer=I(G(it,"hammer")),useTime=I(G(it,"useTime")),useAnimation=I(G(it,"useAnimation")),tileBoost=I(G(it,"tileBoost")),autoReuse=(bool)G(it,"autoReuse"),useStyle=I(G(it,"useStyle")),damage=I(G(it,"damage")),width=I(G(it,"width")),height=I(G(it,"height"))};
 static object RunScenario(JsonElement sc){
  Reset(sc);var item=((Array)G(player,"inventory")).GetValue(0);
  var box=sc.GetProperty("box").EnumerateArray().Select(v=>v.GetInt32()).ToArray();
  object Box(){var o=new List<object>();for(int x=box[0];x<=box[2];x++)for(int y=box[1];y<=box[3];y++)o.Add(Tile(x,y));return o;}
  object Items(){var o=new List<object>();var a=(Array)G(main,"item");for(int i=0;i<a.Length;i++)if((bool)G(a.GetValue(i),"active"))o.Add(Item(i));return o;}
  var start=new{camera=CameraCenter(),screenPosition=V((Vector2)G(main,"screenPosition")),rng=Rng(),box=Box(),player=PlayerState(),hitTile=HitTileState(),tileRangeX=I(G(T("Terraria.Player"),"tileRangeX")),tileRangeY=I(G(T("Terraria.Player"),"tileRangeY")),pickSpeed=U((float)G(player,"pickSpeed")),underworldLayer=I(C(main,null,"get_UnderworldLayer")),item=ItemStats(item),width=I(G(player,"width")),height=I(G(player,"height"))};
  var frames=new List<object>();int t=0;
  foreach(var ph in sc.GetProperty("phases").EnumerateArray()){
   int n=ph.GetProperty("frames").GetInt32();bool hold=ph.GetProperty("hold").GetBoolean();var tg=ph.GetProperty("target").EnumerateArray().Select(v=>v.GetInt32()).ToArray();
   for(int k=0;k<n;k++){t++;
    S(player,"controlUseItem",hold);S(player,"cursorItemIconEnabled",false);
    S(T("Terraria.Player"),"tileTargetX",tg[0]);S(T("Terraria.Player"),"tileTargetY",tg[1]);
    S(main,"mouseX",(int)(tg[0]*16+8-((Vector2)G(main,"screenPosition")).X));S(main,"mouseY",(int)(tg[1]*16+8-((Vector2)G(main,"screenPosition")).Y));
    var before=new{rng=Rng(),player=PlayerState()};events=new();recording=true;string failure=null;
    try{Call(player,"ItemCheck");}catch(Exception e){failure=(e.InnerException??e).ToString();}
    recording=false;
    frames.Add(new{t,phase=ph.GetProperty("label").GetString(),hold,target=tg,before,events=events.ToArray(),failure,after=new{rng=Rng(),player=PlayerState(),hitTile=HitTileState(),box=Box(),items=Items(),dust=ActiveDust()}});
    if(failure!=null)break;}
  }
  return new{name=sc.GetProperty("name").GetString(),scenario=sc,start,frames};
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));
  C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);
  S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");if(G(T("Terraria.ID.TorchID"),"_lights")==null)C(T("Terraria.ID.TorchID"),null,"Initialize");
  S(main,"dedServ",false);S(main,"netMode",0);S(main,"gameMenu",false);S(main,"mapEnabled",false);S(main,"maxDustToDraw",6000);
  var npcs=(Array)G(main,"npc");for(int i=0;i<npcs.Length;i++){var v=N(T("Terraria.NPC"));S(v,"whoAmI",i);npcs.SetValue(v,i);}
  var projs=(Array)G(main,"projectile");for(int i=0;i<projs.Length;i++){var v=N(T("Terraria.Projectile"));S(v,"whoAmI",i);projs.SetValue(v,i);}
  foreach(var x in Directory.GetFiles(root,"Item_*.xnb"))InstallItemTexture(int.Parse(Path.GetFileNameWithoutExtension(x).Substring(5)),x);
  var svm=RuntimeHelpers.GetUninitializedObject(T("Terraria.Graphics.SpriteViewMatrix"));S(svm,"_zoom",Vector2.One);S(svm,"_translation",Vector2.Zero);S(svm,"_needsRebuild",false);S(svm,"_overrideSystemViewport",true);S(main,"GameViewMatrix",svm);
  string achievements;try{S(instance,"_achievements",N(T("Terraria.Achievements.AchievementManager")));C(T("Terraria.Initializers.AchievementInitializer"),null,"Load");S(T("Terraria.GameContent.Achievements.AchievementsHelper"),"OnTileDestroyed",null);achievements="AchievementManager()+AchievementInitializer.Load; OnTileDestroyed listeners removed (as after those achievements complete): no chat UI in this host";}catch(Exception e){achievements="failed: "+(e.InnerException??e).Message;}
  InitAudio();S(main,"soundVolume",0.7f);S(main,"screenWidth",1920);S(main,"screenHeight",1080);
  var scenarios=JsonDocument.Parse(File.ReadAllText(args[2])).RootElement;var results=new List<object>();
  foreach(var sc in scenarios.EnumerateArray()){
   var pos=sc.GetProperty("playerPosition").EnumerateArray().Select(v=>v.GetSingle()).ToArray();
   S(main,"screenPosition",new Vector2(pos[0]+10-960,pos[1]+21-540));
   object r;try{r=RunScenario(sc);}catch(Exception e){r=new{name=sc.GetProperty("name").GetString(),setupFailure=(e.InnerException??e).ToString()};}
   results.Add(r);Console.WriteLine("scenario "+sc.GetProperty("name").GetString());}
  int[] TrueIds(Type t,string n){var a=(bool[])G(t,n);return Enumerable.Range(0,a.Length).Where(i=>a[i]).ToArray();}
  var sets=T("Terraria.ID.TileID+Sets");
  var tables=new{tileCount=I(G(T("Terraria.ID.TileID"),"Count")),tileNoFail=TrueIds(main,"tileNoFail"),tileDungeon=TrueIds(main,"tileDungeon"),clouds=TrueIds(sets,"Clouds"),tileRope=TrueIds(main,"tileRope"),
   tileAxe=TrueIds(main,"tileAxe"),tileHammer=TrueIds(main,"tileHammer"),tileFrameImportant=TrueIds(main,"tileFrameImportant"),tileSolid=TrueIds(main,"tileSolid"),tileSolidTop=TrueIds(main,"tileSolidTop"),
   falling=TrueIds(sets,"Falling"),tileMoss=TrueIds(main,"tileMoss"),tileMossBrick=TrueIds(sets,"tileMossBrick"),isShakeable=TrueIds(sets,"IsShakeable"),isVine=TrueIds(sets,"IsVine"),
   truncatesWalls=TrueIds(sets,"TruncatesWalls"),ices=TrueIds(sets,"Ices"),tileContainer=TrueIds(main,"tileContainer"),basicChest=TrueIds(sets,"BasicChest"),preventsTileRemovalIfOnTopOfIt=TrueIds(sets,"PreventsTileRemovalIfOnTopOfIt"),boulders=TrueIds(sets,"Boulders"),isATreeTrunk=TrueIds(sets,"IsATreeTrunk")};
  var env=new{tables,textures,achievements,soundVolume=U((float)G(main,"soundVolume")),screen=new[]{1920,1080}};
  using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],env,results});
 }
}
