using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Runs INSIDE the shipped bundled Mono (APFS clone of Terraria.bin.osx launching this assembly) on an unmodified clone of
// Terraria.exe. Nothing in the game is patched. Per frame the probe calls the REAL Player.ResetEffects, clears buffImmune
// (Player.Update IL_225a..2276), calls the REAL Player.UpdateBuffs(0), runs the Update expiry loop IL_23c5..2406 and the
// immunity loop IL_3361..33a3 with the REAL Player.DelBuff, then the REAL Player.ItemCheck(). Direct AddBuff cases call the
// REAL Player.AddBuff. Lighting._activeEngine is a recording ILightingEngine (Lighting.AddLight itself is real).
// Output: text corpus, one record per line (see the writers below).
public sealed class RecEngine:Terraria.Graphics.Light.ILightingEngine{
 public List<string> adds=new List<string>();
 public Vector3 GetColor(int x,int y)=>Vector3.Zero;
 public void Rebuild(){}public void AddLight(int x,int y,Vector3 c){adds.Add(x+":"+y+":"+PotionBuffProbe.X32(c.X)+":"+PotionBuffProbe.X32(c.Y)+":"+PotionBuffProbe.X32(c.Z));}public void Clear(){}public void ProcessArea(Rectangle a){}
}
static class PotionBuffProbe{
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
 // in-scope buffs (effects transcribed) and potion items
 static readonly int[] Effect={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,23,24,104,109};
 static readonly int[] PotionBuff={1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,104,109};
 static readonly int[] Potions={288,289,290,291,292,293,294,295,296,297,298,299,300,301,302,303,304,305,2322,2327};
 static readonly string[] IntStats={"statDefense","lifeRegen"};
 static readonly string[] FloatStats={"moveSpeed","magicDamage","thorns","arrowDamage","pickSpeed","lavaOpacity"};
 static readonly string[] BoolStats={"lavaImmune","fireWalk","gills","manaRegenBuff","slowFall","findTreasure","invis","nightVision","enemySpawns","waterWalk","archery","detectCreature","gravControl","ignoreWater","accFlipper","noItems","cursed","onFire","luckNeedsSync"};
 static int buffCount;
 static string Slots(object p){var bt=(int[])G(p,"buffType");var bm=(int[])G(p,"buffTime");return string.Join(",",bt.Select((t,i)=>t+":"+bm[i]));}
 static string Stats(object p){var imm=(bool[])G(p,"buffImmune");
  return string.Join(" ",IntStats.Select(n=>((int)G(p,n)).ToString()))+" "+string.Join(" ",FloatStats.Select(n=>X32((float)G(p,n))))+" "
   +string.Join("",BoolStats.Select(n=>(bool)G(p,n)?"1":"0"))+" "+string.Join("",Enumerable.Range(0,imm.Length).Where(i=>imm[i]).Select(i=>i+";"))+"_ "+(byte)G(p,"oldLuckPotion")+" "+(byte)G(p,"luckPotion");}
 static string Use(object p){var it=((Array)G(p,"inventory")).GetValue(0);
  return string.Join(" ",new object[]{(int)G(p,"itemAnimation"),(int)G(p,"itemAnimationMax"),(int)G(p,"itemTime"),(int)G(p,"itemTimeMax"),(int)G(p,"reuseDelay"),
   (bool)G(p,"controlUseItem")?1:0,(bool)G(p,"releaseUseItem")?1:0,(bool)G(p,"pendingItemReuse")?1:0,(bool)G(p,"lastItemUseAttemptSuccess")?1:0,(int)G(p,"altFunctionUse"),(int)G(it,"type"),(int)G(it,"stack")});}
 static object NewPlayer(){var p=Activator.CreateInstance(PlayerT);((Array)GS(MainT,"player")).SetValue(p,(int)GS(MainT,"myPlayer"));return p;}
 static void RandomSlots(object p,int[] pool,int count,Func<int> time){var bt=(int[])G(p,"buffType");var bm=(int[])G(p,"buffTime");var used=new HashSet<int>();
  for(int i=0;i<count&&i<bt.Length&&used.Count<pool.Length;i++){int t;do t=pool[gen.Next(pool.Length)];while(used.Contains(t));used.Add(t);bt[i]=t;bm[i]=time();}}
 static int BuffTime(){int r=gen.Next(10);return r<3?gen.Next(1,6):r<6?gen.Next(6,120):r<9?gen.Next(120,40000):gen.Next(40000,200000);}
 static void Garbage(object p){foreach(var n in IntStats)S(p,n,gen.Next(-50,50));foreach(var n in FloatStats)if(n!="lavaOpacity")S(p,n,(float)(gen.NextDouble()*3-1));
  foreach(var n in BoolStats)if(n!="luckNeedsSync")S(p,n,gen.Next(2)==0);var imm=(bool[])G(p,"buffImmune");for(int i=0;i<imm.Length;i++)imm[i]=gen.Next(40)==0;}
 static string Inv(MethodInfo m,object o,params object[] a){try{m.Invoke(o,a);return null;}catch(Exception e){return Where(e);}}
 static int nextId;
 // one frame of the Player.Update slice; returns false (and writes E) on a native exception
 static bool Frame(object p,int id,int frame,bool ctrl){
  string err=Inv(mReset,p);var imm=(bool[])G(p,"buffImmune");
  if(err==null){for(int i=0;i<imm.Length;i++)imm[i]=false;engine.adds.Clear();err=Inv(mUpdateBuffs,p,0);}
  if(err!=null){w.WriteLine("E "+id+" "+frame+" "+err);return false;}
  string lights=engine.adds.Count+(engine.adds.Count>0?" "+string.Join(" ",engine.adds):"");
  string stats=Stats(p),s1=Slots(p);
  var bt=(int[])G(p,"buffType");var bm=(int[])G(p,"buffTime");
  for(int i=0;i<44;i++)if(bt[i]>0&&bm[i]<=0)mDelBuff.Invoke(p,new object[]{i});
  for(int i=0;i<44;i++)if(bt[i]>0&&bm[i]>0&&imm[bt[i]])mDelBuff.Invoke(p,new object[]{i});
  string s2=Slots(p);
  S(p,"controlUseItem",ctrl);engine.adds.Clear();err=Inv(mItemCheck,p);if(err!=null){w.WriteLine("E "+id+" "+frame+" "+err);return false;}
  w.WriteLine("F "+id+" "+frame+" "+(ctrl?1:0)+" | "+stats+" | "+lights+" | "+s1+" | "+s2+" | "+Use(p)+" | "+Slots(p)+" | "+engine.adds.Count);
  return true;}
 static void Header(object p,string family,int seed,int potion,int stack){
  var pos=(Vector2)G(p,"position");
  w.WriteLine("C "+nextId+" "+family+" "+seed+" "+potion+" "+stack+" | "+X32(pos.X)+" "+X32(pos.Y)+" "+(int)G(p,"width")+" "+(int)G(p,"height")+" "+((bool)GS(MainT,"gamePaused")?1:0)+" | "+Slots(p)+" | "+Use(p)+" | "+Stats(p));}
 static void SetupFrameCase(object p,int potion,int stack){
  var inv=(Array)G(p,"inventory");inv.SetValue(potion>0?NewItem(potion,stack):NewItem(0,0),0);
  int r=gen.Next(30);S(p,"position",r==0?new Vector2(-gen.Next(1,3000)-(float)gen.NextDouble(),-gen.Next(1,3000)-(float)gen.NextDouble()):new Vector2(gen.Next(16,3100)+(float)gen.NextDouble()*(r<10?1f:0.03125f),gen.Next(16,3100)+(float)gen.NextDouble()));
  if(gen.Next(8)==0)S(p,"width",gen.Next(1,40));if(gen.Next(8)==0)S(p,"height",gen.Next(1,60));
  SS(MainT,"gamePaused",gen.Next(12)==0);
  S(p,"lavaOpacity",gen.Next(4)==0?1f:(float)(gen.NextDouble()*1.4));S(p,"oldLuckPotion",(byte)(gen.Next(3)==0?gen.Next(1,4):0));S(p,"luckNeedsSync",gen.Next(5)==0);
  S(p,"releaseUseItem",gen.Next(3)!=0);S(p,"lastItemUseAttemptSuccess",gen.Next(2)==0);
  if(gen.Next(6)==0){S(p,"itemAnimation",gen.Next(0,20));S(p,"itemTime",gen.Next(0,20));S(p,"itemAnimationMax",gen.Next(0,20));S(p,"itemTimeMax",gen.Next(0,20));}
  if(gen.Next(8)==0)S(p,"reuseDelay",gen.Next(0,6));if(gen.Next(20)==0)S(p,"altFunctionUse",gen.Next(0,3));
  Garbage(p);}
 static void FrameCase(string family){
  int seed=gen.Next();SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{seed}));
  var p=NewPlayer();bool tick=family=="tick";
  int potion=tick&&gen.Next(2)==0?0:Potions[gen.Next(Potions.Length)];int stack=potion==0?0:gen.Next(4)==0?1:gen.Next(1,6);
  RandomSlots(p,tick?Effect:(gen.Next(3)==0?Effect:PotionBuff),gen.Next(4)==0?0:gen.Next(1,tick?22:12),BuffTime);
  SetupFrameCase(p,potion,stack);
  Header(p,family,seed,potion,stack);int id=nextId++;
  int frames=tick?gen.Next(40,160):gen.Next(30,110);int mode=gen.Next(4);int period=gen.Next(1,4);bool ctrl=false;
  for(int f=0;f<frames;f++){
   if(tick)ctrl=gen.Next(4)==0;else if(mode==0)ctrl=true;else if(mode==1)ctrl=(f/period)%2==0;else if(mode==2){if(gen.Next(6)==0)ctrl=!ctrl;}else ctrl=gen.Next(2)==0;
   if(!Frame(p,id,f,ctrl))break;}
 }
 static void AddBuffCase(){
  int seed=gen.Next();SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{seed}));
  var p=NewPlayer();int fill=gen.Next(5);int count=fill==0?44:fill==1?gen.Next(40,44):gen.Next(0,44);
  var pool=Enumerable.Range(1,buffCount-1).ToArray();
  if(gen.Next(3)==0)RandomSlots(p,PotionBuff.Concat(new[]{20,21,22,23,24,25,30,31,32,33,39,44,46,47,69,70,94,103,148,149,153,156,164,169}).ToArray(),count,BuffTime);else RandomSlots(p,pool,count,BuffTime);
  var bm=(int[])G(p,"buffTime");if(gen.Next(5)==0){for(int k=0;k<3;k++)bm[gen.Next(44)]=gen.Next(-3,1);}
  w.WriteLine("C "+nextId+" addbuff "+seed+" 0 0 | - | "+Slots(p)+" | - | -");int id=nextId++;
  int calls=gen.Next(1,5);var imm=(bool[])G(p,"buffImmune");
  for(int c=0;c<calls;c++){
   int type=gen.Next(8)==0?(gen.Next(2)==0?23:24):PotionBuff[gen.Next(PotionBuff.Length)];
   var bt=(int[])G(p,"buffType");if(gen.Next(3)==0){var present=bt.Where(t=>PotionBuff.Contains(t)||t==23||t==24).ToArray();if(present.Length>0)type=present[gen.Next(present.Length)];}
   int time=gen.Next(4)==0?gen.Next(1,50):gen.Next(4)==0?(bt.Contains(type)?bm[Array.IndexOf(bt,type)]+gen.Next(-2,3):gen.Next(1,90000)):gen.Next(1,250000);
   bool quiet=gen.Next(5)==0,dc=gen.Next(3)==0,im=gen.Next(10)==0;
   for(int i=0;i<imm.Length;i++)imm[i]=false;imm[type]=im;S(p,"deadCellsPotionStation",dc);
   string err=Inv(mAddBuff,p,type,time,quiet);
   w.WriteLine("A "+id+" "+c+" "+type+" "+time+" "+(quiet?1:0)+" "+(dc?1:0)+" "+(im?1:0)+" | "+(err??"ok")+" | "+Slots(p));}
 }
 static void FullDrinkCase(){
  int seed=gen.Next();SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{seed}));
  var p=NewPlayer();int potion=Potions[gen.Next(Potions.Length)];
  var debuff=(Array)GS(MainT,"debuff");
  var pool=gen.Next(2)==0?Enumerable.Range(1,buffCount-1).ToArray():Enumerable.Range(1,buffCount-1).Where(t=>gen.Next(4)==0||(bool)debuff.GetValue(t)).ToArray();
  RandomSlots(p,pool,gen.Next(3)==0?gen.Next(40,44):44,BuffTime);
  SetupFrameCase(p,potion,gen.Next(1,4));S(p,"itemAnimation",0);S(p,"itemTime",0);S(p,"reuseDelay",0);S(p,"releaseUseItem",true);S(p,"altFunctionUse",0);
  var imm=(bool[])G(p,"buffImmune");for(int i=0;i<imm.Length;i++)imm[i]=false;S(p,"noItems",false);S(p,"deadCellsPotionStation",gen.Next(3)==0);
  Header(p,"fulldrink",seed,potion,0);int id=nextId++;
  S(p,"controlUseItem",true);engine.adds.Clear();string err=Inv(mItemCheck,p);
  if(err!=null){w.WriteLine("E "+id+" 0 "+err);return;}
  w.WriteLine("D "+id+" "+((bool)G(p,"deadCellsPotionStation")?1:0)+" | "+Use(p)+" | "+Slots(p)+" | "+engine.adds.Count);
 }
 static string Bits(Array a)=>new string(a.Cast<bool>().Select(x=>x?'1':'0').ToArray());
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
  {var tf=Field(MainT,"tile");var tt=tf.FieldType.GetElementType();var arr=Array.CreateInstance(tt,200,200);for(int x=0;x<200;x++)for(int y=0;y<200;y++)arr.SetValue(Activator.CreateInstance(tt),x,y);tf.SetValue(null,arr);
   SS(MainT,"maxTilesX",200);SS(MainT,"maxTilesY",200);SS(PlayerT,"tileTargetX",100);SS(PlayerT,"tileTargetY",100);}
  SS(MainT,"gameMenu",false);SS(T("Terraria.Lighting"),"_activeEngine",engine);
  buffCount=Convert.ToInt32(T("Terraria.ID.BuffID").GetField("Count").GetValue(null));
  gen=new Random(int.Parse(args[1]));
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("POTIONBUFFS1");
   var sets=T("Terraria.ID.BuffID+Sets");
   w.WriteLine("H env netMode="+GS(MainT,"netMode")+" myPlayer="+GS(MainT,"myPlayer")+" maxBuffs="+GS(PlayerT,"maxBuffs")+" buffCount="+buffCount+" expertMode="+MainT.GetProperty("expertMode",F).GetValue(null)+" dontStarveWorld="+GS(MainT,"dontStarveWorld")+" ManaV2="+GS(T("Terraria.Testing.DebugOptions"),"ManaV2"));
   foreach(var n in new[]{"debuff","lightPet","vanityPet","meleeBuff","pvpBuff"})w.WriteLine("H main."+n+" "+Bits((Array)GS(MainT,n)));
   foreach(var n in new[]{"IsFedState","TimeLeftDoesNotDecrease","BuffTimeIsExtendedByDeadCellsPotionStationBuff","BuffTimeIsExtendedWithGameDifficulty"})w.WriteLine("H sets."+n+" "+Bits((Array)GS(sets,n)));
   foreach(var n in new[]{"AddBuffTimeAdditivelyToCap","MountType"})w.WriteLine("H sets."+n+" "+string.Join(",",(int[])GS(sets,n)));
   {var fc=(Array)GS(T("Terraria.ID.ItemID+Sets"),"ForceConsumption");var dp=(Array)GS(T("Terraria.ID.ItemID+Sets"),"DrinkParticleColors");
    foreach(int t in Potions){var it=NewItem(t,1);w.WriteLine("H item "+t+" "+string.Join(" ",new object[]{(int)G(it,"buffType"),(int)G(it,"buffTime"),(int)G(it,"useTime"),(int)G(it,"useAnimation"),(int)G(it,"useStyle"),
     (bool)G(it,"consumable")?1:0,(bool)G(it,"autoReuse")?1:0,(int)G(it,"reuseDelay"),(int)G(it,"shoot"),(int)G(it,"mana"),(bool)G(it,"potion")?1:0,(int)G(it,"healLife"),(int)G(it,"healMana"),(short)G(it,"hairDye"),
     (bool)G(it,"melee")?1:0,(bool)G(it,"summon")?1:0,(bool)G(it,"ranged")?1:0,(int)G(it,"createTile"),(int)G(it,"createWall"),(bool)G(it,"channel")?1:0,(int)G(it,"damage"),(int)G(it,"pick"),(int)G(it,"axe"),(int)G(it,"hammer"),(int)G(it,"mountType"),
     (int)G(it,"fishingPole"),(int)G(it,"tileWand"),(int)G(it,"useAmmo"),(short)G(it,"makeNPC"),(int)G(it,"maxStack"),fc.GetValue(t)==null?"null":fc.GetValue(t).ToString(),dp.GetValue(t)==null?0:((Array)dp.GetValue(t)).Length})+" | "+(G(it,"UseSound")==null?"nosound":"sound"));}}
   int cases=int.Parse(args.Length>2?args[2]:"100");
   for(int k=0;k<cases;k++){FrameCase("drink");FrameCase("tick");AddBuffCase();AddBuffCase();if(k%2==0)FullDrinkCase();}
   w.WriteLine("Z "+nextId);}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured "+nextId+" cases; runtime="+(dn??"not-mono")+" arch="+IntPtr.Size);
 }
}
