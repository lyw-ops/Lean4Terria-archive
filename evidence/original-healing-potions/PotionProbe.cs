using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
public static class PotionProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,textType,playerType,itemType;static object player;static Array combatFonts;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);
 static object Call(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static uint[] V(Vector2 v)=>new[]{U(v.X),U(v.Y)};
 static float B(JsonElement j)=>BitConverter.UInt32BitsToSingle(j.GetUInt32());static Rectangle R(JsonElement j){var a=j.EnumerateArray().Select(x=>x.GetInt32()).ToArray();return new Rectangle(a[0],a[1],a[2],a[3]);}
 // ---------- recorder hooks (inserted by PotionPatch at method entry) ----------
 static List<object> events=new List<object>();
 static object Norm(object v){if(v==null)return null;if(v is float f)return new{bits=U(f)};if(v is Enum)return v.ToString();if(v is bool||v is int||v is string||v is short||v is byte||v is long||v is uint)return v;return v.GetType().Name;}
 public static void CaptureSound(object style,Vector2 position,float volume,float pitch){
  object fields=null;if(style!=null){var d=new Dictionary<string,object>();foreach(var f in style.GetType().GetFields(F).Where(f=>!f.IsStatic))d[f.Name]=Norm(f.GetValue(style));fields=d;}
  events.Add(new{kind="sound",style=fields,position=V(position),volume=U(volume),pitch=U(pitch)});}
 public static void CaptureText(Rectangle rect,Color color,int amount,bool dramatic,bool dot)=>events.Add(new{kind="text",rect=new[]{rect.X,rect.Y,rect.Width,rect.Height},color=color.PackedValue,amount,dramatic,dot});
 public static void CaptureBuff(int type,int time,bool quiet)=>events.Add(new{kind="buff",type,time,quiet});
 public static void CaptureAchievement(int id)=>events.Add(new{kind="achievement",id});
 // ---------- state ----------
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static int Index()=>Convert.ToInt32(G(G(main,"rand"),"inext"));static int samples;
 static T Count<T>(Func<T> f){int before=Index();try{return f();}finally{int after=Index();samples+=after>=before?after-before:after-before+55;}}
 static object Entry(object t)=>new{active=(bool)G(t,"active"),text=(string)G(t,"text"),position=V((Vector2)G(t,"position")),velocity=V((Vector2)G(t,"velocity")),alpha=U((float)G(t,"alpha")),alphaDir=(int)G(t,"alphaDir"),scale=U((float)G(t,"scale")),rotation=U((float)G(t,"rotation")),color=((Color)G(t,"color")).PackedValue,lifeTime=(int)G(t,"lifeTime"),crit=(bool)G(t,"crit"),dot=(bool)G(t,"dot")};
 static string[] lastPool;
 static object PoolDiff(){var slots=((Array)G(main,"combatText")).Cast<object>().ToArray();var now=slots.Select(s=>JsonSerializer.Serialize(Entry(s))).ToArray();var diff=new List<object>();for(int k=0;k<now.Length;k++)if(lastPool==null||lastPool[k]!=now[k])diff.Add(new{slot=k,entry=Entry(slots[k])});lastPool=now;return diff;}
 static object Items(Array a,int n)=>Enumerable.Range(0,n).Select(i=>{var it=a.GetValue(i);return new[]{Convert.ToInt32(G(it,"type")),Convert.ToInt32(G(it,"stack"))};}).ToArray();
 static Array Bank()=>(Array)G(G(player,"bank4"),"item");
 static object Pl()=>new{statLife=(int)G(player,"statLife"),statLifeMax=(int)G(player,"statLifeMax"),statLifeMax2=(int)G(player,"statLifeMax2"),statMana=(int)G(player,"statMana"),statManaMax=(int)G(player,"statManaMax"),statManaMax2=(int)G(player,"statManaMax2"),
  potionDelay=(int)G(player,"potionDelay"),manaPotionDelay=(int)G(player,"manaPotionDelay"),potionDelayTime=(int)G(player,"potionDelayTime"),restorationDelayTime=(int)G(player,"restorationDelayTime"),mushroomDelayTime=(int)G(player,"mushroomDelayTime"),eggnogDelayTime=(int)G(player,"eggnogDelayTime"),
  pStone=(bool)G(player,"pStone"),immune=(bool)G(player,"immune"),immuneTime=(int)G(player,"immuneTime"),immuneNoBlink=(bool)G(player,"immuneNoBlink"),hurtCooldowns=((int[])G(player,"hurtCooldowns")).Clone(),
  buffType=((int[])G(player,"buffType")).Clone(),buffTime=((int[])G(player,"buffTime")).Clone(),breath=(int)G(player,"breath"),
  latestBonus=U((float)G(player,"latestManaPotionDamageBonus")),latestDuration=U((float)G(player,"latestManaPotionDuration")),
  noItems=(bool)G(player,"noItems"),cursed=(bool)G(player,"cursed"),dead=(bool)G(player,"dead"),frozen=(bool)G(player,"frozen"),webbed=(bool)G(player,"webbed"),stoned=(bool)G(player,"stoned"),manaSick=(bool)G(player,"manaSick"),
  position=V((Vector2)G(player,"position")),width=(int)G(player,"width"),height=(int)G(player,"height"),gravDir=U((float)G(player,"gravDir"))};
 static object Full()=>new{player=Pl(),inventory=Items((Array)G(player,"inventory"),59),bank=Items(Bank(),40),pending=Pending(),random=Rng(),samples,pool=PoolDiff()};
 static object Compact()=>new{player=Pl(),random=Rng(),samples};
 static bool Pending()=>(bool)Call(main,null,"LocalPlayerHasPendingInventoryActions");
 // ---------- fixtures ----------
 static void Fonts(){var root=AppContext.BaseDirectory;using var data=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"fonts.json")));var fa=T("Terraria.GameContent.FontAssets");var field=Field(fa,"CombatText");combatFonts=Array.CreateInstance(field.FieldType.GetElementType(),2);int k=0;
  foreach(string name in new[]{"Combat_Text","Combat_Crit"}){var d=data.RootElement.GetProperty(name);var type=field.FieldType.GetElementType().GetGenericArguments()[0];var pageType=type.Assembly.GetType("ReLogic.Graphics.FontPage",true);var rows=d.GetProperty("pages").EnumerateArray().ToArray();var pages=Array.CreateInstance(pageType,rows.Length);
   for(int n=0;n<rows.Length;n++){var p=rows[n];var texture=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);S(texture,"<Width>k__BackingField",p.GetProperty("texture").GetProperty("width").GetInt32());S(texture,"<Height>k__BackingField",p.GetProperty("texture").GetProperty("height").GetInt32());pages.SetValue(N(pageType,texture,p.GetProperty("glyphs").EnumerateArray().Select(R).ToList(),p.GetProperty("padding").EnumerateArray().Select(R).ToList(),p.GetProperty("chars").EnumerateArray().Select(c=>c.GetString()[0]).ToList(),p.GetProperty("kerning").EnumerateArray().Select(v=>{var a=v.EnumerateArray().ToArray();return new Vector3(B(a[0]),B(a[1]),B(a[2]));}).ToList()),n);}
   var font=N(type,B(d.GetProperty("spacing_bits")),d.GetProperty("line_spacing").GetInt32(),d.GetProperty("default").GetString()[0]);Call(type,font,"SetPages",pages);var asset=N(field.FieldType.GetElementType(),"Fonts/"+name);asset.GetType().GetProperty("Value",F).SetValue(asset,font);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));combatFonts.SetValue(asset,k++);
  }S(fa,"CombatText",combatFonts);}
 static object NewItem(int type,int stack){var it=N(itemType);if(type>0){Call(itemType,it,"SetDefaults",type);S(it,"stack",stack);}return it;}
 public class Spec{public bool missingFont;public int seed=42,life=100,lifeMax=500,mana=0,manaMax=200,potionDelay=0;public bool pStone,cursed,frozen,webbed,stoned,dead,noItems,pending;public int busy=0;public float px=5000.25f,py=5000.75f,gravity=1f;
  public List<int[]> inv=new List<int[]>(),bank=new List<int[]>(),buffs=new List<int[]>();public int[] hurt=null;public bool immune;public int immuneTime;}
 // LocalPlayerHasPendingInventoryActions = !FakeCursorItem.Item.IsAir || CraftingRequests.HasPendingRequests; the fake cursor item is type _type, stack _stack (+ held mouse item stack)
 static void SetPending(bool on){var fc=T("Terraria.GameContent.FakeCursorItem");S(fc,"_type",on?2:0);S(fc,"_stack",on?1:0);S(main,"mouseItem",NewItem(0,0));}
 static void Setup(Spec s){
  player=N(playerType);S(player,"whoAmI",0);S(player,"active",true);S(player,"position",new Vector2(s.px,s.py));S(player,"width",20);S(player,"height",42);S(player,"gravDir",s.gravity);S(player,"spectating",-1);
  ((Array)G(main,"player")).SetValue(player,0);
  S(player,"statLife",s.life);S(player,"statLifeMax",s.lifeMax);S(player,"statLifeMax2",s.lifeMax);S(player,"statMana",s.mana);S(player,"statManaMax",s.manaMax);S(player,"statManaMax2",s.manaMax);
  S(player,"breath",200);S(player,"breathMax",200);S(player,"potionDelay",s.potionDelay);S(player,"pStone",s.pStone);S(player,"cursed",s.cursed);S(player,"frozen",s.frozen);S(player,"webbed",s.webbed);S(player,"stoned",s.stoned);S(player,"dead",s.dead);S(player,"noItems",s.noItems);
  S(player,"potionDelayTime",(int)G(itemType,"potionDelay"));S(player,"restorationDelayTime",(int)G(itemType,"restorationDelay"));S(player,"mushroomDelayTime",(int)G(itemType,"mushroomDelay"));
  if(s.immune){S(player,"immune",true);S(player,"immuneTime",s.immuneTime);}
  var hc=(int[])G(player,"hurtCooldowns");if(s.hurt!=null)for(int k=0;k<hc.Length&&k<s.hurt.Length;k++)hc[k]=s.hurt[k];
  var inv=(Array)G(player,"inventory");for(int k=0;k<inv.Length;k++)inv.SetValue(NewItem(0,0),k);foreach(var e in s.inv)inv.SetValue(NewItem(e[1],e[2]),e[0]);
  var bank=Bank();for(int k=0;k<bank.Length;k++)bank.SetValue(NewItem(0,0),k);foreach(var e in s.bank)bank.SetValue(NewItem(e[1],e[2]),e[0]);
  var bt=(int[])G(player,"buffType");var bm=(int[])G(player,"buffTime");for(int k=0;k<bt.Length;k++){bt[k]=0;bm[k]=0;}for(int k=0;k<s.buffs.Count;k++){bt[k]=s.buffs[k][0];bm[k]=s.buffs[k][1];}
  SetPending(s.pending);
  var a=Array.CreateInstance(textType,100);for(int k=0;k<100;k++){var t=N(textType);if(k<s.busy){S(t,"active",true);S(t,"lifeTime",500);}a.SetValue(t,k);}S(main,"combatText",a);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),s.seed));S(T("Terraria.GameContent.FontAssets"),"CombatText",s.missingFont?null:combatFonts);samples=0;lastPool=null;events=new List<object>();
 }
 // ---------- operations ----------
 static object FindSlot(object item){if(item==null)return null;var inv=(Array)G(player,"inventory");for(int k=0;k<inv.Length;k++)if(ReferenceEquals(inv.GetValue(k),item))return new{where="inventory",index=k};var bank=Bank();for(int k=0;k<bank.Length;k++)if(ReferenceEquals(bank.GetValue(k),item))return new{where="bank",index=k};return new{where="other",index=-1};}
 static object Step(JsonElement op){
  string kind=op.GetProperty("op").GetString();events=new List<object>();object result=null;string error=null;int before=samples;
  try{
   switch(kind){
    case "heal":Count(()=>Call(playerType,player,"QuickHeal"));break;
    case "mana":Count(()=>Call(playerType,player,"QuickMana"));break;
    case "getHeal":result=FindSlot(Count(()=>Call(playerType,player,"QuickHeal_GetItemToUse")));break;
    case "getMana":result=FindSlot(Count(()=>Call(playerType,player,"QuickMana_GetItemToUse")));break;
    case "delay":Count(()=>Call(playerType,player,"ApplyPotionDelay",NewItem(op.GetProperty("type").GetInt32(),1)));break;
    case "life":Count(()=>Call(playerType,player,"ApplyLifeAndOrMana",NewItem(op.GetProperty("type").GetInt32(),1)));break;
    case "heat":Count(()=>Call(playerType,player,"ApplyManaPotionManaHeat",NewItem(op.GetProperty("type").GetInt32(),1)));break;
    case "set":{var f=op.GetProperty("field").GetString();var v=op.GetProperty("value");if(f=="pending")SetPending(v.GetBoolean());else if(v.ValueKind==JsonValueKind.True||v.ValueKind==JsonValueKind.False)S(player,f,v.GetBoolean());else S(player,f,v.GetInt32());break;}
    case "tick":Tick();return new{op=kind,events,snapshot=op.TryGetProperty("skip",out var sk)&&sk.GetBoolean()?null:Compact()};
    default:throw new Exception("unknown op "+kind);
   }
  }catch(Exception e){error=Where(e);}
  return new{op=kind,result,error,events,snapshot=Full()};
 }
 // Player.Update composition: IL_0a7a/0a91 delay decrements, UpdateImmunity, IL_1f8b..1ff1 delay-time copies (pStone multiplier),
 // real ResetEffects (pStone is re-declared as an equipment result afterwards), real UpdateBuffs.
 static void Tick(){
  bool pstone=(bool)G(player,"pStone");
  if((int)G(player,"potionDelay")>0)S(player,"potionDelay",(int)G(player,"potionDelay")-1);
  if((int)G(player,"manaPotionDelay")>0)S(player,"manaPotionDelay",(int)G(player,"manaPotionDelay")-1);
  Call(playerType,player,"UpdateImmunity");
  S(player,"potionDelayTime",(int)G(itemType,"potionDelay"));S(player,"restorationDelayTime",(int)G(itemType,"restorationDelay"));S(player,"mushroomDelayTime",(int)G(itemType,"mushroomDelay"));
  if(pstone){float m=(float)G(playerType,"PhilosopherStoneDurationMultiplier");foreach(var n in new[]{"potionDelayTime","restorationDelayTime","mushroomDelayTime"})S(player,n,(int)((float)(int)G(player,n)*m));}
  Call(playerType,player,"ResetEffects");S(player,"pStone",pstone);
  Call(playerType,player,"UpdateBuffs",0);
  // Update IL_23c5..2406: expired-buff cleanup through the real DelBuff
  var bt=(int[])G(player,"buffType");var bm=(int[])G(player,"buffTime");for(int k=0;k<bt.Length;k++)if(bt[k]>0&&bm[k]<=0)Call(playerType,player,"DelBuff",k);
 }
 static object Table(){
  var rows=new List<object>();int count=Convert.ToInt32(G(T("Terraria.ID.ItemID"),"Count").ToString());
  var failed=new List<object>();for(int t=1;t<count;t++){var it=N(itemType);try{Call(itemType,it,"SetDefaults",t);}catch(Exception e){failed.Add(new{type=t,where=Where(e)});continue;}
   int hl=(int)G(it,"healLife"),hm=(int)G(it,"healMana");bool potion=(bool)G(it,"potion");
   if(hl<=0&&hm<=0&&!potion)continue;
   var us=G(it,"UseSound");Dictionary<string,object> sound=null;if(us!=null){sound=new Dictionary<string,object>();foreach(var f in us.GetType().GetFields(F).Where(f=>!f.IsStatic))sound[f.Name]=Norm(f.GetValue(us));}
   rows.Add(new{type=t,healLife=hl,healMana=hm,potion,buffType=(int)G(it,"buffType"),buffTime=(int)G(it,"buffTime"),maxStack=(int)G(it,"maxStack"),consumable=(bool)G(it,"consumable"),mana=(int)G(it,"mana"),useStyle=(int)G(it,"useStyle"),useSound=sound});}
  var debuff=(bool[])G(main,"debuff");var sets=T("Terraria.ID.BuffID+Sets");var caps=(int[])G(sets,"AddBuffTimeAdditivelyToCap");var fed=(bool[])G(sets,"IsFedState");var light=(bool[])G(main,"lightPet");var vanity=(bool[])G(main,"vanityPet");var melee=(bool[])G(main,"meleeBuff");
  return new{items=rows,failed,count,potionDelay=(int)G(itemType,"potionDelay"),restorationDelay=(int)G(itemType,"restorationDelay"),mushroomDelay=(int)G(itemType,"mushroomDelay"),
   philosopher=U((float)G(playerType,"PhilosopherStoneDurationMultiplier")),manaSickTime=(int)G(playerType,"manaSickTime"),maxBuffs=(int)G(playerType,"maxBuffs"),
   manaV2=(bool)G(T("Terraria.Testing.DebugOptions"),"ManaV2"),manaPotionDelayDebug=(bool)G(T("Terraria.Testing.DebugOptions"),"ManaPotionDelay"),
   debuff=Enumerable.Range(0,debuff.Length).Where(i=>debuff[i]).ToArray(),
   additiveCaps=Enumerable.Range(0,caps.Length).Where(i=>caps[i]!=0).Select(i=>new[]{i,caps[i]}).ToArray(),fedStates=Enumerable.Range(0,fed.Length).Where(i=>fed[i]).ToArray(),
   pets=Enumerable.Range(0,light.Length).Where(i=>light[i]||vanity[i]).ToArray(),melee=Enumerable.Range(0,melee.Length).Where(i=>melee[i]).ToArray()};
 }
 static string Where(Exception e){var x=e;while(x.InnerException!=null)x=x.InnerException;var st=new System.Diagnostics.StackTrace(x,true);var fr=st.GetFrame(0);return x.GetType().Name+" "+x.Message+" @ "+fr?.GetMethod()+" IL_"+(fr?.GetILOffset()??-1).ToString("x4");}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");textType=T("Terraria.CombatText");playerType=T("Terraria.Player");itemType=T("Terraria.Item");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));Call(main,null,"Initialize_TileAndNPCData1");Call(main,null,"Initialize_TileAndNPCData2");
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"gamePaused",false);S(main,"screenPosition",Vector2.Zero);S(main,"screenWidth",800);S(main,"screenHeight",600);S(main,"worldSurface",80d);S(main,"rockLayer",200d);
  S(T("Terraria.Audio.SoundEngine"),"<IsAudioSupported>k__BackingField",false);
  foreach(var nm in new[]{"npc","projectile"}){var arr=(Array)G(main,nm);var et=arr.GetType().GetElementType();for(int k=0;k<arr.Length;k++)arr.SetValue(N(et),k);}
  var dust=(Array)G(main,"dust");for(int k=0;k<dust.Length;k++)dust.SetValue(N(T("Terraria.Dust")),k);
  S(main,"dedServ",true);Call(T("Terraria.Lighting"),null,"Initialize");S(main,"dedServ",false);
  Fonts();
  using var scenarios=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"scenarios.json")));
  try{Call(itemType,N(itemType),"SetDefaults",1);}catch(Exception e){Console.WriteLine("SETDEFAULTS1 "+Where(e));throw;}
  var table=Table();var outScenarios=new List<object>();
  foreach(var sc in scenarios.RootElement.GetProperty("scenarios").EnumerateArray()){
   var spec=new Spec();var s=sc.GetProperty("spec");
   foreach(var p in s.EnumerateObject()){var f=typeof(Spec).GetField(p.Name)??throw new Exception("spec field "+p.Name);
    if(f.FieldType==typeof(int))f.SetValue(spec,p.Value.GetInt32());else if(f.FieldType==typeof(bool))f.SetValue(spec,p.Value.GetBoolean());else if(f.FieldType==typeof(float))f.SetValue(spec,(float)p.Value.GetDouble());
    else if(f.FieldType==typeof(int[]))f.SetValue(spec,p.Value.EnumerateArray().Select(x=>x.GetInt32()).ToArray());
    else if(f.FieldType==typeof(List<int[]>))f.SetValue(spec,p.Value.EnumerateArray().Select(r=>r.EnumerateArray().Select(x=>x.GetInt32()).ToArray()).ToList());}
   Setup(spec);var initial=Full();var steps=new List<object>();
   foreach(var op in sc.GetProperty("steps").EnumerateArray())steps.Add(Step(op));
   outScenarios.Add(new{name=sc.GetProperty("name").GetString(),spec=JsonSerializer.SerializeToElement(s),initial,ops=sc.GetProperty("steps"),steps});
  }
  using var stream=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(stream,new{desktopSha256=args[1],table,scenarios=outScenarios});
  Console.WriteLine("captured "+outScenarios.Count+" scenarios");
 }
}
