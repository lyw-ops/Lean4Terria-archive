using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;
public static class GrassProbe {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game;static Type main,wg,tileType;static Array tiles;static int W,H;
 static Type T(string n)=>game.GetType(n,true);
 static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n)=>Field(o.GetType(),n).GetValue(o);static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);
 static object Call(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static object C(object o,string n,params object[] a)=>Call(o.GetType(),o,n,a);
 // ---- recording ----
 static List<object> events=new List<object>();static Dictionary<object,(int,int)> where=new Dictionary<object,(int,int)>(ReferenceEqualityComparer.Instance);
 static object Cell(int x,int y){if(x<0||y<0||x>=W||y>=H)return null;var t=tiles.GetValue(x,y);return new[]{(bool)C(t,"active")?1:0,Convert.ToInt32(G(t,"type")),Convert.ToInt32(G(t,"liquid")),(bool)C(t,"lava")?1:0,Convert.ToInt32(C(t,"color")),(bool)C(t,"fullbrightBlock")?1:0,(bool)C(t,"invisibleBlock")?1:0,Convert.ToInt32(G(t,"wall"))};}
 static object Around(int x,int y){var l=new List<object>();for(int dx=-1;dx<=1;dx++)for(int dy=-1;dy<=1;dy++)l.Add(Cell(x+dx,y+dy));return l;}
 public static void CaptureFrame(int x,int y,bool reset)=>events.Add(new{kind="frame",x,y,reset,around=Around(x,y)});
 public static void CapturePlace(int x,int y,int type,bool mute,bool forced,int plr,int style)=>events.Add(new{kind="place",x,y,type,mute,forced,plr,style});
 public static void SetType(object tile,ushort value){var (x,y)=where[tile];var before=Convert.ToInt32(G(tile,"type"));S(tile,"type",value);events.Add(new{kind="setType",x,y,from=before,to=(int)value});}
 static int[][] grid;
 static object GridDiff(){var diff=new List<object>();for(int x=0;x<W;x++)for(int y=0;y<H;y++){var c=(int[])Cell(x,y);int k=x*H+y;if(grid[k]==null||!c.SequenceEqual(grid[k])){grid[k]=c;diff.Add(new{x,y,cell=c});}}return diff;}
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 static void SetCell(int x,int y,bool active,int type,int liquid,bool lava,int paint,bool fb,bool inv,int wall=0){var t=tiles.GetValue(x,y);S(t,"wall",(ushort)wall);C(t,"active",active);S(t,"type",(ushort)type);S(t,"liquid",(byte)liquid);C(t,"lava",lava);C(t,"color",(byte)paint);C(t,"fullbrightBlock",fb);C(t,"invisibleBlock",inv);}
 static object Cache(JsonElement c){var o=N(T("Terraria.TileColorCache"));S(o,"Color",(byte)c[0].GetInt32());S(o,"FullBright",c[1].GetInt32()!=0);S(o,"Invisible",c[2].GetInt32()!=0);return o;}
 static object Step(JsonElement op){
  events=new List<object>();string kind=op.GetProperty("op").GetString();string error=null;object result=null;
  try{
   switch(kind){
    case "spread":Call(wg,null,"SpreadGrass",op.GetProperty("x").GetInt32(),op.GetProperty("y").GetInt32(),op.GetProperty("dirt").GetInt32(),op.GetProperty("grass").GetInt32(),op.GetProperty("repeat").GetBoolean(),Cache(op.GetProperty("color")));break;
    case "growth":Call(wg,null,"UpdateWorld_GrassGrowth",op.GetProperty("i").GetInt32(),op.GetProperty("j").GetInt32(),op.GetProperty("minI").GetInt32(),op.GetProperty("maxI").GetInt32(),op.GetProperty("minJ").GetInt32(),op.GetProperty("maxJ").GetInt32(),op.GetProperty("underground").GetBoolean());break;
    case "walls":Call(wg,null,"SpreadGrassWalls",op.GetProperty("range").GetInt32(),op.GetProperty("x").GetInt32(),op.GetProperty("y").GetInt32());break;
    case "edit":SetCell(op.GetProperty("x").GetInt32(),op.GetProperty("y").GetInt32(),op.GetProperty("active").GetBoolean(),op.GetProperty("type").GetInt32(),op.GetProperty("liquid").GetInt32(),op.GetProperty("lava").GetBoolean(),0,false,false,op.TryGetProperty("wall",out var wv)?wv.GetInt32():0);break;
    default:throw new Exception("unknown op "+kind);
   }
  }catch(Exception e){var x=e;while(x.InnerException!=null)x=x.InnerException;error=x.GetType().Name+": "+x.Message;}
  return new{op=kind,error,events,diff=GridDiff(),random=Rng(),grassSpread=Convert.ToInt32(G(wg,"grassSpread"))};
 }
 static object Table(){
  int count=Convert.ToInt32(G(T("Terraria.ID.TileID"),"Count").ToString());var sets=T("Terraria.ID.TileID+Sets");
  bool[] B(Type t,string n,int len)=>Enumerable.Range(0,Math.Min(len,((Array)G(t,n)).Length)).Select(i=>Convert.ToBoolean(((Array)G(t,n)).GetValue(i))).ToArray();
  var conv=game.GetTypes().First(t=>t.Name=="Conversion"&&t.GetField("Grass",F)!=null);
  var wsets=T("Terraria.ID.WallID+Sets");bool[] WB(string n){var a=(Array)G(wsets,n);return Enumerable.Range(0,a.Length).Select(i=>Convert.ToBoolean(a.GetValue(i))).ToArray();}
  int[] ids(bool[] a)=>Enumerable.Range(0,a.Length).Where(i=>a[i]).ToArray();
  return new{count,tileSolid=ids(B(main,"tileSolid",count)),clearable=ids(B(sets,"CanBeClearedDuringGeneration",count)),conversionGrass=ids(B(conv,"Grass",count)),
   treeTypes=Enumerable.Range(0,count).Where(i=>(bool)Call(wg,null,"IsTreeType",i)).ToArray(),
   spreadsCrimson=ids(B(sets,"SpreadsCrimson",count)),spreadsCorruption=ids(B(sets,"SpreadsCorruption",count)),spreadsHallow=ids(B(sets,"SpreadsHallow",count)),
   wallCount=Convert.ToInt32(G(T("Terraria.ID.WallID"),"Count").ToString()),wallSpreadsCrimson=ids(WB("SpreadsCrimson")),wallSpreadsCorruption=ids(WB("SpreadsCorruption")),wallSpreadsHallow=ids(WB("SpreadsHallow")),allowedToSpreadInfections=Convert.ToBoolean(G(wg,"AllowedToSpreadInfections")),halloween=Convert.ToBoolean(G(main,"halloween"))};
 }
 public static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
  game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));main=T("Terraria.Main");wg=T("Terraria.WorldGen");tileType=T("Terraria.Tile");
  S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));var inst=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(inst);S(main,"instance",inst);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));Call(main,null,"Initialize_TileAndNPCData1");Call(main,null,"Initialize_TileAndNPCData2");
  S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);S(main,"halloween",false);
  using var doc=JsonDocument.Parse(File.ReadAllText(Path.Combine(root,"scenarios.json")));var table=Table();var outScenarios=new List<object>();
  foreach(var sc in doc.RootElement.GetProperty("scenarios").EnumerateArray()){
   W=sc.GetProperty("w").GetInt32();H=sc.GetProperty("h").GetInt32();S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",sc.GetProperty("surface").GetDouble());
   S(wg,"growGrassUnderground",sc.GetProperty("growUnderground").GetBoolean());S(wg,"isGeneratingOrLoadingWorld",false);S(wg,"grassSpread",0);
   tiles=Array.CreateInstance(tileType,W,H);where.Clear();for(int x=0;x<W;x++)for(int y=0;y<H;y++){var t=N(tileType);tiles.SetValue(t,x,y);where[t]=(x,y);}S(main,"tile",tiles);
   foreach(var e in sc.GetProperty("tiles").EnumerateArray()){var a=e.EnumerateArray().Select(v=>v.GetInt32()).ToArray();SetCell(a[0],a[1],a[2]!=0,a[3],a[4],a[5]!=0,a[6],a[7]!=0,a[8]!=0,a.Length>9?a[9]:0);}
   S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),sc.GetProperty("seed").GetInt32()));
   grid=new int[W*H][];events=new List<object>();var initial=new{diff=GridDiff(),random=Rng()};var steps=new List<object>();
   foreach(var op in sc.GetProperty("calls").EnumerateArray())steps.Add(Step(op));
   outScenarios.Add(new{name=sc.GetProperty("name").GetString(),spec=JsonSerializer.SerializeToElement(sc),initial,steps});
  }
  using var stream=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(stream,new{desktopSha256=args[1],table,scenarios=outScenarios});Console.WriteLine("captured "+outScenarios.Count+" scenarios");
 }
}
