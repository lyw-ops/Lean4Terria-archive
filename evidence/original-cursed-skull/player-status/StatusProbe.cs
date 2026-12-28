using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;
public static class StatusProbe {
 const BindingFlags B=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static Assembly game; static Type main,playerType; static object player;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo F(Type t,string n) {for(;t!=null;t=t.BaseType) {var f=t.GetField(n,B|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(n);}
 static object G(object o,string n)=>o is Type t?F(t,n).GetValue(null):F(o.GetType(),n).GetValue(o);
 static void S(object o,string n,object v) {if(o is Type t)F(t,n).SetValue(null,v);else F(o.GetType(),n).SetValue(o,v);}
 static object N(Type t,params object[] a)=>Activator.CreateInstance(t,BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic,null,a,null);
 static object C(object o,string n,params object[] a) {try {return (o is Type t?t:o.GetType()).InvokeMember(n,B|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o is Type?null:o,a);} catch(TargetInvocationException e) when(e.InnerException!=null) {System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(e.InnerException).Throw();throw;}}
 static void Fill(string n,Type t) {var a=(Array)G(main,n);for(int i=0;i<a.Length;i++)a.SetValue(N(t),i);}
 static object Snap()=>new {types=((int[])G(player,"buffType")).ToArray(),times=((int[])G(player,"buffTime")).ToArray(),cursed=(bool)G(player,"cursed"),noItems=(bool)G(player,"noItems"),dead=(bool)G(player,"dead"),itemAnimation=(int)G(player,"itemAnimation"),itemTime=(int)G(player,"itemTime")};
 static void Textures() {
  var assets=T("Terraria.GameContent.TextureAssets");var array=(Array)G(assets,"Item");
  foreach(var line in File.ReadAllLines(Path.Combine(AppContext.BaseDirectory,"texture-sizes.tsv"))) {
   var cols=line.Split('\t');if(!cols[0].StartsWith("Images/Item_"))continue;int id=int.Parse(cols[0].Substring(12));
   var tex=(Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(tex);
   F(typeof(Texture2D),"<Width>k__BackingField").SetValue(tex,int.Parse(cols[1]));F(typeof(Texture2D),"<Height>k__BackingField").SetValue(tex,int.Parse(cols[2]));
   var asset=N(array.GetType().GetElementType(),"Fixture/Item_"+id);asset.GetType().GetProperty("Value",B).SetValue(asset,tex);
   var state=asset.GetType().GetProperty("State",B);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"));array.SetValue(asset,id);
  }
 }
 public static void Main(string[] args) {
  AssemblyLoadContext.Default.Resolving+=(c,a)=> {var p=Path.Combine(AppContext.BaseDirectory,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"Terraria.exe"));
  Run(args);
 }
    static void MouseFont()
    {
        var fontType = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(AppContext.BaseDirectory,"ReLogic.dll")).GetType("ReLogic.Graphics.DynamicSpriteFont",true);
        var font = N(fontType, 0f, 18, 'x');
        var glyphType = F(fontType, "_defaultCharacterData").FieldType;
        var glyph = RuntimeHelpers.GetUninitializedObject(glyphType);
        foreach (var field in glyphType.GetFields(B).Where(f => !f.IsStatic))
        {
            if (field.FieldType == typeof(Rectangle)) field.SetValue(glyph, new Rectangle(0, 0, 8, 16));
            if (field.FieldType == typeof(Vector3)) field.SetValue(glyph, new Vector3(0f, 8f, 0f));
        }
        S(font, "_defaultCharacterData", glyph);
        S(font, "_spriteCharacters", Array.CreateInstance(glyphType, 0));
        var fieldAsset = F(T("Terraria.GameContent.FontAssets"), "MouseText");
        var asset = N(fieldAsset.FieldType, "FixtureMouseText");
        asset.GetType().GetProperty("Value", B).SetValue(asset, font);
        fieldAsset.SetValue(null, asset);
        F(T("Terraria.GameContent.FontAssets"), "ItemStack").SetValue(null, asset);
        var combatAsset = F(T("Terraria.GameContent.FontAssets"), "CombatText");
        var fonts = Array.CreateInstance(fieldAsset.FieldType, 2);
        fonts.SetValue(asset, 0);
        fonts.SetValue(asset, 1);
        combatAsset.SetValue(null, fonts);
    }

 static List<string> events=new List<string>();
 public static void Event(string name){events.Add(name);}
 static object Item(int id,int count=1){var item=N(T("Terraria.Item"));C(item,"SetDefaults",id);S(item,"stack",count);return item;}
 static void ResetPlayer(){
  player=N(playerType);((Array)G(main,"player")).SetValue(player,0);
  S(player,"whoAmI",0);S(player,"active",true);S(player,"statLife",100);S(player,"statLifeMax",100);S(player,"statLifeMax2",100);
  S(player,"statManaMax",20);S(player,"statManaMax2",20);S(player,"position",new Vector2(1600,1878));S(player,"width",20);S(player,"height",42);S(player,"direction",1);
  S(player,"releaseUseItem",true);S(player,"releaseUseTile",true);S(main,"mouseItem",N(T("Terraria.Item")));
  var inv=(Array)G(player,"inventory");inv.SetValue(Item(40,999),54);
  foreach(var p in (Array)G(main,"projectile"))S(p,"active",false);
  events.Clear();
 }
 static object Status()=>new {types=((int[])G(player,"buffType")).ToArray(),times=((int[])G(player,"buffTime")).ToArray(),cursed=(bool)G(player,"cursed"),noItems=(bool)G(player,"noItems"),dead=(bool)G(player,"dead")};
 static object Use()=>new {animation=(int)G(player,"itemAnimation"),animationMax=(int)G(player,"itemAnimationMax"),time=(int)G(player,"itemTime"),timeMax=(int)G(player,"itemTimeMax"),release=(bool)G(player,"releaseUseItem"),attackCD=(int)G(player,"attackCD"),life=(int)G(player,"statLife"),mana=(int)G(player,"statMana"),projectiles=((Array)G(main,"projectile")).Cast<object>().Count(p=>(bool)G(p,"active")),arrowCount=(int)G(((Array)G(player,"inventory")).GetValue(54),"stack"),events=events.ToArray()};
 static void Seed(int slot,int type,int time){((int[])G(player,"buffType"))[slot]=type;((int[])G(player,"buffTime"))[slot]=time;}
 static List<object> Timelines(){
  var result=new List<object>();
  foreach(var name in new[]{"new-contact-240","existing-one","last-one","last-retained","existing-two","zero","negative","renew-short","keep-long","immune-contact","immune-existing","full-buffs","full-debuffs","last-replaceable","dead-clear"}) {
   ResetPlayer();int frames=name=="new-contact-240"?244:name=="dead-clear"?1:6;
   if(name=="existing-one")Seed(0,23,1);
   if(name=="last-one")Seed(43,23,1);
   if(name=="last-retained"){Seed(0,23,1);Seed(43,2,1000);}
   if(name=="existing-two")Seed(0,23,2);
   if(name=="zero")Seed(0,23,0);
   if(name=="negative")Seed(0,23,-1);
   if(name=="renew-short")Seed(0,23,2);
   if(name=="keep-long")Seed(0,23,360);
   if(name=="immune-existing")Seed(0,23,4);
   if(name=="full-buffs")for(int i=0;i<44;i++)Seed(i,2,1000);
   if(name=="full-debuffs"||name=="last-replaceable")for(int i=0;i<44;i++)Seed(i,22,1000);
   if(name=="last-replaceable")Seed(43,2,1000);
   if(name=="dead-clear"){Seed(0,23,240);Seed(1,2,500);Seed(43,23,360);}
   var initial=Status();var rows=new List<object>();
   for(int f=0;f<frames;f++){
    var before=Status();C(player,"ResetEffects");var reset=Status();C(player,"UpdateBuffs",0);var buffed=Status();C(player,"ProbeExpireBuffs");var expired=Status();
    bool immune=(name=="immune-contact"||name=="immune-existing")&&f==0;((bool[])G(player,"buffImmune"))[23]=immune;
    C(player,"ProbeImmuneBuffs");var afterImmune=Status();
    bool add=f==0&&new[]{"new-contact-240","renew-short","keep-long","immune-contact","full-buffs","full-debuffs","last-replaceable"}.Contains(name);
    if(add)C(player,"AddBuff",23,240,false);var contact=Status();
    bool dying=name=="dead-clear"&&f==0;if(dying){S(player,"dead",true);C(player,"ProbeDeadBuffs");}
    rows.Add(new {frame=f,before,reset,buffed,expired,immune,afterImmune,add,contact,dying,after=Status()});
   }
   result.Add(new{name,initial,rows});
  }return result;
 }
 static List<object> Gates(){
  var result=new List<object>();
  foreach(int id in new[]{3509,24,3507,39,2,8,28,84})foreach(bool noItems in new[]{false,true})foreach(bool cursed in new[]{false,true}){
   ResetPlayer();S(player,"noItems",noItems);S(player,"cursed",cursed);var item=Item(id);
   var can=(bool)C(player,"ItemCheck_CheckCanUse_Inner",item,false);result.Add(new{id,noItems,cursed,can});
  }return result;
 }
 static List<object> ItemFrames(){
  var result=new List<object>();
  foreach(int id in new[]{3509,24,3507,39})foreach(var scenario in new[]{"baseline","blocked-idle","contact-after-buffs","during-swing","expiry-held","already-animating"}){
   ResetPlayer();((Array)G(player,"inventory")).SetValue(Item(id),0);
   // A stone target within ordinary copper-pick reach; its normal hit cache is preserved for the trajectory.
   var tile=((Array)G(main,"tile")).GetValue(103,118);C(tile,"active",id==3509);S(tile,"type",(ushort)1);
   if(scenario=="blocked-idle"||scenario=="expiry-held")Seed(0,23,scenario=="expiry-held"?2:6);
   if(scenario=="already-animating"){
    Seed(0,23,12);S(player,"itemAnimation",7);S(player,"itemAnimationMax",id==24?20:id==3507?13:id==39?30:23);S(player,"itemTime",0);S(player,"itemTimeMax",0);
   }
   Console.WriteLine("item scenario "+id+" "+scenario);var initialStatus=Status();var initialUse=Use();var rows=new List<object>();int length=scenario=="baseline"?20:34;
   for(int f=0;f<length;f++){
    events.Clear();C(player,"ResetEffects");C(player,"UpdateBuffs",0);C(player,"ProbeExpireBuffs");
    bool add=(scenario=="contact-after-buffs"&&f==0)||(scenario=="during-swing"&&f==1);
    if(add)C(player,"AddBuff",23,240,false);
    bool held=!(f==8||f==25);S(player,"controlUseItem",held);S(main,"mouseX",1656);S(main,"mouseY",1896);S(playerType,"tileTargetX",103);S(playerType,"tileTargetY",118);
    C(player,"ProbeBeginItem");var before=Use();var status=Status();C(player,"ItemCheck");
    rows.Add(new {frame=f,held,add,status,before,after=Use(),targetActive=(bool)C(tile,"active")});
   }result.Add(new{id,scenario,initialStatus,initialUse,rows});
  }return result;
 }
 static List<object> Quick(){
  var result=new List<object>();
  foreach(var name in new[]{"QuickHeal","QuickMana","QuickBuff","QuickGrapple"})foreach(bool cursed in new[]{false,true}){
   ResetPlayer();S(player,"statLife",30);S(player,"statMana",0);S(player,"noItems",cursed);S(player,"cursed",cursed);
   var inv=(Array)G(player,"inventory");int itemId=name=="QuickHeal"?28:name=="QuickMana"?110:name=="QuickBuff"?292:84;
   var item=Item(itemId,5);inv.SetValue(item,10);var before=Use();C(player,name);
   result.Add(new{name,cursed,itemId,before,after=Use(),remaining=(int)G(item,"stack"),status=Status()});
  }return result;
 }
 static List<object> Interactions(){
  var result=new List<object>();
  foreach(bool cursed in new[]{false,true}){
   ResetPlayer();S(player,"noItems",cursed);S(player,"cursed",cursed);
   var inv=(Array)G(player,"inventory");inv.SetValue(Item(9,28),4);
   foreach(var f in main.GetFields(B).Where(f=>f.FieldType.FullName=="Terraria.GameContent.Bestiary.BestiaryDatabase"))f.SetValue(f.IsStatic?null:G(main,"instance"),N(f.FieldType));
   S(main,"BestiaryTracker",N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));S(main,"ShopHelper",N(T("Terraria.GameContent.ShopHelper")));
   var guide=((Array)G(main,"npc")).GetValue(3);C(guide,"SetDefaults",22,N(T("Terraria.NPCSpawnParams")));S(guide,"position",new Vector2(1630,1878));S(guide,"active",true);S(guide,"homeless",true);
   S(main,"mouseLeft",true);S(main,"mouseLeftRelease",true);S(main,"mouseRight",false);
   C(T("Terraria.UI.ItemSlot"),"LeftClick",inv,0,4);
   var canTalk=(bool)playerType.GetProperty("CanBeTalkedTo",B).GetValue(player);
   C(player,"SetTalkNPC",3);
   result.Add(new{name="inventory-and-talk-state",cursed,canTalk,talkNPC=(int)playerType.GetProperty("talkNPC",B).GetValue(player),slotCount=(int)G(inv.GetValue(4),"stack"),mouseId=(int)G(G(main,"mouseItem"),"type"),mouseCount=(int)G(G(main,"mouseItem"),"stack")});
  }return result;
 }
 [MethodImpl(MethodImplOptions.NoInlining)] static void Run(string[] args){
  Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory,"save"));S(T("Terraria.Program"),"SavePath",Path.Combine(AppContext.BaseDirectory,"save"));
  main=T("Terraria.Main");playerType=T("Terraria.Player");var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);
  foreach(var f in main.GetFields(B).Where(f=>f.FieldType.FullName=="Terraria.Achievements.AchievementManager"))f.SetValue(f.IsStatic?null:instance,N(f.FieldType));
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),123));C(main,"Initialize_TileAndNPCData1");
  S(main,"netMode",0);S(main,"dedServ",false);S(main,"gameMenu",false);S(main,"myPlayer",0);S(main,"screenWidth",1120);S(main,"screenHeight",704);S(main,"screenPosition",Vector2.Zero);
  Fill("player",playerType);Fill("npc",T("Terraria.NPC"));Fill("projectile",T("Terraria.Projectile"));Fill("dust",T("Terraria.Dust"));Fill("gore",T("Terraria.Gore"));Fill("item",T("Terraria.WorldItem"));Fill("combatText",T("Terraria.CombatText"));MouseFont();
  S(main,"Map",N(T("Terraria.Map.WorldMap"),200,220));S(main,"maxTilesX",200);S(main,"maxTilesY",220);S(main,"rightWorld",3200f);S(main,"bottomWorld",3520f);S(main,"worldSurface",100d);S(main,"rockLayer",150d);
  var tileType=T("Terraria.Tile");var tiles=Array.CreateInstance(tileType,200,220);
  for(int x=0;x<200;x++)for(int y=0;y<220;y++){var tile=N(tileType);if(y>=120){C(tile,"active",true);S(tile,"type",(ushort)1);}tiles.SetValue(tile,x,y);}S(main,"tile",tiles);((bool[])G(main,"tileSolid"))[1]=true;
  S(main,"mouseX",1656);S(main,"mouseY",1896);S(playerType,"tileTargetX",103);S(playerType,"tileTargetY",118);
  C(T("Terraria.ID.ContentSamples"),"Initialize");
  foreach(var v in File.ReadAllText(Path.Combine(AppContext.BaseDirectory,"proj-hooks.txt")).Split((char[])null,StringSplitOptions.RemoveEmptyEntries))((bool[])G(main,"projHook"))[int.Parse(v)]=true;
  var achievement=N(T("Terraria.Achievements.Achievement"),"BULLDOZER");C(achievement,"AddCondition",N(T("Terraria.GameContent.Achievements.CustomIntCondition"),"Pick",10000));C(main.GetProperty("Achievements",B).GetValue(null),"Register",achievement);
  Textures();var view=N(T("Terraria.Graphics.SpriteViewMatrix"),new object[]{null});C(view,"SetViewportOverride",new Viewport(0,0,1120,704));S(main,"GameViewMatrix",view);
  var timelines=Timelines();Console.WriteLine("timelines complete");var gates=Gates();Console.WriteLine("gates complete");var itemFrames=ItemFrames();Console.WriteLine("items complete");File.WriteAllText(Path.Combine(AppContext.BaseDirectory,"core.json"),JsonSerializer.Serialize(new{timelines,gates,itemFrames}));var quick=Quick();Console.WriteLine("quick complete");var interactions=Interactions();Console.WriteLine("interactions complete");
  using var stream=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(stream,new {desktopSha256=args[1],timelines,gates,itemFrames,quick,interactions});
 }
}
