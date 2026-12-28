using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Runs INSIDE the shipped bundled Mono (clone of Terraria.bin.osx launching this assembly) on an unmodified clone of Terraria.exe.
// Nothing in the game is patched. Feasibility stage: one real Player.ItemCheck() on a buff potion.
public sealed class RecEngine:Terraria.Graphics.Light.ILightingEngine{
 public List<string> adds=new List<string>();
 public Vector3 GetColor(int x,int y)=>Vector3.Zero;
 public void Rebuild(){}public void AddLight(int x,int y,Vector3 c){adds.Add(x+" "+y+" "+PotionBuffProbe.X32(c.X)+" "+PotionBuffProbe.X32(c.Y)+" "+PotionBuffProbe.X32(c.Z));}public void Clear(){}public void ProcessArea(Rectangle a){}
}
static class PotionBuffProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object GS(Type t,string n)=>Field(t,n).GetValue(null);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 public static string X32(float f)=>BitConverter.ToUInt32(BitConverter.GetBytes(f),0).ToString("X8");
 static Type MainT,PlayerT,ItemT,UR;
 static object NewItem(int type,int stack){var it=Activator.CreateInstance(ItemT);if(type>0){var m=ItemT.GetMethods(F).First(x=>x.Name=="SetDefaults"&&x.GetParameters().Length>0&&x.GetParameters()[0].ParameterType==typeof(int));var ps=m.GetParameters();var av=new object[ps.Length];av[0]=type;for(int i=1;i<ps.Length;i++)av[i]=ps[i].DefaultValue;m.Invoke(it,av);}S(it,"stack",stack);return it;}
 static string Where(Exception e){var ie=(e as TargetInvocationException)?.InnerException??e;return ie.GetType().Name+": "+ie.Message+"\n"+ie.StackTrace;}
 static Type AssetT,TexAssets;
 // stand-in Asset<Texture2D>: identity + size only, State = Loaded (no pixels are ever read by the code under test)
 static object MakeAsset(string name,int w,int h){var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
  foreach(var f in typeof(Texture2D).GetFields(F))if(f.Name.Contains("Width"))f.SetValue(tex,w);else if(f.Name.Contains("Height"))f.SetValue(tex,h);
  var a=RuntimeHelpers.GetUninitializedObject(AssetT);
  foreach(var f in AssetT.GetFields(F)){if(f.FieldType==typeof(Texture2D))f.SetValue(a,tex);else if(f.FieldType.IsEnum&&f.FieldType.Name=="AssetState")f.SetValue(a,Enum.Parse(f.FieldType,"Loaded"));else if(f.FieldType==typeof(string))f.SetValue(a,name);}
  return a;}
 static RecEngine engine=new RecEngine();
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var nm=new AssemblyName(e.Name).Name;var pth=Path.Combine(root,nm+".dll");if(File.Exists(pth))return Assembly.LoadFrom(pth);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+nm+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");PlayerT=T("Terraria.Player");ItemT=T("Terraria.Item");UR=T("Terraria.Utilities.UnifiedRandom");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var inst=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(inst);SS(MainT,"instance",inst);SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{42}));
  MainT.GetMethod("Initialize_TileAndNPCData1",F).Invoke(null,null);MainT.GetMethod("Initialize_TileAndNPCData2",F).Invoke(null,null);
  TexAssets=T("Terraria.GameContent.TextureAssets");AssetT=Field(TexAssets,"Item").FieldType.GetElementType();
  {var arr=(Array)GS(TexAssets,"Item");for(int i=0;i<arr.Length;i++)arr.SetValue(MakeAsset("Item:"+i,20,26),i);}
  {var gvm=Field(MainT,"GameViewMatrix");var m=RuntimeHelpers.GetUninitializedObject(gvm.FieldType);S(m,"_overrideSystemViewport",true);S(m,"_zoom",Vector2.One);gvm.SetValue(null,m);SS(MainT,"screenWidth",1920);SS(MainT,"screenHeight",1080);}
  // a small empty world (air tiles), so tile-target code in ItemCheck reads real, inactive Tile objects
  {var tf=Field(MainT,"tile");var tt=tf.FieldType.GetElementType();var arr=Array.CreateInstance(tt,200,200);for(int x=0;x<200;x++)for(int y=0;y<200;y++)arr.SetValue(Activator.CreateInstance(tt),x,y);tf.SetValue(null,arr);
   SS(MainT,"maxTilesX",200);SS(MainT,"maxTilesY",200);SS(PlayerT,"tileTargetX",100);SS(PlayerT,"tileTargetY",100);}
  SS(MainT,"gameMenu",false);SS(T("Terraria.Lighting"),"_activeEngine",engine);
  var dust=(Array)GS(MainT,"dust");for(int k=0;k<dust.Length;k++)dust.SetValue(Activator.CreateInstance(T("Terraria.Dust")),k);
  foreach(var (fld,ty) in new[]{("npc","Terraria.NPC"),("projectile","Terraria.Projectile"),("item","Terraria.Item"),("gore","Terraria.Gore"),("combatText","Terraria.CombatText")}){var arr=(Array)GS(MainT,fld);for(int k=0;k<arr.Length;k++)if(arr.GetValue(k)==null)arr.SetValue(Activator.CreateInstance(arr.GetType().GetElementType()),k);}
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("POTIONBUFFS-FEAS");
   int itemCount=Convert.ToInt32(T("Terraria.ID.ItemID").GetField("Count").GetValue(null));
   for(int t=1;t<itemCount;t++){object it;try{it=NewItem(t,1);}catch{continue;}int bt=(int)G(it,"buffType");if(bt>0&&(bool)G(it,"consumable"))
     w.WriteLine("I "+t+" buff "+bt+" time "+(int)G(it,"buffTime")+" useTime "+(int)G(it,"useTime")+" useAnim "+(int)G(it,"useAnimation")+" style "+(int)G(it,"useStyle")+" potion "+(bool)G(it,"potion")+" healLife "+(int)G(it,"healLife")+" healMana "+(int)G(it,"healMana")+" maxStack "+(int)G(it,"maxStack")+" mana "+(int)G(it,"mana"));}
   foreach(int ptype in new[]{292,2322}){
    var p=Activator.CreateInstance(PlayerT);((Array)GS(MainT,"player")).SetValue(p,(int)GS(MainT,"myPlayer"));
    var inv=(Array)G(p,"inventory");inv.SetValue(NewItem(ptype,5),0);
    S(p,"controlUseItem",true);S(p,"releaseUseItem",true);S(p,"position",new Vector2(100*16,100*16));
    try{PlayerT.GetMethod("ItemCheck",F,null,Type.EmptyTypes,null).Invoke(p,null);w.WriteLine("OK "+ptype);}catch(Exception e){w.WriteLine("ERR "+ptype+" "+Where(e));}
    var bt=(int[])G(p,"buffType");var bm=(int[])G(p,"buffTime");
    w.WriteLine("S buffs "+string.Join(",",bt.Take(4))+" / "+string.Join(",",bm.Take(4))+" stack "+(int)G(inv.GetValue(0),"stack")+" itemTime "+(int)G(p,"itemTime")+" itemAnim "+(int)G(p,"itemAnimation"));
   }
  }
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("done runtime="+(dn??"not-mono")+" arch="+IntPtr.Size);
 }
}
