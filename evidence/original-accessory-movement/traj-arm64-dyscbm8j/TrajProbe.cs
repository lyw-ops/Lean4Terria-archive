using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Accessory movement trajectories: the REAL Player.Update(0) per frame in a small test world, unpatched. Runs INSIDE the shipped bundled Mono (APFS clone of Terraria.bin.osx launching this assembly) on an unmodified clone of
// Terraria.exe. Nothing in the game is patched. Per frame the probe calls the REAL Player.ResetEffects, clears buffImmune
// (Player.Update IL_225a..2276), calls the REAL Player.UpdateBuffs(0), runs the Update expiry loop IL_23c5..2406 and the
// immunity loop IL_3361..33a3 with the REAL Player.DelBuff, then the REAL Player.ItemCheck(). Direct AddBuff cases call the
// REAL Player.AddBuff. Lighting._activeEngine is a recording ILightingEngine (Lighting.AddLight itself is real).
// Output: text corpus, one record per line (see the writers below).
public sealed class RecEngine:Terraria.Graphics.Light.ILightingEngine{
 public List<string> adds=new List<string>();
 public Vector3 GetColor(int x,int y)=>Vector3.Zero;
 public void Rebuild(){}public void AddLight(int x,int y,Vector3 c){adds.Add(x+":"+y+":"+TrajProbe.X32(c.X)+":"+TrajProbe.X32(c.Y)+":"+TrajProbe.X32(c.Z));}public void Clear(){}public void ProcessArea(Rectangle a){}
}
public sealed class StubGDS:Microsoft.Xna.Framework.Graphics.IGraphicsDeviceService{
 public static Microsoft.Xna.Framework.Graphics.GraphicsDevice Dev=(Microsoft.Xna.Framework.Graphics.GraphicsDevice)System.Runtime.CompilerServices.RuntimeHelpers.GetUninitializedObject(typeof(Microsoft.Xna.Framework.Graphics.GraphicsDevice));public Microsoft.Xna.Framework.Graphics.GraphicsDevice GraphicsDevice=>Dev;
 public event EventHandler<EventArgs> DeviceCreated{add{}remove{}}public event EventHandler<EventArgs> DeviceDisposing{add{}remove{}}
 public event EventHandler<EventArgs> DeviceReset{add{}remove{}}public event EventHandler<EventArgs> DeviceResetting{add{}remove{}}
}
static class TrajProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;static Random gen;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object GS(Type t,string n)=>Field(t,n).GetValue(null);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 public static string X32(float f)=>BitConverter.ToUInt32(BitConverter.GetBytes(f),0).ToString("X8");
 static Type MainT,PlayerT,ItemT,UR,AssetT,TexAssets;
 static MethodInfo mReset,mUpdateBuffs,mDelBuff,mItemCheck,mAddBuff;
 static object NewItem(int type,int stack){var it=Activator.CreateInstance(ItemT);if(type>0){var m=ItemT.GetMethods(F).First(x=>x.Name=="SetDefaults"&&x.GetParameters().Length>0&&x.GetParameters()[0].ParameterType==typeof(int));var ps=m.GetParameters();var av=new object[ps.Length];av[0]=type;for(int i=1;i<ps.Length;i++)av[i]=ps[i].DefaultValue;m.Invoke(it,av);}S(it,"stack",stack);return it;}
 static string Where(Exception e){var ie=(e as TargetInvocationException)?.InnerException??e;return (ie.GetType().Name+":"+ie.Message).Replace(' ','_')+"@"+(ie.StackTrace??"").Split('\n')[0].Trim().Replace(' ','_');}
 // stand-in Asset<Texture2D>: identity + size only, State = Loaded (no pixels are read by the code under test)
 static object MakeAsset(string name,int w,int h){var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
  foreach(var f in typeof(Texture2D).GetFields(F))if(f.Name.Contains("Width"))f.SetValue(tex,w);else if(f.Name.Contains("Height"))f.SetValue(tex,h);
  var a=RuntimeHelpers.GetUninitializedObject(AssetT);
  foreach(var f in AssetT.GetFields(F)){if(f.FieldType==typeof(Texture2D))f.SetValue(a,tex);else if(f.FieldType.IsEnum&&f.FieldType.Name=="AssetState")f.SetValue(a,Enum.Parse(f.FieldType,"Loaded"));else if(f.FieldType==typeof(string))f.SetValue(a,name);}
  return a;}
 static RecEngine engine=new RecEngine();
 static object NewPlayer(){var p=Activator.CreateInstance(PlayerT);((Array)GS(MainT,"player")).SetValue(p,(int)GS(MainT,"myPlayer"));return p;}
 static string Inv(MethodInfo m,object o,params object[] a){try{m.Invoke(o,a);return null;}catch(Exception e){return Where(e);}}
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var nm=new AssemblyName(e.Name).Name;var pth=Path.Combine(root,nm+".dll");if(File.Exists(pth))return Assembly.LoadFrom(pth);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+nm+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");PlayerT=T("Terraria.Player");ItemT=T("Terraria.Item");UR=T("Terraria.Utilities.UnifiedRandom");
  mReset=PlayerT.GetMethod("ResetEffects",F,null,Type.EmptyTypes,null);mUpdateBuffs=PlayerT.GetMethod("UpdateBuffs",F,null,new[]{typeof(int)},null);
  mDelBuff=PlayerT.GetMethod("DelBuff",F,null,new[]{typeof(int)},null);mItemCheck=PlayerT.GetMethod("ItemCheck",F,null,Type.EmptyTypes,null);
  mAddBuff=PlayerT.GetMethod("AddBuff",F,null,new[]{typeof(int),typeof(int),typeof(bool)},null);
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var inst=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(inst);SS(MainT,"instance",inst);SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{42}));
  MainT.GetMethod("Initialize_TileAndNPCData1",F).Invoke(null,null);MainT.GetMethod("Initialize_TileAndNPCData2",F).Invoke(null,null);
  var dust=(Array)GS(MainT,"dust");for(int k=0;k<dust.Length;k++)dust.SetValue(Activator.CreateInstance(T("Terraria.Dust")),k);
  foreach(var fld in new[]{"npc","projectile","item","gore","combatText"}){var arr=(Array)GS(MainT,fld);for(int k=0;k<arr.Length;k++)if(arr.GetValue(k)==null)arr.SetValue(Activator.CreateInstance(arr.GetType().GetElementType()),k);}
  TexAssets=T("Terraria.GameContent.TextureAssets");AssetT=Field(TexAssets,"Item").FieldType.GetElementType();
  {var arr=(Array)GS(TexAssets,"Item");for(int i=0;i<arr.Length;i++)arr.SetValue(MakeAsset("Item:"+i,20,26),i);}
  {var gvm=Field(MainT,"GameViewMatrix");var m=RuntimeHelpers.GetUninitializedObject(gvm.FieldType);S(m,"_overrideSystemViewport",true);S(m,"_zoom",Vector2.One);gvm.SetValue(null,m);SS(MainT,"screenWidth",1920);SS(MainT,"screenHeight",1080);}
  // a small empty world (air tiles), so tile-target code in ItemCheck reads real, inactive Tile objects
  {var tf=Field(MainT,"tile");var tt=tf.FieldType.GetElementType();var arr=Array.CreateInstance(tt,200,600);for(int x=0;x<200;x++)for(int y=0;y<600;y++)arr.SetValue(Activator.CreateInstance(tt),x,y);tf.SetValue(null,arr);
   SS(MainT,"maxTilesX",200);SS(MainT,"maxTilesY",600);SS(MainT,"worldSurface",100.0);SS(MainT,"rockLayer",400.0);SS(PlayerT,"tileTargetX",100);SS(PlayerT,"tileTargetY",100);}
  SS(MainT,"gameMenu",false);SS(T("Terraria.Lighting"),"_activeEngine",engine);
  {var svc=new GameServiceContainer();svc.AddService(typeof(Microsoft.Xna.Framework.Graphics.IGraphicsDeviceService),new StubGDS());
   foreach(var f in typeof(Game).GetFields(F))if(f.FieldType==typeof(GameServiceContainer))f.SetValue(inst,svc);}
  // CaptureManager..ctor skips the GPU camera when Main.dedServ (IL_0011): run its cctor once under dedServ=true,
  // then restore dedServ=false. Nothing in the game assembly is changed.
  SS(MainT,"dedServ",true);RuntimeHelpers.RunClassConstructor(T("Terraria.Graphics.Capture.CaptureManager").TypeHandle);SS(MainT,"dedServ",false);
  {string e0=Inv(T("Terraria.GameContent.Creative.CreativePowerManager").GetMethod("Initialize",F),null);if(e0!=null)Console.WriteLine("CPM init: "+e0);}
  foreach(var mn in new[]{"Initialize","BuildLookup"}){string e1=Inv(T("Terraria.DataStructures.ArmorSetBonuses").GetMethod(mn,F),null);if(e1!=null)Console.WriteLine("ASB "+mn+": "+e1);}
  {try{var am=Activator.CreateInstance(T("Terraria.Achievements.AchievementManager"));Field(MainT,"_achievements").SetValue(inst,am);
    var e2=Inv(T("Terraria.Initializers.AchievementInitializer").GetMethod("Load",F),null);if(e2!=null)Console.WriteLine("ACH load: "+e2);
    // achievement-completed notifications go to the chat UI (no fonts in this host): drop the event subscribers
    foreach(var f in am.GetType().GetFields(F))if(typeof(Delegate).IsAssignableFrom(f.FieldType))f.SetValue(f.IsStatic?null:am,null);}catch(Exception e){Console.WriteLine("ACH: "+Where(e));}}
  {var pi=T("Terraria.GameInput.PlayerInput");var pack=GS(pi,"Triggers");
   foreach(var f in pack.GetType().GetFields(F)){var set=f.GetValue(pack);if(set==null)continue;var m=set.GetType().GetMethod("SetupKeys",F);if(m!=null){var e3=Inv(m,set);if(e3!=null)Console.WriteLine("KEYS "+f.Name+": "+e3);}}}
  LoadFonts(Path.Combine(root,"fonts.txt"));
  foreach(var f in TexAssets.GetFields(F)){if(f.Name=="Item")continue;if(f.FieldType.IsArray&&f.FieldType.GetElementType()==AssetT&&f.FieldType.GetArrayRank()==1){var arr=(Array)f.GetValue(null);if(arr==null)continue;for(int i=0;i<arr.Length;i++)if(arr.GetValue(i)==null)arr.SetValue(MakeAsset(f.Name+":"+i,40,56),i);}}
  BuildWorld();
  gen=new Random(int.Parse(args[1]));int cases=int.Parse(args[2]);
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("ACCMOVE1");
   w.WriteLine("H env DashControl="+GS(T("Terraria.Player+Settings"),"DashControl")+" defaultGravity="+X32((float)GS(PlayerT,"defaultGravity"))+" originalRunSpeed="+X32((float)GS(PlayerT,"originalRunSpeed"))+" worldSurface="+GS(MainT,"worldSurface"));
   w.WriteLine("H world "+string.Join(" ",Blocks.Select(b=>b.Item1+","+b.Item2+","+b.Item3+","+b.Item4)));
   for(int k=0;k<cases;k++)Case(k);
   w.WriteLine("Z "+cases);
  }
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured "+cases+" cases; runtime="+(dn??"not-mono")+" arch="+IntPtr.Size);
 }

 // solid dirt blocks (x0,y0,x1,y1) inclusive, in tiles
 static readonly (int,int,int,int)[] Blocks={(0,110,199,129),(150,40,159,109),(20,80,45,82),(0,0,1,109),(198,0,199,109),
  (60,101,70,102),(84,109,95,109),(88,108,95,108),(92,107,95,107),(120,104,121,109),
  (100,109,112,109),(101,108,112,108),(102,107,112,107),(103,106,112,106),(104,105,112,105),(105,104,112,104),(106,103,112,103),(107,102,112,102),
  (132,98,133,109)};
 static void BuildWorld(){var tiles=(Array)GS(MainT,"tile");var tileT=tiles.GetType().GetElementType();var mActive=tileT.GetMethod("active",new[]{typeof(bool)});
  foreach(var b in Blocks)for(int x=b.Item1;x<=b.Item3;x++)for(int y=b.Item2;y<=b.Item4;y++){var t=tiles.GetValue(x,y);mActive.Invoke(t,new object[]{true});S(t,"type",(ushort)0);}
  SS(MainT,"leftWorld",0f);SS(MainT,"topWorld",0f);SS(MainT,"rightWorld",200*16f);SS(MainT,"bottomWorld",600*16f);}
 static void LoadFonts(string path){var fa=T("Terraria.GameContent.FontAssets");var field=Field(fa,"CombatText");var assetT=field.FieldType.GetElementType();var fontT=assetT.GetGenericArguments()[0];
  var pageT=fontT.Assembly.GetType("ReLogic.Graphics.FontPage",true);var arr=Array.CreateInstance(assetT,2);var lines=File.ReadAllLines(path);int li=0;
  float Bits(string x)=>BitConverter.ToSingle(BitConverter.GetBytes(uint.Parse(x)),0);
  for(int k=0;k<2;k++){var h=lines[li++].Split(' ');int np=int.Parse(h[5]);var pages=Array.CreateInstance(pageT,np);
   for(int n=0;n<np;n++){var ph=lines[li++].Split(' ');int cnt=int.Parse(ph[3]);var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);
    foreach(var f in typeof(Texture2D).GetFields(F))if(f.Name.Contains("Width"))f.SetValue(tex,int.Parse(ph[1]));else if(f.Name.Contains("Height"))f.SetValue(tex,int.Parse(ph[2]));
    var gl=new List<Rectangle>();var pad=new List<Rectangle>();var ch=new List<char>();var ke=new List<Vector3>();
    for(int c=0;c<cnt;c++){var v=lines[li++].Split(' ');ch.Add((char)int.Parse(v[0]));gl.Add(new Rectangle(int.Parse(v[1]),int.Parse(v[2]),int.Parse(v[3]),int.Parse(v[4])));pad.Add(new Rectangle(int.Parse(v[5]),int.Parse(v[6]),int.Parse(v[7]),int.Parse(v[8])));ke.Add(new Vector3(Bits(v[9]),Bits(v[10]),Bits(v[11])));}
    pages.SetValue(Activator.CreateInstance(pageT,F,null,new object[]{tex,gl,pad,ch,ke},null),n);}
   var font=Activator.CreateInstance(fontT,F,null,new object[]{Bits(h[2]),int.Parse(h[3]),(char)int.Parse(h[4])},null);fontT.GetMethod("SetPages",F).Invoke(font,new object[]{pages});
   var asset=RuntimeHelpers.GetUninitializedObject(assetT);foreach(var f in assetT.GetFields(F)){if(f.FieldType==fontT)f.SetValue(asset,font);else if(f.FieldType.IsEnum&&f.FieldType.Name=="AssetState")f.SetValue(asset,Enum.Parse(f.FieldType,"Loaded"));else if(f.FieldType==typeof(string))f.SetValue(asset,"Fonts/"+h[1]);}
   arr.SetValue(asset,k);}
  SS(fa,"CombatText",arr);}

 static readonly int[] Pool={53,54,857,987,158,159,953,975,2423,399,983,1163,1164,1250,1251,1252,5331,1724,1863,3201,3241,3250,3252,1579,3200,976,977,3097,984,285,212};
 static readonly string[] Ints={"jump","direction","dash","dashDelay","dashTime","eocDash","eocHit","fallStart","slideDir","statLife","spikedBoots","dashType","extraFall","immuneTime","miscCounter"};
 static readonly string[] Floats={"gravity","maxFallSpeed","runAcceleration","maxRunSpeed","accRunSpeed","runSlowdown","moveSpeed","gfxOffY","jumpSpeedBoost","stepSpeed"};
 static readonly string[] Bools={"releaseJump","releaseLeft","releaseRight","releaseDash","sliding","autoJump","sandStorm","justJumped","jumpBoost","noFallDmg","immune","dead","onWrongGround",
  "canJumpAgain_Cloud","canJumpAgain_Sandstorm","canJumpAgain_Blizzard","canJumpAgain_Fart","canJumpAgain_Sail",
  "isPerformingJump_Cloud","isPerformingJump_Sandstorm","isPerformingJump_Blizzard","isPerformingJump_Fart","isPerformingJump_Sail",
  "hasJumpOption_Cloud","hasJumpOption_Sandstorm","hasJumpOption_Blizzard","hasJumpOption_Fart","hasJumpOption_Sail"};
 static string V(Vector2 v)=>X32(v.X)+" "+X32(v.Y);
 static string State(object p){return V((Vector2)G(p,"position"))+" "+V((Vector2)G(p,"velocity"))+" | "+string.Join(" ",Ints.Take(14).Select(n=>G(p,n).ToString()))+" "+GS(PlayerT,"jumpHeight")+" "+G(p,"miscCounter")+" | "
   +string.Join(" ",Floats.Select(n=>X32((float)G(p,n))))+" "+X32((float)GS(PlayerT,"jumpSpeed"))+" | "+string.Join("",Bools.Select(n=>(bool)G(p,n)?"1":"0"));}
 static void Case(int id){
  int seed=gen.Next();SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{seed}));
  var p=NewPlayer();S(p,"active",true);S(p,"whoAmI",0);S(p,"isControlledByFilm",true);
  var armor=(Array)G(p,"armor");int nacc=gen.Next(4)==0?gen.Next(4,6):gen.Next(0,4);var acc=new List<int>();
  while(acc.Count<nacc){int t=Pool[gen.Next(Pool.Length)];if(!acc.Contains(t))acc.Add(t);}
  for(int i=0;i<acc.Count;i++)armor.SetValue(NewItem(acc[i],1),3+i);
  int start=gen.Next(2)==0?(gen.Next(3)==0?0:5+gen.Next(3)):gen.Next(5);S(p,"statLifeMax",500);S(p,"statLife",500);float x=start==0?gen.Next(22,44)*16f+(float)gen.NextDouble()*8:start==1?gen.Next(140,148)*16f+(float)gen.NextDouble()*8:start==2?(new[]{62,66,78,82,112,116,124})[gen.Next(7)]*16f+(float)gen.NextDouble()*8:gen.Next(50,140)*16f+(float)gen.NextDouble()*16;
  if(gen.Next(7)==0)start=8+gen.Next(2);
  if(start==5)x=gen.Next(61,69)*16f+(float)gen.NextDouble()*8;
  if(start==6)x=gen.Next(90,98)*16f+(float)gen.NextDouble()*8;
  if(start==7)x=(gen.Next(2)==0?gen.Next(114,119):gen.Next(126,131))*16f+(float)gen.NextDouble()*8;
  if(start==6&&!acc.Any(t=>t==54||t==1579||t==3200||t==977||t==3097||t==984)){int b=(new[]{54,1579,3200,977,984})[gen.Next(5)];if(acc.Count<5){acc.Add(b);armor.SetValue(NewItem(b,1),3+acc.Count-1);}}
  if(start==7&&!acc.Any(t=>t==953||t==975||t==976||t==984)){int b=(new[]{953,975,976,984})[gen.Next(4)];if(acc.Count<5){acc.Add(b);armor.SetValue(NewItem(b,1),3+acc.Count-1);}}
  if(start==8)x=gen.Next(93,99)*16f+(float)gen.NextDouble()*8;
  if(start==9)x=gen.Next(8,19)*16f+(float)gen.NextDouble()*8;
  if(start==8&&!acc.Any(t=>t==977||t==984||t==3097)){int b=(new[]{977,984,3097})[gen.Next(3)];if(acc.Count<5){acc.Add(b);armor.SetValue(NewItem(b,1),3+acc.Count-1);}else{acc[0]=b;armor.SetValue(NewItem(b,1),3);}}
  float yTop=start==0?80*16f:110*16f;S(p,"position",new Vector2(x,yTop-42f));S(p,"fallStart",(int)((yTop-42f)/16));
  // start 9: the player hangs in the open air just above the 2^10 binade edge with an injected gfxOffY (state set by the probe, recorded in the C line):
  // |gfxOffY| just above 3 (so it eases into (2,3] at Update IL_81e0), or beyond +-32 after easing (the clamp), or a small random value
  if(start==9){float y0=1018f+(float)(gen.NextDouble()*5.5);S(p,"position",new Vector2(x,y0));S(p,"fallStart",(int)(y0/16));
   double u=gen.NextDouble();float g0=u<0.45?3f+(float)gen.NextDouble():u<0.6?-(3f+(float)gen.NextDouble()):u<0.8?34f+(float)(gen.NextDouble()*40):u<0.9?-(34f+(float)(gen.NextDouble()*40)):(float)(gen.NextDouble()*12-6);S(p,"gfxOffY",g0);}
  if(gen.Next(3)==0)S(p,"direction",-1);
  w.WriteLine("C "+id+" "+seed+" "+start+" | "+string.Join(",",acc)+" | "+State(p));
  int frames=gen.Next(150,320);int swapAt=acc.Count>0&&gen.Next(4)==0?gen.Next(20,140):-1;bool L=false,R=false,J=false,D=false,Dash=false;int mode=gen.Next(5);
  var mUpdate=PlayerT.GetMethod("Update",F,null,new[]{typeof(int)},null);
  for(int f=0;f<frames;f++){
   // scripted controls: holds with random switches; mode 3 = double-tap dashes; mode 4 = wall approach + slide
   if(start==8){L=false;R=f==0||f>=2;J=gen.Next(30)==0;D=false;}
   else if(start==9&&f<4){L=false;R=false;J=false;D=false;}
   else if(mode==3&&f%40<6){R=(f%40)==0||(f%40)==3;L=false;}
   else if(start==5){float cx=((Vector2)G(p,"position")).X/16f;L=cx>67.5f;R=cx<62f;if(gen.Next(3)==0)J=!J;D=false;}
   else if(start==6){R=f<200||gen.Next(3)!=0;L=false;J=gen.Next(25)==0;D=false;}
   else if(start==7){bool toWall=x<120*16;R=toWall?gen.Next(6)!=0:false;L=toWall?false:gen.Next(6)!=0;if(gen.Next(5)==0)J=!J;D=gen.Next(12)==0;}
   else if(start==0&&mode<2){if(f<60){R=true;L=false;}else{if(gen.Next(12)==0)L=!L;if(gen.Next(12)==0)R=!R;}if(gen.Next(7)==0)J=!J;}
   else if(mode==4){R=start==1||x<150*16?true:false;L=!R&&gen.Next(3)==0;if(gen.Next(8)==0)J=!J;D=gen.Next(10)==0;}
   else{if(gen.Next(12)==0)L=!L;if(gen.Next(12)==0)R=!R;if(gen.Next(7)==0)J=!J;if(gen.Next(15)==0)D=!D;}
   Dash=gen.Next(60)==0;
   S(p,"controlLeft",L);S(p,"controlRight",R);S(p,"controlJump",J);S(p,"controlDown",D);S(p,"controlDash",Dash);S(p,"controlUp",false);
   if(swapAt==f){for(int i=3;i<8;i++)armor.SetValue(NewItem(0,0),i);var keep=acc.Where(t=>gen.Next(2)==0).ToList();for(int i=0;i<keep.Count;i++)armor.SetValue(NewItem(keep[i],1),3+i);
    w.WriteLine("S "+id+" "+f+" | "+string.Join(",",keep));}
   string err=Inv(mUpdate,p,0);
   if(err!=null){w.WriteLine("E "+id+" "+f+" "+err);return;}
   w.WriteLine("F "+id+" "+f+" "+(L?1:0)+(R?1:0)+(J?1:0)+(D?1:0)+(Dash?1:0)+" | "+State(p));
   if((bool)G(p,"dead")){w.WriteLine("X "+id+" dead");return;}
  }
 }
}
