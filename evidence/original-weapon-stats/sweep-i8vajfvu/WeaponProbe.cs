using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
static class WeaponProbe {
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
 static object NewItem(int type){var it=N(T("Terraria.Item"));Call(it,"SetDefaults",type);return it;}
 static object NewPlayer(int statLifeMax,int statManaMax){var p=N(T("Terraria.Player"));S(p,"whoAmI",0);S(p,"active",true);S(p,"name","Probe");((Array)G(main,"player")).SetValue(p,0);S(p,"statLifeMax",statLifeMax);S(p,"statManaMax",statManaMax);return p;}
 static void Step(object p){S(p,"maxRunSpeed",3f);S(p,"accRunSpeed",3f);Call(p,"ResetEffects");S(p,"beetleDefense",false);S(p,"beetleOffense",false);S(p,"setSolar",false);Call(p,"UpdateEquips",0);Call(p,"UpdateArmorSets",0);}
 static float F32(string bits)=>BitConverter.UInt32BitsToSingle(uint.Parse(bits));
 static float F32(JsonElement e)=>BitConverter.UInt32BitsToSingle(e.GetUInt32());
 static void SetField(object o,string name,JsonElement v){var fi=Field(o.GetType(),name);if(fi.FieldType==typeof(float))fi.SetValue(o,F32(v));else if(fi.FieldType==typeof(bool))fi.SetValue(o,v.GetBoolean());else if(fi.FieldType==typeof(int))fi.SetValue(o,v.GetInt32());else if(fi.FieldType==typeof(short))fi.SetValue(o,(short)v.GetInt32());else if(fi.FieldType==typeof(byte))fi.SetValue(o,(byte)v.GetInt32());else throw new Exception("field type "+fi.FieldType+" "+name);}
 static MethodInfo PrefixMethod=>T("Terraria.Item").GetMethod("Prefix",new[]{typeof(int)});
 static object RngState(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).ToArray(),inext=Convert.ToInt32(G(r,"inext")),inextp=Convert.ToInt32(G(r,"inextp"))};}
 static readonly string[] ItemKeep={"type","damage","useAnimation","useTime","reuseDelay","mana","knockBack","scale","shootSpeed","crit","bonusTagDamage","armorPenetration","rare","value","melee","ranged","magic","summon","accessory","vanity","useAmmo","ammo","prefix","defense","stack","favorited"};
 static SortedDictionary<string,object> ItemView(object it){var d=Dump(it);var r=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in ItemKeep)if(d.ContainsKey(k))r[k]=d[k];return r;}
 // every primitive field of the item: used to prove nothing outside the modelled fields moves
 static SortedDictionary<string,object> Diff(SortedDictionary<string,object> a,SortedDictionary<string,object> b){var d=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in b.Keys){var x=JsonSerializer.Serialize(a.ContainsKey(k)?a[k]:null);var y=JsonSerializer.Serialize(b[k]);if(x!=y)d[k]=b[k];}return d;}
 static readonly HashSet<string> Allowed=new HashSet<string>{"damage","useAnimation","useTime","reuseDelay","mana","knockBack","scale","shootSpeed","crit","bonusTagDamage","armorPenetration","rare","value","prefix"};
 static object[] AfterRow(SortedDictionary<string,object> d){return new[]{"type","damage","useAnimation","useTime","reuseDelay","mana","knockBack","scale","shootSpeed","crit","bonusTagDamage","armorPenetration","rare","value","prefix"}.Select(k=>d[k]).ToArray();}
 static string RngHash(){var r=G(main,"rand");ulong h=14695981039346656037UL;void Mix(int v){for(int k=0;k<4;k++){h^=(byte)(v>>(8*k));h*=1099511628211UL;}}foreach(var v in (int[])G(r,"SeedArray"))Mix(v);Mix(Convert.ToInt32(G(r,"inext")));return h.ToString();}
 static string[] PoolNames={"PrefixesForSwords","PrefixesForSpears","PrefixesForGunsBows","PrefixesForMagic","PrefixesForSummons","PrefixesForBoomeransAndChakrums","PrefixesForBoomeransAndChakrums_TerrarianYoyo","PrefixesForAccessories"};
 static Type PrefixesType(){return game.GetTypes().First(t=>t.Name=="Prefixes"&&t.GetField("PrefixesForSwords",F)!=null);}
 static int PoolOf(object it){var pools=PoolNames.Select(n=>(int[])G(PrefixesType(),n)).ToArray();var r=Call(it,"GetRollablePrefixes");if(r==null)return -1;for(int k=0;k<pools.Length;k++)if(ReferenceEquals(pools[k],r))return k;throw new Exception("unknown pool");}
 static object[] TryGet(object it,int pre){var a=new object[]{pre,0f,0f,0f,0f,0f,0f,0,0,0,0f};bool ok=(bool)T("Terraria.Item").GetMethod("TryGetPrefixStatMultipliersForItem",F).Invoke(it,a);return new object[]{ok,a};}
 static object TryRow(object it,int pre){var r=TryGet(it,pre);var a=(object[])r[1];return new{pre,ok=(bool)r[0],o=a.Skip(1).Select(Prim).ToArray()};}
 static string[] PlayerKeys={"meleeDamage","rangedDamage","magicDamage","minionDamage","meleeCrit","rangedCrit","magicCrit","rangedMultDamage","arrowDamage","arrowDamageAdditiveStack","bulletDamage","rocketDamage","minionKB","kbGlove","kbBuff","shroomiteStealth","setVortex","stealth"};
 static object PlayerView(object p){var r=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in PlayerKeys)r[k]=Prim(G(p,k));return r;}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);
  C(T("Terraria.DataStructures.ArmorSetBonuses"),null,"Initialize");C(T("Terraria.DataStructures.ArmorSetBonuses"),null,"BuildLookup");
  string mode=args[2];
  JsonElement Input()=>JsonSerializer.Deserialize<JsonElement>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory,args[3])));
  if(mode=="survey"){
   int count=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count"));
   // distinctive multipliers so that the branch GetWeaponDamageMultiplier took can be read off its result
   var p=NewPlayer(100,20);Step(p);var probes=new[]{new Dictionary<string,float>{{"meleeDamage",1.3f},{"rangedDamage",1.4f},{"magicDamage",1.5f},{"minionDamage",1.6f},{"rangedMultDamage",1.1f},{"arrowDamageAdditiveStack",0.4f},{"arrowDamage",1.7f},{"bulletDamage",1.9f},{"rocketDamage",2.3f}},
     new Dictionary<string,float>{{"meleeDamage",0.75f},{"rangedDamage",1.25f},{"magicDamage",1.875f},{"minionDamage",2.5f},{"rangedMultDamage",1.5f},{"arrowDamageAdditiveStack",0.25f},{"arrowDamage",1.125f},{"bulletDamage",1.0625f},{"rocketDamage",3.125f}}};
   var items=new List<object>();var failures=new List<object>();
   for(int id=1;id<count;id++){try{var it=NewItem(id);var row=ItemView(it);var mults=new List<object>();
     foreach(var pr in probes){foreach(var kv in pr)S(p,kv.Key,kv.Value);mults.Add(Prim(Call(p,"GetWeaponDamageMultiplier",it)));}
     items.Add(new{id,row,pool=PoolOf(it),mults});}catch(Exception e){failures.Add(new{id,error=(e.InnerException??e).GetType().Name+": "+Cut((e.InnerException??e).Message,200)});}}
   var probeVals=probes.Select(pr=>pr.ToDictionary(kv=>kv.Key,kv=>"f32:"+U(kv.Value))).ToArray();
   var pools=PoolNames.Select(n=>new{name=n,ids=(int[])G(PrefixesType(),n)}).ToArray();
   var heavy=NewItem(3507);S(heavy,"damage",1000);S(heavy,"useAnimation",1000);S(heavy,"mana",1000);S(heavy,"knockBack",1000f);
   var table=new List<object>();for(int pre=-3;pre<=300;pre++)table.Add(TryRow(heavy,pre));
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],itemCount=count,items,failures,probeVals,pools,table});Console.WriteLine("survey: "+items.Count+" items, "+failures.Count+" failures");return;
  }
  if(mode=="prefix"){
   // timelines of Item.Prefix(int) calls on one Main.rand stream; items start from SetDefaults plus declared field overrides
   var input=Input();var timelines=new List<object>();
   foreach(var tl in input.GetProperty("timelines").EnumerateArray()){
    S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),tl.GetProperty("seed").GetInt32()));var rows=new List<object>();
    foreach(var st in tl.GetProperty("steps").EnumerateArray()){
     var it=NewItem(st.GetProperty("type").GetInt32());foreach(var q in st.GetProperty("set").EnumerateObject())SetField(it,q.Name,q.Value);
     var before=Dump(it);string failure=null;bool ok=false;try{ok=(bool)PrefixMethod.Invoke(it,new object[]{st.GetProperty("pre").GetInt32()});}catch(Exception e){failure=(e.InnerException??e).ToString();}
     var after=Dump(it);var diff=Diff(before,after);var extra=diff.Keys.Where(k=>!Allowed.Contains(k)).ToArray();
     rows.Add(new{ok,failure,after=AfterRow(after),extra,rng=RngHash()});}
    timelines.Add(new{name=tl.GetProperty("name").GetString(),seed=tl.GetProperty("seed").GetInt32(),rows});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],timelines});Console.WriteLine("prefix: "+timelines.Count+" timelines");return;
  }
  if(mode=="stats"){
   // equipment, a weapon with an explicit prefix, then the three GetWeapon* methods
   var input=Input();var timelines=new List<object>();var other=N(T("Terraria.Player"));S(other,"whoAmI",1);((Array)G(main,"player")).SetValue(other,1);
   foreach(var tl in input.GetProperty("timelines").EnumerateArray()){
    var p=NewPlayer(100,20);var rows=new List<object>();
    foreach(var t in tl.GetProperty("ticks").EnumerateArray()){
     p=NewPlayer(100,20);var armor=(Array)G(p,"armor");foreach(var e in t.GetProperty("armor").EnumerateArray()){var it=NewItem(e[1].GetInt32());int pre=e[2].GetInt32();if(pre!=0)PrefixMethod.Invoke(it,new object[]{pre});armor.SetValue(it,e[0].GetInt32());}
     var worn=armor.Cast<object>().Select(it=>new[]{(int)G(it,"type"),Convert.ToInt32(G(it,"prefix"))}).ToArray();
     S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),t.GetProperty("seed").GetInt32()));
     var w=NewItem(t.GetProperty("weapon")[0].GetInt32());bool wok=false;int wp=t.GetProperty("weapon")[1].GetInt32();if(wp!=0)wok=(bool)PrefixMethod.Invoke(w,new object[]{wp});
     string stepFailure=null;try{Step(p);}catch(Exception e){stepFailure=(e.InnerException??e).GetType().Name;}foreach(var q in t.GetProperty("over").EnumerateObject())SetField(p,q.Name,q.Value);
     var kb=new List<object>();foreach(var a in t.GetProperty("kb").EnumerateArray()){var r=Call(p,"GetWeaponKnockback",w,F32(a));kb.Add(new[]{"f32:"+U(F32(a)),Prim(r)});}
     rows.Add(new{stepFailure,worn,weapon=ItemView(w),weaponOk=wok,player=PlayerView(p),damage=Convert.ToInt32(Call(p,"GetWeaponDamage",w)),crit=Convert.ToInt32(Call(p,"GetWeaponCrit",w)),mult=Prim(Call(p,"GetWeaponDamageMultiplier",w)),kb});}
    timelines.Add(new{name=tl.GetProperty("name").GetString(),rows});}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],timelines});Console.WriteLine("stats: "+timelines.Count+" timelines");return;
  }
  if(mode=="sweep"){
   // pure arithmetic of the three methods over declared (item, player field) points; compact rows
   var input=Input();var p=NewPlayer(100,20);Step(p);var it=NewItem(3507);var dmg=new List<object>();var kbRows=new List<object>();
   void Class(string c){foreach(var f in new[]{"melee","ranged","magic","summon"})S(it,f,f==c);}
   var D=input.GetProperty("distractors").EnumerateArray().Select(e=>F32(e)).ToArray();
   foreach(var c in input.GetProperty("damage").EnumerateArray()){ // [class, useAmmo, damage, a, b, c, e]
     string cls=c[0].GetString();Class(cls=="none"?"":(cls=="bow"||cls=="gun"||cls=="spec"||cls=="plain")?"ranged":cls);S(it,"useAmmo",c[1].GetInt32());S(it,"damage",c[2].GetInt32());
     S(p,"meleeDamage",D[0]);S(p,"rangedDamage",D[1]);S(p,"magicDamage",D[2]);S(p,"minionDamage",D[3]);S(p,"rangedMultDamage",D[0]);S(p,"arrowDamageAdditiveStack",D[1]);S(p,"arrowDamage",D[2]);S(p,"bulletDamage",D[3]);S(p,"rocketDamage",D[0]);
     float a=F32(c[3]),b=F32(c[4]),cc=F32(c[5]),e=F32(c[6]);
     switch(cls){case "melee":S(p,"meleeDamage",a);break;case "magic":S(p,"magicDamage",a);break;case "summon":S(p,"minionDamage",a);break;case "plain":S(p,"rangedDamage",a);break;
      case "gun":S(p,"rangedDamage",a);S(p,"bulletDamage",b);break;case "spec":S(p,"rangedDamage",a);S(p,"rocketDamage",b);break;
      case "bow":S(p,"rangedDamage",a);S(p,"rangedMultDamage",b);S(p,"arrowDamageAdditiveStack",cc);S(p,"arrowDamage",e);break;}
     dmg.Add(Convert.ToInt32(Call(p,"GetWeaponDamage",it)));}
   S(it,"useAmmo",0);
   foreach(var c in input.GetProperty("kb").EnumerateArray()){ // [melee, ranged, summon, minionKB, kbGlove, kbBuff, shroomite, vortex, stealth, arg]
     S(it,"melee",c[0].GetBoolean());S(it,"ranged",c[1].GetBoolean());S(it,"summon",c[2].GetBoolean());S(p,"minionKB",F32(c[3]));S(p,"kbGlove",c[4].GetBoolean());S(p,"kbBuff",c[5].GetBoolean());S(p,"shroomiteStealth",c[6].GetBoolean());S(p,"setVortex",c[7].GetBoolean());S(p,"stealth",F32(c[8]));
     kbRows.Add(U((float)Call(p,"GetWeaponKnockback",it,F32(c[9]))));}
   foreach(var f in new[]{"melee","ranged","magic","summon"})S(it,f,false);var crits=new List<object>();
   S(p,"meleeCrit",11);S(p,"rangedCrit",22);S(p,"magicCrit",33);
   foreach(var c in input.GetProperty("crit").EnumerateArray()){S(it,"melee",c[0].GetBoolean());S(it,"ranged",c[1].GetBoolean());S(it,"magic",c[2].GetBoolean());crits.Add(Convert.ToInt32(Call(p,"GetWeaponCrit",it)));}
   using var output=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(output,new{desktopSha256=args[1],damage=dmg,kb=kbRows,crit=crits});Console.WriteLine("sweep: "+dmg.Count+" damage, "+kbRows.Count+" knockback, "+crits.Count+" crit");return;
  }
  throw new Exception("unknown mode "+mode);
 }
 static object FilterView(SortedDictionary<string,object> d){var r=new SortedDictionary<string,object>(StringComparer.Ordinal);foreach(var k in ItemKeep)if(d.ContainsKey(k))r[k]=d[k];return r;}
}
