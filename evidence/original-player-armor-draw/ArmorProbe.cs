using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
// Runs INSIDE the shipped bundled Mono (physical copy of Terraria.bin.osx launching this assembly) on an unmodified physical
// copy of Terraria.exe. Real Player.PlayerFrame (armor/vanity selection + idle/moving frames), PlayerDrawSet.BoringSetup and
// PlayerDrawLayers.DrawPlayer_13_Leggings / _17_Torso / _21_Head; TextureAssets hold stand-in Asset<Texture2D> objects (identity
// + size only, State = Loaded), Lighting._activeEngine is a recording engine. Text corpus, one case per line (see Emit).
public sealed class RecEngine:Terraria.Graphics.Light.ILightingEngine{
 public Dictionary<(int,int),Vector3> seen=new Dictionary<(int,int),Vector3>();public int salt;
 public Vector3 GetColor(int x,int y){var k=(x,y);if(!seen.TryGetValue(k,out var v)){uint h=(uint)(x*73856093^y*19349663^salt*83492791);float f(int s)=>((h>>s)&1023)/700f;v=new Vector3(f(0),f(10),f(20));if((h&15)==0)v=new Vector3(2f,0.5f,1f);seen[k]=v;}return v;}
 public void Rebuild(){}public void AddLight(int x,int y,Vector3 c){}public void Clear(){}public void ProcessArea(Rectangle a){}
}
static class ArmorProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static StreamWriter w;static Random gen;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object GS(Type t,string n)=>Field(t,n).GetValue(null);static void SS(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static string X32(float f)=>BitConverter.ToUInt32(BitConverter.GetBytes(f),0).ToString("X8");
 static string V(Vector2 v)=>X32(v.X)+" "+X32(v.Y);static string R(Rectangle r)=>r.X+" "+r.Y+" "+r.Width+" "+r.Height;static string C(Color c)=>c.R+" "+c.G+" "+c.B+" "+c.A;
 static Type MainT,AssetT,TexAssets,PlayerT,ItemT,DrawSetT,LayersT,UR;static Dictionary<Texture2D,string> texName=new Dictionary<Texture2D,string>();
 static object MakeAsset(string name,int w,int h){var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
  foreach(var f in typeof(Texture2D).GetFields(F))if(f.Name.Contains("Width"))f.SetValue(tex,w);else if(f.Name.Contains("Height"))f.SetValue(tex,h);
  texName[tex]=name;var a=RuntimeHelpers.GetUninitializedObject(AssetT);
  foreach(var f in AssetT.GetFields(F)){if(f.FieldType==typeof(Texture2D))f.SetValue(a,tex);else if(f.FieldType.IsEnum&&f.FieldType.Name=="AssetState")f.SetValue(a,Enum.Parse(f.FieldType,"Loaded"));else if(f.FieldType==typeof(string))f.SetValue(a,name);}
  return a;}
 static void FillArray(string field,string tag,int w,int h){var arr=(Array)GS(TexAssets,field);for(int i=0;i<arr.Length;i++)arr.SetValue(MakeAsset(tag+":"+i,w,h),i);}
 static Dictionary<int,(int,int)> eyelid=new Dictionary<int,(int,int)>();
 static void FillPlayers(){var arr=(Array)GS(TexAssets,"Players");if(arr==null){int nv=Convert.ToInt32(T("Terraria.ID.PlayerVariantID").GetField("Count").GetValue(null));arr=Array.CreateInstance(AssetT,nv,16);SS(TexAssets,"Players",arr);w.WriteLine("N allocated Players "+nv+"x16");}for(int i=0;i<arr.GetLength(0);i++)for(int j=0;j<arr.GetLength(1);j++){int w=40,h=1120;if(j==15){w=40+2*(i%3);h=168+3*(i%5);eyelid[i]=(w,h);}arr.SetValue(MakeAsset("players:"+i+":"+j,w,h),i,j);}}
 static int[] itemHead,itemBody,itemLeg;static List<int> heads=new List<int>(),bodies=new List<int>(),legs=new List<int>();
 static object NewItem(int type,int stack){var it=Activator.CreateInstance(ItemT);if(type>0){var m=ItemT.GetMethods(F).First(x=>x.Name=="SetDefaults"&&x.GetParameters().Length>0&&x.GetParameters()[0].ParameterType==typeof(int));var ps=m.GetParameters();var av=new object[ps.Length];av[0]=type;for(int i=1;i<ps.Length;i++)av[i]=ps[i].DefaultValue;m.Invoke(it,av);}S(it,"stack",stack);return it;}
 static int Pick(List<int> l)=>l[gen.Next(l.Count)];
 static string Slots(object player){var armor=(Array)G(player,"armor");var sb=new List<string>();for(int i=0;i<armor.Length;i++){var it=armor.GetValue(i);sb.Add((int)G(it,"type")+" "+(int)G(it,"stack")+" "+((bool)G(it,"favorited")?1:0));}
  var lo=(Array)G(player,"Loadouts");foreach(var l in lo){var la=(Array)G(l,"Armor");for(int i=0;i<la.Length;i++){var it=la.GetValue(i);sb.Add((int)G(it,"type")+" "+(int)G(it,"stack")+" "+((bool)G(it,"favorited")?1:0));}}
  return lo.Length+" "+string.Join(" ",sb);}
 static int nextId;
 static void Case(string family,int equipMode,int dir,float grav,bool moving,int legCounter){
  var p=Activator.CreateInstance(PlayerT);
  var armor=(Array)G(p,"armor");for(int i=0;i<armor.Length;i++)armor.SetValue(NewItem(0,0),i);
  var lo=(Array)G(p,"Loadouts");foreach(var l in lo){var la=(Array)G(l,"Armor");for(int i=0;i<la.Length;i++)la.SetValue(NewItem(0,0),i);}
  if(equipMode>=1){armor.SetValue(NewItem(Pick(heads),1),0);armor.SetValue(NewItem(Pick(bodies),1),1);armor.SetValue(NewItem(Pick(legs),1),2);}
  if(equipMode==1&&gen.Next(3)==0)armor.SetValue(NewItem(0,0),gen.Next(3));
  if(equipMode==2){for(int s=0;s<3;s++)if(gen.Next(2)==0)armor.SetValue(NewItem(s==0?Pick(heads):s==1?Pick(bodies):Pick(legs),1),10+s);}
  if(equipMode==3){int s=gen.Next(3);armor.SetValue(NewItem(0,0),s);var la=(Array)G(((Array)lo).GetValue(gen.Next(lo.Length)),"Armor");var it=NewItem(s==0?Pick(heads):s==1?Pick(bodies):Pick(legs),1);S(it,"favorited",gen.Next(4)!=0);la.SetValue(it,s);}
  S(p,"skinVariant",gen.Next(12));S(p,"hair",gen.Next(165));S(p,"direction",dir);S(p,"gravDir",grav);
  S(p,"position",gen.Next(25)==0?new Vector2(-gen.Next(1,400)-(float)gen.NextDouble(),-gen.Next(1,400)-(float)gen.NextDouble()):new Vector2(gen.Next(200,8000)*16+(float)gen.NextDouble()*16,gen.Next(100,2000)*16+(float)gen.NextDouble()*16));
  bool jump=moving&&gen.Next(3)==0;S(p,"velocity",moving?new Vector2(gen.Next(2)==0?3.1f:-2.7f,jump?(gen.Next(2)==0?-4.5f:3.2f):0):Vector2.Zero);S(p,"legFrameCounter",(double)legCounter);
  Color RC()=>new Color(gen.Next(256),gen.Next(256),gen.Next(256));
  S(p,"hairColor",RC());S(p,"skinColor",RC());S(p,"eyeColor",RC());S(p,"shirtColor",RC());S(p,"underShirtColor",RC());S(p,"pantsColor",RC());S(p,"shoeColor",RC());
  S(p,"immuneAlpha",gen.Next(5)==0?gen.Next(0,200):0);S(p,"shimmerTransparency",gen.Next(8)==0?(float)gen.NextDouble():0f);S(p,"skinDyePacked",gen.Next(4)==0?gen.Next(1,30):0);
  S(p,"invis",gen.Next(12)==0);S(p,"lastVisualizedSelectedItem",NewItem(0,0));
  ((Array)GS(MainT,"player")).SetValue(p,(int)GS(MainT,"myPlayer"));
  string err=null;try{PlayerT.GetMethod("PlayerFrame",F,null,Type.EmptyTypes,null).Invoke(p,null);}catch(TargetInvocationException e){err="PlayerFrame:"+e.InnerException.GetType().Name+":"+e.InnerException.Message.Replace(' ','_');}
  if(family=="direct-head"&&err==null){int hc=Convert.ToInt32(GS(T("Terraria.ID.ArmorIDs+Head"),"Count"));S(p,"head",gen.Next(2)==0?(gen.Next(2)==0?274:277):gen.Next(1,hc));}
  if(family=="direct-body"&&err==null){var nf=(bool[])GS(T("Terraria.ID.ArmorIDs+Body+Sets"),"UsesNewFramingCode");var old=Enumerable.Range(1,nf.Length-1).Where(i=>!nf[i]).ToArray();S(p,"body",old[gen.Next(old.Length)]);}
  // snapshot of the player BEFORE BoringSetup (BoringSetup mutates part positions / headRotation)
  string pl=string.Join(" ",new object[]{V((Vector2)G(p,"position")),(int)G(p,"width"),(int)G(p,"height"),(int)G(p,"direction"),X32((float)G(p,"gravDir")),(int)G(p,"skinVariant"),(int)G(p,"hair"),
   (int)G(p,"head"),(int)G(p,"body"),(int)G(p,"legs"),(int)G(p,"cHead"),(int)G(p,"cBody"),(int)G(p,"cLegs"),(bool)G(p,"wearsRobe")?1:0,(bool)G(p,"invis")?1:0,(bool)G(p,"dead")?1:0,
   R((Rectangle)G(p,"bodyFrame")),R((Rectangle)G(p,"legFrame")),V((Vector2)G(p,"bodyPosition")),V((Vector2)G(p,"legPosition")),V((Vector2)G(p,"headPosition")),
   X32((float)G(p,"bodyRotation")),X32((float)G(p,"legRotation")),X32((float)G(p,"headRotation")),(int)G(p,"immuneAlpha"),X32((float)G(p,"shimmerTransparency")),(byte)G(p,"hairDye"),(int)G(p,"skinDyePacked"),
   C((Color)G(p,"hairColor")),C((Color)G(p,"skinColor")),C((Color)G(p,"eyeColor")),C((Color)G(p,"shirtColor")),C((Color)G(p,"underShirtColor")),C((Color)G(p,"pantsColor")),C((Color)G(p,"shoeColor")),
   (int)PlayerEyeFrame(p),(sbyte)G(p,"shoe"),(sbyte)G(p,"face"),(sbyte)G(p,"faceHead"),(sbyte)G(p,"faceMask"),(sbyte)G(p,"beard"),(sbyte)G(p,"front"),(sbyte)G(p,"handon"),(sbyte)G(p,"handoff"),(int)G(p,"coat")});
  var ppos=(Vector2)G(p,"position");var screen=new Vector2(ppos.X-gen.Next(300,900)+(float)gen.NextDouble(),ppos.Y-gen.Next(200,500)+(float)gen.NextDouble());
  bool menu=gen.Next(12)==0;SS(MainT,"gameMenu",menu);float bright=gen.Next(4)==0?0.6f+(float)gen.NextDouble()*0.6f:1f;SS(T("Terraria.Lighting"),"<GlobalBrightness>k__BackingField",bright);
  SS(MainT,"screenPosition",screen);engine.seen.Clear();engine.salt=gen.Next();SS(T("Terraria.Lighting"),"_activeEngine",engine);
  float shadow=gen.Next(6)==0?(float)gen.NextDouble():0f;var drawPos=(Vector2)G(p,"position")+(gen.Next(3)==0?new Vector2((float)gen.NextDouble()*4-2,(float)gen.NextDouble()*4-2):Vector2.Zero);
  int seed=gen.Next();SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{seed}));
  var list=new List<Terraria.DataStructures.DrawData>();object ds=Activator.CreateInstance(DrawSetT);string cmds="";
  if(err==null){try{DrawSetT.GetMethod("BoringSetup",F).Invoke(ds,new object[]{p,list,new List<int>(),new List<int>(),drawPos,shadow,0f,Vector2.Zero,null});
    var a=new object[]{ds};var counts=new List<int>();
    foreach(var m in new[]{"DrawPlayer_13_Leggings","DrawPlayer_17_Torso","DrawPlayer_21_Head"}){LayersT.GetMethod(m,F).Invoke(null,a);counts.Add(list.Count);}
    cmds=string.Join(",",counts)+" "+list.Count+" "+string.Join(" ",list.Select(DD));
   }catch(TargetInvocationException e){err="Draw:"+e.InnerException.GetType().Name+":"+(e.InnerException.Message??"").Replace(' ','_');}}
  var rnd=GS(MainT,"rand");double after=(double)UR.GetMethod("NextDouble").Invoke(rnd,null);
  var lights=string.Join(" ",engine.seen.Select(kv=>kv.Key.Item1+" "+kv.Key.Item2+" "+X32(kv.Value.X)+" "+X32(kv.Value.Y)+" "+X32(kv.Value.Z)));
  w.WriteLine("C "+(nextId++)+" "+family+" | "+Slots(p)+" | "+pl+" | "+V(screen)+" "+V(drawPos)+" "+X32(shadow)+" "+X32((float)GS(T("Terraria.Lighting"),"<GlobalBrightness>k__BackingField"))+" "+seed+" "+(menu?1:0)+" | "+engine.seen.Count+" "+lights+" | "+(err??("ok "+cmds))+" | "+BitConverter.DoubleToInt64Bits(after).ToString("X16"));
 }
 static int PlayerEyeFrame(object p){var eh=G(p,"eyeHelper");return (int)eh.GetType().GetProperty("EyeFrameToShow",F).GetValue(eh,null);}
 static string DD(Terraria.DataStructures.DrawData d){var sr=d.sourceRect.HasValue?("1 "+R(d.sourceRect.Value)):"0 0 0 0 0";
  return string.Join(";",new string[]{d.texture==null?"null":(texName.TryGetValue(d.texture,out var n)?n:"unknown"),V(d.position),sr.Replace(' ',';'),C(d.color).Replace(' ',';'),X32(d.rotation),V(d.origin),V(d.scale),((int)d.effect).ToString(),d.shader.ToString()}).Replace(' ',';');}
 static RecEngine engine=new RecEngine();
 static void Main(string[] args){
  var root=AppDomain.CurrentDomain.BaseDirectory;
  AppDomain.CurrentDomain.AssemblyResolve+=(o,e)=>{var nm=new AssemblyName(e.Name).Name;var pth=Path.Combine(root,nm+".dll");if(File.Exists(pth))return Assembly.LoadFrom(pth);
   if(game!=null){var res=game.GetManifestResourceNames().FirstOrDefault(r=>r.EndsWith("."+nm+".dll"));if(res!=null){using(var s=game.GetManifestResourceStream(res)){var b=new byte[s.Length];s.Read(b,0,b.Length);return Assembly.Load(b);}}}return null;};
  game=Assembly.LoadFrom(Path.Combine(root,"Terraria.exe"));
  MainT=T("Terraria.Main");PlayerT=T("Terraria.Player");ItemT=T("Terraria.Item");DrawSetT=T("Terraria.DataStructures.PlayerDrawSet");LayersT=T("Terraria.DataStructures.PlayerDrawLayers");UR=T("Terraria.Utilities.UnifiedRandom");
  SS(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  TexAssets=T("Terraria.GameContent.TextureAssets");AssetT=Field(TexAssets,"ArmorHead").FieldType.GetElementType();
  var inst=RuntimeHelpers.GetUninitializedObject(MainT);GC.SuppressFinalize(inst);SS(MainT,"instance",inst);SS(MainT,"rand",Activator.CreateInstance(UR,new object[]{42}));
  MainT.GetMethod("Initialize_TileAndNPCData1",F).Invoke(null,null);MainT.GetMethod("Initialize_TileAndNPCData2",F).Invoke(null,null);
  gen=new Random(int.Parse(args[1]));
  using(w=new StreamWriter(new FileStream(args[0],FileMode.CreateNew))){
   w.WriteLine("ARMORCAP1");
   // stand-in textures for every TextureAssets array the methods index
   foreach(var f in TexAssets.GetFields(F)){if(f.FieldType.IsArray&&f.FieldType.GetElementType()==AssetT&&f.FieldType.GetArrayRank()==1){var arr=(Array)f.GetValue(null);if(arr==null){w.WriteLine("N null-array "+f.Name);continue;}for(int i=0;i<arr.Length;i++)arr.SetValue(MakeAsset(f.Name+":"+i,40,1120),i);}}
   FillPlayers();
   foreach(var f in AssetT.GetFields(F))w.WriteLine("N assetField "+f.FieldType.Name+" "+f.Name);
   // item equip slots (Item.SetDefaults) for every item id
   int itemCount=Convert.ToInt32(T("Terraria.ID.ItemID").GetField("Count").GetValue(null));
   var sb=new List<string>();for(int t=1;t<itemCount;t++){object it;try{it=NewItem(t,1);}catch(Exception ex){var ie=(ex as TargetInvocationException)?.InnerException??ex;if(t<3)w.WriteLine("N setdefaults-error "+t+" "+ie.GetType().Name+" "+(ie.Message??"").Replace(' ','_')+" "+(ie.StackTrace??"").Replace('\n','|').Replace(' ','_').Substring(0,Math.Min(600,(ie.StackTrace??"").Length)));sb.Add(t+" E");continue;}
    int h=(int)G(it,"headSlot"),b=(int)G(it,"bodySlot"),l=(int)G(it,"legSlot");if(h>=0)heads.Add(t);if(b>=0)bodies.Add(t);if(l>=0)legs.Add(t);if(h>=0||b>=0||l>=0)sb.Add(t+" "+h+" "+b+" "+l);}
   w.WriteLine("H itemSlots "+sb.Count+" "+string.Join(" ",sb));
   string Bits(bool[] a)=>new string(a.Select(x=>x?'1':'0').ToArray());
   var hs=T("Terraria.ID.ArmorIDs+Head+Sets");var bs=T("Terraria.ID.ArmorIDs+Body+Sets");var fs=T("Terraria.ID.ArmorIDs+Face+Sets");var isets=T("Terraria.ID.ItemID+Sets");
   w.WriteLine("H counts "+GS(T("Terraria.ID.ArmorIDs+Head"),"Count")+" "+GS(T("Terraria.ID.ArmorIDs+Body"),"Count")+" "+GS(T("Terraria.ID.ArmorIDs+Legs"),"Count"));
   w.WriteLine("H usesNewFramingCode "+Bits((bool[])GS(bs,"UsesNewFramingCode")));w.WriteLine("H useSkinColor "+Bits((bool[])GS(hs,"UseSkinColor")));
   w.WriteLine("H hidesHead "+Bits((bool[])GS(hs,"HidesHead")));w.WriteLine("H facePreventHairDraw "+Bits((bool[])GS(fs,"PreventHairDraw")));
   w.WriteLine("H maleVariant "+Bits((bool[])GS(T("Terraria.ID.PlayerVariantID+Sets"),"Male")));w.WriteLine("H dualEquipArmor "+Bits((bool[])GS(isets,"DualEquipArmor")));
   w.WriteLine("H accessoryIncompatibilityType "+string.Join(",",(int[])GS(isets,"AccessoryIncompatibilityType")));
   w.WriteLine("H offsetsPlayerHeadgear "+string.Join(",",((Vector2[])GS(MainT,"OffsetsPlayerHeadgear")).Select(v=>X32(v.X)+":"+X32(v.Y))));
   w.WriteLine("H eyelid "+string.Join(",",eyelid.OrderBy(k=>k.Key).Select(k=>k.Key+":"+k.Value.Item1+":"+k.Value.Item2)));
   int n=int.Parse(args.Length>2?args[2]:"400");
   for(int k=0;k<n;k++){foreach(var dir in new[]{1,-1})foreach(var moving in new[]{false,true}){int mode=k%4;
     Case(mode==0?"bare":mode==1?"armor":mode==2?"vanity":"loadout-share",mode,dir,gen.Next(10)==0?-1f:1f,moving,gen.Next(0,60));}}
   for(int k=0;k<n/4;k++){foreach(var dir in new[]{1,-1})foreach(var moving in new[]{false,true})Case("direct-head",k%2==0?0:1,dir,gen.Next(10)==0?-1f:1f,moving,gen.Next(0,60));}
   for(int k=0;k<n/4;k++){foreach(var dir in new[]{1,-1})foreach(var moving in new[]{false,true})Case("direct-body",k%2==0?0:1,dir,gen.Next(10)==0?-1f:1f,moving,gen.Next(0,60));}
   w.WriteLine("Z "+nextId);}
  var rt=Type.GetType("Mono.Runtime");var dn=rt?.GetMethod("GetDisplayName",BindingFlags.NonPublic|BindingFlags.Static)?.Invoke(null,null);
  Console.WriteLine("captured "+nextId+" cases; runtime="+(dn??"not-mono")+" arch="+IntPtr.Size);
 }
}
