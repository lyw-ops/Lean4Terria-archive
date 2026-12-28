using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Feasibility: real Player.Update(0) per frame in a flat test world. Runs INSIDE the shipped bundled Mono (APFS clone of Terraria.bin.osx launching this assembly) on an unmodified clone of
// Terraria.exe. Nothing in the game is patched. Per frame the probe calls the REAL Player.ResetEffects, clears buffImmune
// (Player.Update IL_225a..2276), calls the REAL Player.UpdateBuffs(0), runs the Update expiry loop IL_23c5..2406 and the
// immunity loop IL_3361..33a3 with the REAL Player.DelBuff, then the REAL Player.ItemCheck(). Direct AddBuff cases call the
// REAL Player.AddBuff. Lighting._activeEngine is a recording ILightingEngine (Lighting.AddLight itself is real).
// Output: text corpus, one record per line (see the writers below).
public sealed class RecEngine:Terraria.Graphics.Light.ILightingEngine{
 public List<string> adds=new List<string>();
 public Vector3 GetColor(int x,int y)=>Vector3.Zero;
 public void Rebuild(){}public void AddLight(int x,int y,Vector3 c){adds.Add(x+":"+y+":"+UpdateProbe.X32(c.X)+":"+UpdateProbe.X32(c.Y)+":"+UpdateProbe.X32(c.Z));}public void Clear(){}public void ProcessArea(Rectangle a){}
}
public sealed class StubGDS:Microsoft.Xna.Framework.Graphics.IGraphicsDeviceService{
 public static Microsoft.Xna.Framework.Graphics.GraphicsDevice Dev=(Microsoft.Xna.Framework.Graphics.GraphicsDevice)System.Runtime.CompilerServices.RuntimeHelpers.GetUninitializedObject(typeof(Microsoft.Xna.Framework.Graphics.GraphicsDevice));public Microsoft.Xna.Framework.Graphics.GraphicsDevice GraphicsDevice=>Dev;
 public event EventHandler<EventArgs> DeviceCreated{add{}remove{}}public event EventHandler<EventArgs> DeviceDisposing{add{}remove{}}
 public event EventHandler<EventArgs> DeviceReset{add{}remove{}}public event EventHandler<EventArgs> DeviceResetting{add{}remove{}}
}
static class UpdateProbe{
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
 static string Where(Exception e){var sb="";for(var x=e;x!=null;x=x.InnerException)sb+=x.GetType().Name+":"+x.Message+"\n"+x.StackTrace+"\n----\n";System.IO.File.WriteAllText(System.IO.Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"..","..","..","..","exc.txt"),sb);var ie=(e as TargetInvocationException)?.InnerException??e;return (ie.GetType().Name+":"+ie.Message).Replace(' ','_')+"@"+(ie.StackTrace??"").Split('\n')[0].Trim().Replace(' ','_');}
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
   SS(MainT,"maxTilesX",200);SS(MainT,"maxTilesY",600);SS(MainT,"worldSurface",300.0);SS(MainT,"rockLayer",400.0);SS(PlayerT,"tileTargetX",100);SS(PlayerT,"tileTargetY",100);}
  SS(MainT,"gameMenu",false);SS(T("Terraria.Lighting"),"_activeEngine",engine);
  {var svc=new GameServiceContainer();svc.AddService(typeof(Microsoft.Xna.Framework.Graphics.IGraphicsDeviceService),new StubGDS());
   foreach(var f in typeof(Game).GetFields(F))if(f.FieldType==typeof(GameServiceContainer))f.SetValue(inst,svc);}
  // CaptureManager..ctor skips the GPU camera when Main.dedServ (IL_0011): run its cctor once under dedServ=true,
  // then restore dedServ=false. Nothing in the game assembly is changed.
  SS(MainT,"dedServ",true);RuntimeHelpers.RunClassConstructor(T("Terraria.Graphics.Capture.CaptureManager").TypeHandle);SS(MainT,"dedServ",false);
  {string e0=Inv(T("Terraria.GameContent.Creative.CreativePowerManager").GetMethod("Initialize",F),null);if(e0!=null)Console.WriteLine("CPM init: "+e0);}
  foreach(var mn in new[]{"Initialize","BuildLookup"}){string e1=Inv(T("Terraria.DataStructures.ArmorSetBonuses").GetMethod(mn,F),null);if(e1!=null)Console.WriteLine("ASB "+mn+": "+e1);}
  {try{var am=Activator.CreateInstance(T("Terraria.Achievements.AchievementManager"));Field(MainT,"_achievements").SetValue(inst,am);
    var e2=Inv(T("Terraria.Initializers.AchievementInitializer").GetMethod("Load",F),null);if(e2!=null)Console.WriteLine("ACH load: "+e2);}catch(Exception e){Console.WriteLine("ACH: "+Where(e));}}
  {var pi=T("Terraria.GameInput.PlayerInput");var pack=GS(pi,"Triggers");
   foreach(var f in pack.GetType().GetFields(F)){var set=f.GetValue(pack);if(set==null)continue;var m=set.GetType().GetMethod("SetupKeys",F);if(m!=null){var e3=Inv(m,set);if(e3!=null)Console.WriteLine("KEYS "+f.Name+": "+e3);}}}
  // flat floor: dirt (type 0) active for y >= 110
  var tiles=(Array)GS(MainT,"tile");var tileT=tiles.GetType().GetElementType();var mActive=tileT.GetMethod("active",new[]{typeof(bool)});
  for(int x=0;x<200;x++)for(int y=110;y<130;y++){var t=tiles.GetValue(x,y);mActive.Invoke(t,new object[]{true});S(t,"type",(ushort)0);}
  SS(MainT,"leftWorld",0f);SS(MainT,"topWorld",0f);SS(MainT,"rightWorld",200*16f);SS(MainT,"bottomWorld",600*16f);
  using(var w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   var p=NewPlayer();S(p,"active",true);S(p,"whoAmI",0);S(p,"isControlledByFilm",true);
   S(p,"position",new Vector2(100*16f,110*16f-42f));S(p,"fallStart",(int)((110*16f-42f)/16));
   var mUpdate=PlayerT.GetMethod("Update",F,null,new[]{typeof(int)},null);
   for(int f=0;f<60;f++){
    S(p,"controlRight",f>5&&f<40);S(p,"controlJump",f>10&&f<20);
    string err=Inv(mUpdate,p,0);
    var pos=(Vector2)G(p,"position");var vel=(Vector2)G(p,"velocity");
    w.WriteLine(f+" "+(err??"ok")+" pos "+pos.X+" "+pos.Y+" vel "+vel.X+" "+vel.Y+" jump "+G(p,"jump"));
    if(err!=null)break;}
  }
  Console.WriteLine("done");
 }
}
