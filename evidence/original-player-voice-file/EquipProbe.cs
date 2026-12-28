using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
static class EquipProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 const BindingFlags I=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;
 static Assembly game;static Type main;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);static object Call(object o,string n,params object[] a)=>C(o.GetType(),o,n,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static string Cut(string s,int n)=>s.Length<=n?s:s.Substring(0,n);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 // every primitive instance field of an object, floats as IEEE bits
 static object Prim(object v){switch(v){case bool b:return b;case int i:return i;case byte i:return (int)i;case sbyte i:return (int)i;case short i:return (int)i;case ushort i:return (int)i;case uint i:return (long)i;case long i:return i;case float x:return "f32:"+U(x);case double x:return "f64:"+BitConverter.DoubleToInt64Bits(x);default:return null;}}
 static SortedDictionary<string,object> Dump(object o){var d=new SortedDictionary<string,object>(StringComparer.Ordinal);for(var c=o.GetType();c!=null&&c!=typeof(object);c=c.BaseType)foreach(var f in c.GetFields(I|BindingFlags.DeclaredOnly)){var v=f.GetValue(o);var p=Prim(v);if(p!=null){d[f.Name]=p;continue;}
   if(v is Array a&&a.Rank==1&&a.Length<=80&&a.Length>0&&Prim(a.GetValue(0))!=null)d[f.Name]=a.Cast<object>().Select(Prim).ToArray();
   else if(v!=null&&v.GetType().IsEnum)d[f.Name]=v.ToString();
   else if(v is Vector2 q)d[f.Name]=new object[]{"f32:"+U(q.X),"f32:"+U(q.Y)};}
  return d;}
 static object NewItem(int type,int prefix=0){var it=N(T("Terraria.Item"));Call(it,"SetDefaults",type);if(prefix!=0)Call(it,"Prefix",prefix);return it;}
 static object ItemRow(int id){var it=NewItem(id);var d=Dump(it);var keep=new[]{"type","defense","headSlot","bodySlot","legSlot","accessory","vanity","lifeRegen","expertOnly","wingSlot","shieldSlot","handOnSlot","handOffSlot","backSlot","frontSlot","shoeSlot","waistSlot","neckSlot","faceSlot","balloonSlot","beardSlot","dye","hairDye","mountType","buffType","maxStack","damage","rare","value","manaIncrease","canBePlacedInVanityRegardlessOfConditions","melee","ranged","magic","summon"};
  var r=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in keep)if(d.ContainsKey(k))r[k]=d[k];return r;}
 static object Reflect(object v,int depth){if(v==null)return null;var p=Prim(v);if(p!=null)return p;if(v is string s)return s;if(v.GetType().IsEnum)return v.ToString();if(v is Delegate dl)return dl.Method.Name;if(depth==0)return v.GetType().Name;
  if(v is IDictionary dict){var o=new List<object>();foreach(DictionaryEntry e in dict)o.Add(new[]{Reflect(e.Key,depth-1),Reflect(e.Value,depth-1)});return o;}
  if(v is IEnumerable en){var o=new List<object>();foreach(var e in en)o.Add(Reflect(e,depth-1));return o;}
  var m=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var f in v.GetType().GetFields(I))m[f.Name]=Reflect(f.GetValue(v),depth-1);return m;}
 static object player;
 // ---- character file codec ----
 static object ItemState(object it,bool stack=true){return new{type=(int)G(it,"type"),stack=(int)G(it,"stack"),prefix=Convert.ToInt32(G(it,"prefix")),favorited=(bool)G(it,"favorited")};}
 static object[] Items(object array,int n=-1){var a=(Array)array;return Enumerable.Range(0,n<0?a.Length:n).Select(k=>ItemState(a.GetValue(k))).ToArray();}
 static object PlayerState(object p){
  var loadouts=((Array)G(p,"Loadouts")).Cast<object>().Select(l=>new{armor=Items(G(l,"Armor")),dye=Items(G(l,"Dye")),hide=((bool[])G(l,"Hide")).ToArray()}).ToArray();
  var c=new Func<string,uint>(n=>((Color)G(p,n)).PackedValue);
  return new{name=(string)G(p,"name"),difficulty=Convert.ToInt32(G(p,"difficulty")),armor=Items(G(p,"armor")),dye=Items(G(p,"dye")),miscEquips=Items(G(p,"miscEquips")),miscDyes=Items(G(p,"miscDyes")),
   hideVisibleAccessory=((bool[])G(p,"hideVisibleAccessory")).ToArray(),hideMisc=Convert.ToInt32((byte)T("Terraria.BitsByte").GetMethod("op_Implicit",new[]{T("Terraria.BitsByte")}).Invoke(null,new[]{G(p,"hideMisc")})),
   extraAccessory=(bool)G(p,"extraAccessory"),currentLoadout=(int)G(p,"CurrentLoadoutIndex"),loadouts,voiceVariant=Convert.ToInt32(G(p,"voiceVariant")),voicePitchOffset=U((float)G(p,"voicePitchOffset")),voiceOverride=Convert.ToInt32(G(p,"voiceOverride")),male=(bool)Call(p,"get_Male"),
   inventory=Items(G(p,"inventory"),58),statLife=(int)G(p,"statLife"),statLifeMax=(int)G(p,"statLifeMax"),statMana=(int)G(p,"statMana"),statManaMax=(int)G(p,"statManaMax"),dead=(bool)G(p,"dead"),respawnTimer=(int)G(p,"respawnTimer"),
   hair=(int)G(p,"hair"),skinVariant=Convert.ToInt32(G(p,"skinVariant")),colors=new[]{c("hairColor"),c("skinColor"),c("eyeColor"),c("shirtColor"),c("underShirtColor"),c("pantsColor"),c("shoeColor")},
   buffType=((int[])G(p,"buffType")).ToArray(),buffTime=((int[])G(p,"buffTime")).ToArray(),numberOfDeathsPVE=(int)G(p,"numberOfDeathsPVE"),unlockedBiomeTorches=(bool)G(p,"unlockedBiomeTorches"),ateArtisanBread=(bool)G(p,"ateArtisanBread"),usedArcaneCrystal=(bool)G(p,"usedArcaneCrystal")};}
 static byte[] Crypt(byte[] data,bool encrypt){var key=(byte[])G(T("Terraria.Player"),"ENCRYPTION_KEY");using var aes=System.Security.Cryptography.Aes.Create();aes.Mode=System.Security.Cryptography.CipherMode.CBC;aes.Padding=System.Security.Cryptography.PaddingMode.PKCS7;using var t=encrypt?aes.CreateEncryptor(key,key):aes.CreateDecryptor(key,key);return t.TransformFinalBlock(data,0,data.Length);}
 static string Hex(byte[] b)=>Convert.ToHexString(b).ToLowerInvariant();
 // Asset seam for Player.PlayerFrame (called by LoadPlayer): every item texture is a loaded 32x32 asset
 // object without a GPU resource. The Journey power registry is filled by the game's own Initialize.
 static void SetupFileFixture(){var field=Field(T("Terraria.GameContent.TextureAssets"),"Item");var et=field.FieldType.GetElementType();var a=(Array)field.GetValue(null);if(a==null){a=Array.CreateInstance(et,Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count")));field.SetValue(null,a);}
  var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);S(tex,"<Width>k__BackingField",32);S(tex,"<Height>k__BackingField",32);
  for(int k=0;k<a.Length;k++){var asset=N(et,"Images/Item_"+k);et.GetProperty("Value",F).SetValue(asset,tex);et.GetProperty("State",F).SetValue(asset,Enum.Parse(et.GetProperty("State",F).PropertyType,"Loaded"));a.SetValue(asset,k);}
  var mgr=G(T("Terraria.GameContent.Creative.CreativePowerManager"),"Instance");if(((IDictionary)G(mgr,"_powersById")).Count==0)Call(mgr,"Initialize");FreshPlayer();}
 static string PlayerDir(){var d=Path.Combine(AppContext.BaseDirectory,"players");Directory.CreateDirectory(d);return d;}
 static void SaveReal(object p,string path){var fd=N(T("Terraria.IO.PlayerFileData"),path,false);S(fd,"Metadata",C(T("Terraria.IO.FileMetadata"),null,"FromCurrentSettings",Enum.ToObject(T("Terraria.IO.FileType"),3)));Call(fd,"set_Player",p);C(T("Terraria.Player"),null,"InternalSavePlayerFile",fd);}
 static object LoadReal(string path){var fd=C(T("Terraria.Player"),null,"LoadPlayer",path,false);var p=Call(fd,"get_Player");return new{loadStatus=G(p,"loadStatus").ToString(),state=PlayerState(p)};}
 static object RoundTrip(string name,Action<object> setup){var p=N(T("Terraria.Player"));S(p,"name",name);setup(p);var path=Path.Combine(PlayerDir(),name+".plr");var written=PlayerState(p);SaveReal(p,path);var file=File.ReadAllBytes(path);
  return new{name,fileSize=file.Length,plaintext=Hex(Crypt(file,false)),written,loaded=LoadReal(path)};}
 static void SetSlot(object array,int k,int type,int prefix=0,bool fav=false,int stack=-1){var it=NewItem(type,prefix);S(it,"favorited",fav);if(stack>=0)S(it,"stack",stack);((Array)array).SetValue(it,k);}
 static object FreshPlayer(){var p=N(T("Terraria.Player"));S(p,"whoAmI",0);S(p,"active",true);S(p,"name","Probe");((Array)G(main,"player")).SetValue(p,0);player=p;return p;}
 static void Equip(object p,int slot,int type,int prefix=0){((Array)G(p,"armor")).SetValue(NewItem(type,prefix),slot);}
 static void Tick(object p){Call(p,"ResetEffects");Call(p,"UpdateEquips",0);Call(p,"UpdateArmorSets",0);}
 static SortedDictionary<string,object> Diff(SortedDictionary<string,object> a,SortedDictionary<string,object> b){var d=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in b.Keys){var x=JsonSerializer.Serialize(a.ContainsKey(k)?a[k]:null);var y=JsonSerializer.Serialize(b[k]);if(x!=y)d[k]=new[]{a.ContainsKey(k)?a[k]:null,b[k]};}return d;}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  C(T("Terraria.DataStructures.ArmorSetBonuses"),null,"Initialize");C(T("Terraria.DataStructures.ArmorSetBonuses"),null,"BuildLookup");
  string mode=args[2];
  if(mode=="debug"){
   string Try(string label){try{NewItem(1);return label+": ok";}catch(Exception e){return label+": "+(e.InnerException??e).GetType().Name;}}
   var log=new List<string>{Try("plain")};
   S(T("Terraria.GameContent.ChildSafety"),"Disabled",true);log.Add(Try("childSafety"));
   S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);log.Add(Try("lighting"));
   try{if(G(T("Terraria.ID.TorchID"),"_lights")==null)C(T("Terraria.ID.TorchID"),null,"Initialize");}catch(Exception e){log.Add("torch init "+e.GetType().Name);}log.Add(Try("torch"));
   foreach(var f in T("Terraria.Item").GetFields(BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic))if(!f.FieldType.IsValueType&&f.GetValue(null)==null)log.Add("null static Item."+f.Name);
   foreach(var name in new[]{"Terraria.ID.ItemID+Sets","Terraria.ID.SoundID"}){try{System.Runtime.CompilerServices.RuntimeHelpers.RunClassConstructor(T(name).TypeHandle);log.Add(name+" cctor ok");}catch(Exception e){log.Add(name+" cctor "+(e.InnerException??e).Message);}}
   log.Add(Try("after cctors"));
   try{NewItem(1);}catch(Exception e){log.Add((e.InnerException??e).ToString().Substring(0,700));}
   Console.WriteLine(string.Join("\n",log));File.WriteAllText(args[0],JsonSerializer.Serialize(log));return;
  }
  if(mode=="codec"||mode=="readback"||mode=="loaddebug"||mode=="voice")SetupFileFixture();
  if(mode=="loadhex"){SetupFileFixture();
   var input=JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));var log=new List<string>();
   foreach(var f in input.EnumerateArray()){var plain=Convert.FromHexString(f.GetProperty("plaintext").GetString());
    try{using var ms=new MemoryStream(plain);using var r=new BinaryReader(ms);int release=r.ReadInt32();C(T("Terraria.IO.FileMetadata"),null,"Read",r,Enum.ToObject(T("Terraria.IO.FileType"),3));var fd=N(T("Terraria.IO.PlayerFileData"),"x.plr",false);var p1=N(T("Terraria.Player"));var a=new object[]{fd,p1,r,release,false};
     T("Terraria.Player").GetMethod("Deserialize",F).Invoke(null,a);log.Add("Deserialize ok, consumed "+ms.Position+" of "+plain.Length);try{Call(p1,"PlayerFrame");log.Add("PlayerFrame ok");}catch(Exception e){log.Add("PlayerFrame: "+Cut((e.InnerException??e).ToString(),600));}}
    catch(Exception e){log.Add("Deserialize: "+Cut((e.InnerException??e).ToString(),900));}}
   Console.WriteLine(string.Join("\n",log));File.WriteAllText(args[0],JsonSerializer.Serialize(log));return;
  }
  if(mode=="voice"){
   var fresh=N(T("Terraria.Player"));var ctor=new{voiceVariant=Convert.ToInt32(G(fresh,"voiceVariant")),voicePitchOffset=U((float)G(fresh,"voicePitchOffset")),voiceOverride=Convert.ToInt32(G(fresh,"voiceOverride")),skinVariant=Convert.ToInt32(G(fresh,"skinVariant")),male=(bool)Call(fresh,"get_Male")};
   var skinOnly=N(T("Terraria.Player"));{var fi=Field(skinOnly.GetType(),"skinVariant");fi.SetValue(skinOnly,Convert.ChangeType(4,fi.FieldType));}var afterSkin=new{skinVariant=4,male=(bool)Call(skinOnly,"get_Male"),voiceVariant=Convert.ToInt32(G(skinOnly,"voiceVariant"))};
   var files=new List<object>();
   void Num(object p,string f,int v){var fi=Field(p.GetType(),f);fi.SetValue(p,Convert.ChangeType(v,fi.FieldType));}
   void Voice(object p,int variant,float pitch){Num(p,"voiceVariant",variant);S(p,"voicePitchOffset",pitch);}
   files.Add(RoundTrip("VoiceDefault",p=>{}));
   files.Add(RoundTrip("VoiceTwoHigh",p=>{Voice(p,2,0.3f);Num(p,"skinVariant",0);}));
   files.Add(RoundTrip("VoiceOneFemaleSkin",p=>{Voice(p,1,-0.125f);Num(p,"skinVariant",4);}));
   files.Add(RoundTrip("VoiceThreeLow",p=>{Voice(p,3,-0.75f);Num(p,"skinVariant",5);Num(p,"voiceOverride",3);}));
   files.Add(RoundTrip("VoiceFourMax",p=>{Voice(p,4,1f);var a=G(p,"armor");SetSlot(a,0,92);SetSlot(a,3,285,76,true);S(p,"CurrentLoadoutIndex",2);SetSlot(G(((Array)G(p,"Loadouts")).GetValue(0),"Armor"),1,81,0,true);S(main,"mouseItem",NewItem(148));S(main,"guideItem",NewItem(23));}));
   S(main,"mouseItem",NewItem(0));S(main,"guideItem",NewItem(0));
   files.Add(RoundTrip("VoiceTinyPitchDead",p=>{Voice(p,2,1e-7f);S(p,"dead",true);S(p,"respawnTimer",222);S(p,"statLife",0);}));
   files.Add(RoundTrip("VoiceZero",p=>{Voice(p,0,0.5f);}));
   files.Add(RoundTrip("VoiceSeven",p=>{Voice(p,7,-1f);}));
   files.Add(RoundTrip("VoiceTwoHundred",p=>{Voice(p,200,2.5f);}));
   files.Add(RoundTrip("VoiceNegativePitchBits",p=>{Voice(p,3,BitConverter.UInt32BitsToSingle(0xBF2AAAABu));}));
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],ctor,afterSkin,files});Console.WriteLine("voice: "+files.Count+" real save/load round trips; ctor "+JsonSerializer.Serialize(ctor));return;
  }
  if(mode=="loaddebug"){
   var p0=N(T("Terraria.Player"));S(p0,"name","Dbg");var path0=Path.Combine(PlayerDir(),"Dbg.plr");SaveReal(p0,path0);var plain=Crypt(File.ReadAllBytes(path0),false);
   var log=new List<string>();
   try{using var ms=new MemoryStream(plain);using var r=new BinaryReader(ms);int release=r.ReadInt32();var meta=C(T("Terraria.IO.FileMetadata"),null,"Read",r,Enum.ToObject(T("Terraria.IO.FileType"),3));var fd=N(T("Terraria.IO.PlayerFileData"),path0,false);var p1=N(T("Terraria.Player"));var a=new object[]{fd,p1,r,release,false};
     T("Terraria.Player").GetMethod("Deserialize",F).Invoke(null,a);log.Add("Deserialize ok, consumed "+ms.Position+" of "+plain.Length);try{Call(p1,"PlayerFrame");log.Add("PlayerFrame ok");}catch(Exception e){log.Add("PlayerFrame: "+Cut((e.InnerException??e).ToString(),700));}}
   catch(Exception e){log.Add("Deserialize: "+Cut((e.InnerException??e).ToString(),900));}
   Console.WriteLine(string.Join("\n",log));File.WriteAllText(args[0],JsonSerializer.Serialize(log));return;
  }
  if(mode=="codec"){
   var powers=new List<object>();var mgr=G(T("Terraria.GameContent.Creative.CreativePowerManager"),"Instance");foreach(DictionaryEntry e in (IDictionary)G(mgr,"_powersById"))powers.Add(new{id=Convert.ToInt32(e.Key),type=e.Value.GetType().Name,perPlayer=T("Terraria.GameContent.IPersistentPerPlayerContent").IsInstanceOfType(e.Value),bases=string.Join(">",Enumerable.Range(0,4).Select(k=>{var t=e.Value.GetType();for(int j=0;j<k&&t!=null;j++)t=t.BaseType;return t?.Name;}))});
   var files=new List<object>();
   files.Add(RoundTrip("Bare",p=>{}));
   files.Add(RoundTrip("Copper",p=>{var a=G(p,"armor");SetSlot(a,0,89);SetSlot(a,1,80,0,true);SetSlot(a,2,76);SetSlot(a,3,54,76);SetSlot(a,4,49,65,true);SetSlot(a,5,53);SetSlot(a,7,158,72);SetSlot(a,8,111,80);SetSlot(a,10,264);SetSlot(a,13,159,0,true);SetSlot(a,19,285);
     var d=G(p,"dye");SetSlot(d,0,1007);SetSlot(d,3,1008,0,true);SetSlot(d,9,1009);var m=G(p,"miscEquips");SetSlot(m,0,603);SetSlot(m,1,115);SetSlot(m,2,2343);SetSlot(m,3,2430);SetSlot(m,4,84,0);var md=G(p,"miscDyes");SetSlot(md,0,1010);SetSlot(md,4,1011);
     var hide=(bool[])G(p,"hideVisibleAccessory");hide[0]=true;hide[3]=true;hide[8]=true;hide[9]=true;S(p,"hideMisc",T("Terraria.BitsByte").GetMethod("op_Implicit",new[]{typeof(byte)}).Invoke(null,new object[]{(byte)0x15}));S(p,"extraAccessory",true);S(p,"statLifeMax",200);S(p,"statLife",137);S(p,"statManaMax",80);S(p,"statMana",33);}));
   files.Add(RoundTrip("Loadouts",p=>{var a=G(p,"armor");SetSlot(a,0,92);SetSlot(a,1,83);SetSlot(a,2,79,0,true);SetSlot(a,3,212,68);S(p,"CurrentLoadoutIndex",1);var ls=(Array)G(p,"Loadouts");
     var l0=ls.GetValue(0);SetSlot(G(l0,"Armor"),0,90,0,true);SetSlot(G(l0,"Armor"),1,81);SetSlot(G(l0,"Armor"),4,216,62);SetSlot(G(l0,"Dye"),1,1012);((bool[])G(l0,"Hide"))[4]=true;((bool[])G(l0,"Hide"))[9]=true;
     var l2=ls.GetValue(2);SetSlot(G(l2,"Armor"),2,896,0,true);SetSlot(G(l2,"Armor"),13,285,0,true);SetSlot(G(l2,"Dye"),9,1013,0,true);((bool[])G(l2,"Hide"))[0]=true;
     var inv=G(p,"inventory");SetSlot(inv,0,3509);SetSlot(inv,1,9,0,true,250);SetSlot(inv,49,8,0,false,77);SetSlot(inv,50,71,0,false,42);S(main,"mouseItem",NewItem(148));S(main,"guideItem",NewItem(23));S(main,"reforgeItem",NewItem(4,81));}));
   S(main,"mouseItem",NewItem(0));S(main,"guideItem",NewItem(0));S(main,"reforgeItem",NewItem(0));
   files.Add(RoundTrip("Dead",p=>{var a=G(p,"armor");SetSlot(a,0,727);SetSlot(a,1,728);SetSlot(a,2,729);SetSlot(a,9,193);S(p,"dead",true);S(p,"respawnTimer",431);S(p,"statLife",0);S(p,"CurrentLoadoutIndex",2);((int[])G(p,"buffType"))[0]=1;((int[])G(p,"buffTime"))[0]=900;}));
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],powers,files});Console.WriteLine("codec: "+files.Count+" real save/load round trips; per-player powers "+JsonSerializer.Serialize(powers.Where(x=>(bool)x.GetType().GetProperty("perPlayer").GetValue(x))));return;
  }
  if(mode=="readback"){
   var input=JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));var files=new List<object>();
   foreach(var f in input.EnumerateArray()){string name=f.GetProperty("name").GetString();var plain=Convert.FromHexString(f.GetProperty("plaintext").GetString());var path=Path.Combine(PlayerDir(),name+".plr");File.WriteAllBytes(path,Crypt(plain,true));
    var fd=C(T("Terraria.Player"),null,"LoadPlayer",path,false);var p=Call(fd,"get_Player");var loaded=new{loadStatus=G(p,"loadStatus").ToString(),state=PlayerState(p)};
    // the original writes what it read back out again
    var again=Path.Combine(PlayerDir(),name+".resaved.plr");S(main,"mouseItem",NewItem(0));S(main,"guideItem",NewItem(0));S(main,"reforgeItem",NewItem(0));string resaved=null,failure=null;try{SaveReal(p,again);resaved=Hex(Crypt(File.ReadAllBytes(again),false));}catch(Exception e){failure=(e.InnerException??e).ToString();}
    files.Add(new{name,loaded,resaved,failure});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],files});Console.WriteLine("readback: "+files.Count+" Lean-written files loaded by the original");return;
  }
  if(mode=="effects"){
   var input=JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));var timelines=new List<object>();var allSets=((IEnumerable)G(T("Terraria.DataStructures.ArmorSetBonuses"),"All")).Cast<object>().ToList();
   var gameMode=main.GetProperty("GameMode",F);var airT=T("Terraria.Item");
   foreach(var tl in input.GetProperty("timelines").EnumerateArray()){
    gameMode.SetValue(null,tl.GetProperty("gameMode").GetInt32());S(main,"gameMenu",tl.GetProperty("gameMenu").GetBoolean());S(main,"myPlayer",tl.GetProperty("myPlayer").GetInt32());
    object p=null;bool fresh=tl.GetProperty("kind").GetString()=="flagged";
    void NewPlayer(){p=N(T("Terraria.Player"));S(p,"whoAmI",0);S(p,"active",true);S(p,"name","Probe");((Array)G(main,"player")).SetValue(p,0);S(p,"statLifeMax",tl.GetProperty("statLifeMax").GetInt32());S(p,"statManaMax",tl.GetProperty("statManaMax").GetInt32());}
    NewPlayer();var other=N(T("Terraria.Player"));S(other,"whoAmI",1);((Array)G(main,"player")).SetValue(other,1);
    void Clear(){var a=(Array)G(p,"armor");for(int k=0;k<a.Length;k++)a.SetValue(N(airT),k);foreach(var l in (Array)G(p,"Loadouts")){var la=(Array)G(l,"Armor");for(int k=0;k<la.Length;k++)la.SetValue(N(airT),k);}var hide=(bool[])G(p,"hideVisibleAccessory");for(int k=0;k<hide.Length;k++)hide[k]=false;}
    void Pre(){foreach(var q in tl.GetProperty("pre").EnumerateObject()){var fi=Field(p.GetType(),q.Name);if(fi.FieldType==typeof(float))fi.SetValue(p,BitConverter.UInt32BitsToSingle(q.Value.GetUInt32()));else fi.SetValue(p,q.Value.GetInt32());}}
    void Step(){S(p,"maxRunSpeed",3f);S(p,"accRunSpeed",3f);Call(p,"ResetEffects");Pre();S(p,"beetleDefense",false);S(p,"beetleOffense",false);S(p,"setSolar",false);Call(p,"UpdateEquips",0);Call(p,"UpdateArmorSets",0);}
    Clear();S(p,"extraAccessory",false);string bareFailure=null;try{Step();}catch(Exception e){bareFailure=(e.InnerException??e).ToString();}var bare=Dump(p);
    var rows=new List<object>();int tick=0;
    foreach(var t in tl.GetProperty("ticks").EnumerateArray()){
     if(fresh)NewPlayer();
     Clear();S(p,"extraAccessory",t.GetProperty("extraAccessory").GetBoolean());
     foreach(var e in t.GetProperty("armor").EnumerateArray())Equip(p,e[0].GetInt32(),e[1].GetInt32(),e[2].GetInt32());
     foreach(var e in t.GetProperty("loadouts").EnumerateArray()){var l=((Array)G(p,"Loadouts")).GetValue(e[0].GetInt32());var it=NewItem(e[2].GetInt32());S(it,"favorited",e[3].GetBoolean());((Array)G(l,"Armor")).SetValue(it,e[1].GetInt32());}
     foreach(var e in t.GetProperty("hide").EnumerateArray())((bool[])G(p,"hideVisibleAccessory"))[e.GetInt32()]=true;
     // what the original itself read from the slots after its own Prefix()/SetDefaults
     var worn=((Array)G(p,"armor")).Cast<object>().Select(it=>new[]{(int)G(it,"type"),Convert.ToInt32(G(it,"prefix"))}).ToArray();
     var before=JsonSerializer.Serialize(Rng());string failure=null;try{Step();}catch(Exception e){failure=(e.InnerException??e).ToString();}
     string set=null;try{var ctx=N(T("Terraria.DataStructures.ArmorSetBonuses").Assembly.GetTypes().First(x=>x.Name=="QueryContext"),p);var found=C(T("Terraria.DataStructures.ArmorSetBonuses"),null,"GetCompleteSet",ctx);if(found!=null)set=((Delegate)G(found,"Effect")).Method.Name;}catch(Exception e){failure=(failure??"")+" | GetCompleteSet: "+(e.InnerException??e).Message;}
     rows.Add(new{tick=tick++,worn,set,rngMoved=before!=JsonSerializer.Serialize(Rng()),failure,diff=Diff(bare,Dump(p))});}
    timelines.Add(new{name=tl.GetProperty("name").GetString(),expertMode=(bool)main.GetProperty("expertMode",F).GetValue(null),masterMode=(bool)main.GetProperty("masterMode",F).GetValue(null),gameMenu=(bool)G(main,"gameMenu"),bareFailure,bare,rows});}
   gameMode.SetValue(null,0);S(main,"gameMenu",false);S(main,"myPlayer",0);
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],timelines});Console.WriteLine("effects: "+timelines.Count+" timelines");return;
  }
  if(mode=="survey"){
   int count=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count"));FreshPlayer();var items=new List<object>();var itemFailures=new List<object>();for(int id=1;id<count;id++){try{items.Add(ItemRow(id));}catch(Exception e){itemFailures.Add(new{id,error=Cut((e.InnerException??e).ToString(),400)});}}
   object sets;try{sets=Reflect(G(T("Terraria.DataStructures.ArmorSetBonuses"),"All"),5);}catch(Exception e){sets=e.ToString();}
   var allSets=((IEnumerable)G(T("Terraria.DataStructures.ArmorSetBonuses"),"All")).Cast<object>().ToList();var containing=new List<object>();var sc=(Array)G(T("Terraria.DataStructures.ArmorSetBonuses"),"SetsContaining");
   for(int t=0;t<sc.Length;t++){var arr=sc.GetValue(t) as Array;if(arr!=null&&arr.Length>0)containing.Add(new{type=t,sets=arr.Cast<object>().Select(x=>allSets.IndexOf(x)).ToArray()});}
   var incompat=(int[])G(T("Terraria.ID.ItemID+Sets"),"AccessoryIncompatibilityType");var accessoryIncompatibility=Enumerable.Range(0,incompat.Length).Where(k=>incompat[k]!=-1).Select(k=>new[]{k,incompat[k]}).ToArray();
   var dual=(bool[])G(T("Terraria.ID.ItemID+Sets"),"DualEquipArmor");var dualEquipArmor=Enumerable.Range(0,dual.Length).Where(k=>dual[k]).ToArray();
   var bareP=FreshPlayer();string bareFailure=null;try{Tick(bareP);}catch(Exception e){bareFailure=(e.InnerException??e).ToString();}var bare=Dump(bareP);
   var single=new List<object>();
   if(bareFailure==null)for(int id=1;id<count;id++){object it;try{it=NewItem(id);}catch(Exception){continue;}int head=(int)G(it,"headSlot"),body=(int)G(it,"bodySlot"),leg=(int)G(it,"legSlot");bool acc=(bool)G(it,"accessory");if(head<0&&body<0&&leg<0&&!acc)continue;
     int slot=acc?3:head>=0?0:body>=0?1:2;var p=FreshPlayer();Equip(p,slot,id);string failure=null;var before=Rng();try{Tick(p);}catch(Exception e){failure=e.InnerException?.GetType().Name+": "+e.InnerException?.Message;}
     single.Add(new{id,slot,failure,rngMoved=JsonSerializer.Serialize(before)!=JsonSerializer.Serialize(Rng()),diff=Diff(bare,Dump(p))});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],itemCount=count,items,itemFailures,sets,setsContaining=containing,setsContainingLength=sc.Length,dualEquipArmor,accessoryIncompatibility,bareFailure,bare,single});Console.WriteLine("item failures: "+JsonSerializer.Serialize(itemFailures.Take(3)));Console.WriteLine("survey: "+items.Count+" items, "+single.Count+" single-equip runs, bare failure: "+(bareFailure==null?"none":Cut(bareFailure,900)));return;
  }
  throw new Exception("unknown mode "+mode);
 }
}
