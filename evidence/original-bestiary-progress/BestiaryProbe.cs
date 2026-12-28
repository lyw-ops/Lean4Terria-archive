using System;using System.IO;using System.Linq;using System.Collections;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;
public static class BestiaryProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);
 static object Call(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static string Where(Exception e){var x=e;while(x.InnerException!=null)x=x.InnerException;return x.GetType().Name+": "+x.Message+" @ "+x.StackTrace?.Split('\n').FirstOrDefault();}
 // provider description, recursively
 static object Provider(object p){
  var t=p.GetType();string kind=t.Name;var d=new Dictionary<string,object>{["kind"]=kind};
  foreach(var f in t.GetFields(F).Where(f=>!f.IsStatic)){var v=f.GetValue(p);
   if(v==null)continue;
   if(v is string||v is int||v is bool)d[f.Name]=v;
   else if(v is string[] sa)d[f.Name]=sa;
   else if(v is Array arr&&arr.GetType().GetElementType().Name=="IBestiaryUICollectionInfoProvider")d[f.Name]=arr.Cast<object>().Select(Provider).ToArray();
   else d[f.Name]="<"+v.GetType().Name+">";}
  return d;
 }
 static object Database(){
  var db=G(main,"BestiaryDB");var entries=(IList)Call(db.GetType(),db,"get_Entries");var rows=new List<object>();
  foreach(var e in entries){var p=G(e,"UIInfoProvider");rows.Add(Provider(p));}
  var credit=(IDictionary)G(T("Terraria.ID.ContentSamples"),"NpcBestiaryCreditIdsByNpcNetIds");var creditRows=new List<object>();foreach(DictionaryEntry kv in credit)creditRows.Add(new{netId=(int)kv.Key,id=(string)kv.Value});
  var gold=((IEnumerable)G(T("Terraria.ID.NPCID+Sets"),"GoldCrittersCollection")).Cast<object>().Select(o=>Convert.ToInt32(o)).ToArray();
  return new{entries=rows,credit=creditRows,goldNetIds=gold,goldCredits=gold.Select(n=>(string)credit[n]).ToArray()};
 }
 static object Report(){var r=Call(main,null,"GetBestiaryProgressReport");var t=r.GetType();return new{total=(int)G(r,"EntriesTotal"),amount=BitConverter.SingleToUInt32Bits((float)G(r,"CompletionAmountTotal")),percent=BitConverter.SingleToUInt32Bits((float)Call(t,r,"get_CompletionPercent"))};}
 static int[] States(){var db=G(main,"BestiaryDB");var entries=(IList)Call(db.GetType(),db,"get_Entries");return entries.Cast<object>().Select(e=>{var p=G(e,"UIInfoProvider");var info=Call(p.GetType(),p,"GetEntryUICollectionInfo");return Convert.ToInt32(G(info,"UnlockState"));}).ToArray();}
 static object Cavern(){var a=(Array)G(T("Terraria.NPC"),"cavernMonsterType");return Enumerable.Range(0,2).Select(i=>Enumerable.Range(0,3).Select(j=>(int)a.GetValue(i,j)).ToArray()).ToArray();}
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));S(main,"dedServ",true);S(main,"netMode",0);
  Call(T("Terraria.Localization.LanguageManager"),G(T("Terraria.Localization.LanguageManager"),"Instance"),"SetLanguage",1);
  Call(main,null,"Initialize_TileAndNPCData1");Call(main,null,"Initialize_TileAndNPCData2");
  S(main,"myPlayer",0);((Array)G(main,"player")).SetValue(N(T("Terraria.Player")),0);
  try{Call(T("Terraria.ID.ContentSamples"),null,"Initialize");}catch(Exception e){Console.WriteLine("CONTENTSAMPLES "+Where(e));throw;}
  Call(T("Terraria.Lang"),null,"InitializeLegacyLocalization");
  string stage="populate";
  try{
   var dbType=T("Terraria.GameContent.Bestiary.BestiaryDatabase");var db=N(dbType);var pop=N(T("Terraria.GameContent.Bestiary.BestiaryDatabaseNPCsPopulator"));
   Call(pop.GetType(),pop,"Populate",db);S(main,"BestiaryDB",db);stage="rebuild";
   Call(T("Terraria.ID.ContentSamples"),null,"RebuildBestiarySortingIDsByBestiaryDatabaseContents",db);
   stage="tracker";S(main,"BestiaryTracker",N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
  }catch(Exception e){Console.WriteLine("STAGE "+stage+" "+Where(e));throw;}
  var table=Database();
  var wfd=N(T("Terraria.IO.WorldFileData"));
  var fixtures=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"fixtures.json"))).RootElement;var rows=new List<object>();
  foreach(var fx in fixtures.GetProperty("fixtures").EnumerateArray()){
   var bytes=Convert.FromBase64String(fx.GetProperty("section").GetString());int worldId=fx.GetProperty("worldId").GetInt32();
   S(main,"ActiveWorldFileData",wfd);((FieldInfo)Field(T("Terraria.IO.WorldFileData"),"WorldId")).SetValue(wfd,worldId);Call(T("Terraria.NPC"),null,"SetWorldSpecificMonstersByWorldID");
   var tracker=N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker"));S(main,"BestiaryTracker",tracker);
   string error=null;try{using var ms=new MemoryStream(bytes);using var br=new BinaryReader(ms);Call(tracker.GetType(),tracker,"Load",br,fx.GetProperty("version").GetInt32());}catch(Exception e){error=Where(e);}
   rows.Add(new{name=fx.GetProperty("name").GetString(),worldId,cavern=Cavern(),error,report=error==null?Report():null,states=error==null?States():null});
  }
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=args[1],database=table,fixtures=rows});Console.WriteLine("captured "+rows.Count+" fixtures; entries "+((System.Collections.IList)G(G(main,"BestiaryDB"),"_entries")).Count);
 }
}
