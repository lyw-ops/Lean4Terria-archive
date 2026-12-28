using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;
// GraniteProbe: EnemyProbe (stage 1) plus: hits set justHit as StrikeNPC_Inner does; prefix pools for declared items (pools=);
// mode=natural: Main A's night_zombie_contact world loaded by the real WorldFile loader, A's start cells applied, the player at A's
// recorded tick positions, the NPC born through the real Spawner.SpawnNPC at A's update-38 birth (51832, 8288).
// Real, unmodified desktop 1.4.5.8 methods on a physical private copy, called by reflection, client mode (not dedServ):
//  - a cave arena world (declared tiles), one active player (declared position each frame);
//  - an NPC born through the real Spawner.SpawnNPC (after SetSpawnFlags for the player), then NPC.UpdateNPC(i) per frame;
//  - declared hit events: life -= damage, then the real HitEffect(direction, damage) and, when life <= 0, the real checkDead()
//    (NPCLoot and its item drops);
//  - every frame: the NPC's fields, NPC.gravity, the player's nearbyActiveNPCs, Main.rand (table + cursor); per event: the new
//    dust, gore and items (slot order) and Main.rand.
// Textures: FindFrame / NewGore read TextureAssets sizes; unloaded assets are replaced by objects that report the declared
// width / height of the real XNB files (args NAME=WxH). Nothing of Terraria.exe is modified.
static class UndergroundProbe{
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 static Assembly game,relogic,fna;static Type main,playerT,spawnerT,npcT,tileT;
 static Type T(string n)=>game.GetType(n,true);static FieldInfo Field(Type t,string n){for(var c=t;c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 static object G(Type t,string n)=>Field(t,n).GetValue(null);static object G(object o,string n){for(var c=o.GetType();c!=null;c=c.BaseType){var f=c.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f.GetValue(o);var pr=c.GetProperty(n,F|BindingFlags.DeclaredOnly);if(pr!=null&&pr.GetIndexParameters().Length==0)return pr.GetValue(o);}throw new MissingFieldException(o.GetType().FullName,n);}static void S(Type t,string n,object v)=>Field(t,n).SetValue(null,v);static void S(object o,string n,object v)=>Field(o.GetType(),n).SetValue(o,v);
 static object N(Type t,params object[] a)=>a.Length==0?Activator.CreateInstance(t,true):Activator.CreateInstance(t,F,null,a,null);static object C(Type t,object o,string n,params object[] a)=>t.InvokeMember(n,F|BindingFlags.InvokeMethod|BindingFlags.OptionalParamBinding,null,o,a);
 static uint U(float v)=>BitConverter.SingleToUInt32Bits(v);static ulong UD(double v)=>BitConverter.DoubleToUInt64Bits(v);
 static object Rng(){var r=G(main,"rand");return new{table=((int[])G(r,"SeedArray")).Clone(),index=Convert.ToInt32(G(r,"inext"))};}
 const int W=400,H=600;const double Surface=150,Rock=250;static Array tiles;
 static object Tile(int x,int y)=>tiles.GetValue(x,y);
 static void Put(int x,int y,int type,bool active=true,int slope=0,bool half=false){var t=Tile(x,y);C(tileT,t,"active",active);S(t,"type",(ushort)type);C(tileT,t,"slope",(byte)slope);C(tileT,t,"halfBrick",half);}
 static void Clear(int x,int y){var t=Tile(x,y);C(tileT,t,"active",false);S(t,"type",(ushort)0);C(tileT,t,"slope",(byte)0);C(tileT,t,"halfBrick",false);S(t,"wall",(ushort)0);S(t,"liquid",(byte)0);}
 static void FakeAsset(Array arr,int index,int w,int h){var at=arr.GetType().GetElementType();var tt=fna.GetType("Microsoft.Xna.Framework.Graphics.Texture2D");
  var tex=RuntimeHelpers.GetUninitializedObject(tt);GC.SuppressFinalize(tex);S(tex,"<Width>k__BackingField",w);S(tex,"<Height>k__BackingField",h);
  var a=RuntimeHelpers.GetUninitializedObject(at);GC.SuppressFinalize(a);S(a,"<Value>k__BackingField",tex);var st=Field(at,"<State>k__BackingField");st.SetValue(a,Enum.Parse(st.FieldType,"Loaded"));S(a,"<Name>k__BackingField","fake");arr.SetValue(a,index);}
 // ---- fields recorded per frame
 static object NpcState(object n){var p=(Vector2)G(n,"position");var v=(Vector2)G(n,"velocity");var ai=(float[])G(n,"ai");var la=(float[])G(n,"localAI");var fr=(Rectangle)G(n,"frame");
  return new{active=(bool)G(n,"active"),type=(int)G(n,"type"),netID=(int)G(n,"netID"),position=new[]{U(p.X),U(p.Y)},velocity=new[]{U(v.X),U(v.Y)},width=(int)G(n,"width"),height=(int)G(n,"height"),
   direction=(int)G(n,"direction"),directionY=(int)G(n,"directionY"),spriteDirection=(int)G(n,"spriteDirection"),target=(int)G(n,"target"),
   ai=ai.Select(U).ToArray(),localAI=la.Select(U).ToArray(),frameY=fr.Y,frameH=fr.Height,frameCounter=UD((double)G(n,"frameCounter")),rotation=U((float)G(n,"rotation")),
   collideX=(bool)G(n,"collideX"),collideY=(bool)G(n,"collideY"),timeLeft=(int)G(n,"timeLeft"),life=(int)G(n,"life"),noGravity=(bool)G(n,"noGravity"),wet=(bool)G(n,"wet"),
   gfxOffY=U((float)G(n,"gfxOffY")),stepSpeed=U((float)G(n,"stepSpeed")),stairFall=(bool)G(n,"stairFall"),netUpdate=(bool)G(n,"netUpdate"),soundDelay=(int)G(n,"soundDelay"),
   alpha=(int)G(n,"alpha"),damage=(int)G(n,"damage"),defense=(int)G(n,"defense"),lifeMax=(int)G(n,"lifeMax"),knockBackResist=U((float)G(n,"knockBackResist")),value=U((float)G(n,"value")),
   scale=U((float)G(n,"scale")),npcSlots=U((float)G(n,"npcSlots")),aiStyle=(int)G(n,"aiStyle"),aiAction=(int)G(n,"aiAction"),justHit=(bool)G(n,"justHit"),
   oldVelocity=new[]{U(((Vector2)G(n,"oldVelocity")).X),U(((Vector2)G(n,"oldVelocity")).Y)},immune0=((int[])G(n,"immune"))[0],color=((Color)G(n,"color")).PackedValue,
   lavaImmune=(bool)G(n,"lavaImmune"),noTileCollide=(bool)G(n,"noTileCollide"),knockBack0=0};}
 static List<object> NewDust(HashSet<int> before){var d=(Array)G(main,"dust");var l=new List<object>();for(int i=0;i<d.Length;i++){var x=d.GetValue(i);if(x==null||!(bool)G(x,"active")||before.Contains(i))continue;var p=(Vector2)G(x,"position");var v=(Vector2)G(x,"velocity");var fr=(Rectangle)G(x,"frame");
  l.Add(new{slot=i,type=(int)G(x,"type"),position=new[]{U(p.X),U(p.Y)},velocity=new[]{U(v.X),U(v.Y)},scale=U((float)G(x,"scale")),alpha=(int)G(x,"alpha"),rotation=U((float)G(x,"rotation")),noGravity=(bool)G(x,"noGravity"),color=((Color)G(x,"color")).PackedValue,frame=new[]{fr.X,fr.Y,fr.Width,fr.Height}});}return l;}
 static HashSet<int> ActiveSlots(string arr){var d=(Array)G(main,arr);var s=new HashSet<int>();for(int i=0;i<d.Length;i++){var x=d.GetValue(i);if(x!=null&&(bool)G(x,"active"))s.Add(i);}return s;}
 static List<object> NewGore(HashSet<int> before){var d=(Array)G(main,"gore");var l=new List<object>();for(int i=0;i<d.Length;i++){var x=d.GetValue(i);if(x==null||!(bool)G(x,"active")||before.Contains(i))continue;var p=(Vector2)G(x,"position");var v=(Vector2)G(x,"velocity");
  l.Add(new{slot=i,type=(int)G(x,"type"),position=new[]{U(p.X),U(p.Y)},velocity=new[]{U(v.X),U(v.Y)},scale=U((float)G(x,"scale")),rotation=U((float)G(x,"rotation")),timeLeft=(int)G(x,"timeLeft"),sticky=(bool)G(x,"sticky")});}return l;}
 static List<object> NewItems(HashSet<int> before){var d=(Array)G(main,"item");var l=new List<object>();for(int i=0;i<d.Length;i++){var x=d.GetValue(i);if(x==null||!(bool)G(x,"active")||before.Contains(i))continue;var p=(Vector2)G(x,"position");var v=(Vector2)G(x,"velocity");
  l.Add(new{slot=i,type=(int)G(x,"type"),stack=(int)G(x,"stack"),prefix=Convert.ToInt32(G(x,"prefix")),position=new[]{U(p.X),U(p.Y)},velocity=new[]{U(v.X),U(v.Y)}});}return l;}
 static void ResetPools(){foreach(var (arr,tn) in new[]{("dust","Terraria.Dust"),("gore","Terraria.Gore"),("item","Terraria.Item")}){var a=(Array)G(main,arr);var et=a.GetType().GetElementType();for(int i=0;i<a.Length;i++){var o=N(et);a.SetValue(o,i);}}}
 static void ClearNpcs(){Array.Clear((int[])G(npcT,"spawnSlotProtected"));var a=(Array)G(main,"npc");for(int i=0;i<a.Length;i++){var n=N(npcT);S(n,"whoAmI",i);a.SetValue(n,i);}}
 // ---- arena: stone block x0-30..x1+30, y0-20..y1+20; air room x0..x1, y0..y1; platforms, floor bumps, slopes and pillars
 static List<int[]> Arena(Random r,int x0,int x1,int y0,int y1){var cells=new List<int[]>();
  for(int x=x0-30;x<=x1+30;x++)for(int y=y0-20;y<=y1+20;y++){bool air=x>=x0&&x<=x1&&y>=y0&&y<=y1;if(air)Clear(x,y);else{Put(x,y,1);cells.Add(new[]{x,y,1,0,0});}}
  int plats=r.Next(0,3);for(int k=0;k<plats;k++){int py=r.Next(y0+4,y1-2),px=r.Next(x0+2,x1-12),len=r.Next(4,12);for(int x=px;x<px+len;x++){Put(x,py,19);cells.Add(new[]{x,py,19,0,0});}}
  int bumps=r.Next(0,6);for(int k=0;k<bumps;k++){int bx=r.Next(x0,x1+1);int kind=r.Next(4);if(kind==0){Put(bx,y1,1,true,0,true);cells.Add(new[]{bx,y1,1,0,1});}else if(kind<3){int s=r.Next(1,5);Put(bx,y1,1,true,s,false);cells.Add(new[]{bx,y1,1,s,0});}else{int h=r.Next(1,4);for(int y=y1-h+1;y<=y1;y++){Put(bx,y,1);cells.Add(new[]{bx,y,1,0,0});}}}
  if(Mode=="focus"){FocusWallX=FocusDir>0?x0+FocusOff:x1-FocusOff;FocusGap=r.Next(y0,y0+4);int wx=FocusWallX,gap=FocusGap;for(int y=y0;y<=y1;y++){if(y>=gap&&y<gap+3)continue;Put(wx,y,1);cells.Add(new[]{wx,y,1,0,0});}}
  else if((Mode=="flight"||Mode=="expert")&&x1-x0>24){int walls=r.Next(1,3);for(int k=0;k<walls;k++){int wx=r.Next(x0+6,x1-6);int gap=r.Next(y0,y1-3);for(int y=y0;y<=y1;y++){if(y>=gap&&y<gap+3)continue;Put(wx,y,1);cells.Add(new[]{wx,y,1,0,0});}}}
  return cells;}
 static void ClearArena(int x0,int x1,int y0,int y1){for(int x=x0-30;x<=x1+30;x++)for(int y=y0-20;y<=y1+20;y++)Clear(x,y);}
 static string Mode="mixed";static int FocusWallX,FocusGap,FocusDir,FocusOff,FocusNear;
 static object Case(int id,Random r,int type,int frames,int seed,int burn,float luck,bool dayTime){
  ClearNpcs();ResetPools();S(main,"dayTime",dayTime);S(main,"time",dayTime?20000d:10000d);
  bool focus=Mode=="focus";
  // mode=focus: a wide room (w 80..120, h 22..30) with one wall whose 3-tile gap is in the top rows; the granite elemental is born
  // 12..24 tiles from the wall at the gap's row, the player stands on the floor 36..52 tiles (576..832 px) away from it,
  // beyond the wall (the straight line is blocked, the level ray through the gap is clear), so the horizontal detour point (player x, elemental y) is 600..800 px away
  int x0=r.Next(80,200),w=focus?r.Next(80,120):r.Next(18,80),y0=r.Next(320,480),h=focus?r.Next(22,30):r.Next(8,30);int x1=x0+w,y1=y0+h;
  if(focus){FocusDir=r.Next(2)==0?1:-1;FocusNear=r.Next(12,25);FocusOff=FocusNear+r.Next(3,8);}
  var cells=Arena(r,x0,x1,y0,y1);
  // player (20x42) standing at a floor point or floating inside, moving by a declared step every few frames
  float px=(r.Next(x0+1,x1-1))*16,py=(y1+1)*16-42;if(r.Next(3)==0)py=r.Next(y0*16,(y1-2)*16);
  int fbx=0,fby=0;if(focus){py=(y1+1)*16-42;int dt=r.Next(36,53);fbx=FocusWallX-FocusDir*FocusNear;fby=FocusGap+1;px=(fbx+FocusDir*dt)*16;px=Math.Clamp(px,(x0+1)*16,(x1-1)*16);}
  var plr=N(playerT);S(plr,"active",true);S(plr,"whoAmI",0);S(plr,"position",new Vector2(px,py));S(plr,"luck",luck);S(plr,"statLifeMax",100);S(plr,"statLifeMax2",100);S(plr,"statLife",100);((Array)G(main,"player")).SetValue(plr,0);
  var rng=N(T("Terraria.Utilities.UnifiedRandom"),seed);for(int k=0;k<burn;k++)C(rng.GetType(),rng,"Next");S(main,"rand",rng);
  var sp=N(spawnerT);C(spawnerT,sp,"SetSpawnFlags",plr);
  int bx=r.Next(x0+1,x1),by=r.Next(y0+2,y1+2);if(focus){bx=fbx;by=fby;}var birthRng=Rng();
  var born=C(spawnerT,sp,"SpawnNPC",bx*16+8,by*16,type,0,0f,0f,0f,0f,255);int slot=(int)G(born,"whoAmI");var afterBirth=Rng();var birthState=NpcState(born);
  var list=new List<object>();var events=new List<object>();var moves=new List<object>();string fail=null;
  float vx=0,vy=0;
  try{
   for(int f=0;f<frames;f++){
    if(focus){if(r.Next(40)==0){vx=(float)(r.NextDouble()*0.8-0.4);vy=0;}}
    else if(r.Next(40)==0){vx=(float)(r.NextDouble()*6-3);vy=r.Next(3)==0?(float)(r.NextDouble()*4-2):0;}
    if(vx!=0||vy!=0){var pp=(Vector2)G(plr,"position");var np=new Vector2(Math.Clamp(pp.X+vx,(x0+1)*16,(x1-1)*16),Math.Clamp(pp.Y+vy,y0*16,(y1+1)*16-42));S(plr,"position",np);}
    var ppos=(Vector2)G(plr,"position");moves.Add(new[]{U(ppos.X),U(ppos.Y)});
    S(main,"screenPosition",new Vector2(ppos.X+10-960,ppos.Y+21-540));S(plr,"nearbyActiveNPCs",0f);
    var npc=((Array)G(main,"npc")).GetValue(slot);
    if(!(bool)G(npc,"active"))break;
    C(npcT,npc,"UpdateNPC",slot);
    list.Add(new{frame=f,npc=NpcState(npc),gravity=U((float)G(npcT,"gravity")),nearby=U((float)G(plr,"nearbyActiveNPCs")),rng=Rng()});
    bool kill=Mode=="loot";
    if((bool)G(npc,"active")&&(kill||(f>=20&&r.Next(Mode=="flight"||focus?900:Mode=="expert"?60:220)==0))){
     int dmg=kill?(int)G(npc,"life")+r.Next(0,20):Mode=="expert"?r.Next(1,6):r.Next(1,(int)G(npc,"lifeMax")+12);int dir=r.Next(2)==0?-1:1;var d0=ActiveSlots("dust");var g0=ActiveSlots("gore");var i0=ActiveSlots("item");var before=Rng();
     S(npc,"justHit",true);S(npc,"life",(int)G(npc,"life")-dmg);C(npcT,npc,"HitEffect",dir,(double)dmg);var afterHit=Rng();var dust=NewDust(d0);var gore=NewGore(g0);
     object loot=null;bool dead=(int)G(npc,"life")<=0;var npcAtDeath=NpcState(npc);if(dead){var i1=ActiveSlots("item");C(npcT,npc,"checkDead");loot=new{items=NewItems(i1),rng=Rng(),active=(bool)G(npc,"active")};}
     events.Add(new{frame=f,damage=dmg,direction=dir,before,afterHit,dust,gore,dead,npcAtDeath,loot});
     if(dead)break;}
   }}catch(Exception e){fail=(e.InnerException??e).ToString();}
  ClearArena(x0,x1,y0,y1);
  return new{id,type,seed,burn,luck=U(luck),dayTime,room=new[]{x0,x1,y0,y1},cells,player=new[]{U(px),U(py)},birthTile=new[]{bx,by},birthRng,afterBirth,slot,birth=birthState,moves,frames=list,events,failure=fail};}

 static bool Opt(string a)=>a.StartsWith("mode=")||a.StartsWith("pools=")||a.StartsWith("world=")||a.StartsWith("scenario=")||a.StartsWith("hits=");
 static object NaturalOut=null;
 // one cell as A's start dump: [x, y, type, active, half, slope, inActive, frameX, frameY, wall, liquid, liquidType]
 static int[] Cell(int x,int y){var t=Tile(x,y);int B(string n)=>Convert.ToInt32(C(tileT,t,n));
  return new[]{x,y,Convert.ToInt32(G(t,"type")),(bool)C(tileT,t,"active")?1:0,(bool)C(tileT,t,"halfBrick")?1:0,B("slope"),(bool)C(tileT,t,"inActive")?1:0,Convert.ToInt32(G(t,"frameX")),Convert.ToInt32(G(t,"frameY")),Convert.ToInt32(G(t,"wall")),Convert.ToInt32(G(t,"liquid")),B("liquidType")};}
 static void SetCell(int[] v){var t=Tile(v[0],v[1]);C(tileT,t,"active",v[3]!=0);S(t,"type",(ushort)v[2]);C(tileT,t,"halfBrick",v[4]!=0);C(tileT,t,"slope",(byte)v[5]);C(tileT,t,"inActive",v[6]!=0);
  S(t,"frameX",(short)v[7]);S(t,"frameY",(short)v[8]);S(t,"wall",(ushort)v[9]);S(t,"liquid",(byte)v[10]);C(tileT,t,"liquidType",v[11]);}
 static object Natural(string worldPath,string scenarioPath,int type,int frames){
  // the world through the real loader: format header, header (WorldGen.clearWorld inside), tiles
  var lt=T("Terraria.Localization.LocalizedText");var gen=Array.CreateInstance(lt,200);for(int i=0;i<gen.Length;i++)gen.SetValue(N(lt,"gen."+i,""),i);S(T("Terraria.Lang"),"gen",gen);
  C(T("Terraria.ID.TileID+Sets"),null,"PostSetupContent");var wf=T("Terraria.IO.WorldFile");S(main,"ActiveWorldFileData",N(T("Terraria.IO.WorldFileData"),worldPath,false));
  var steps=new List<string>();
  using(var br=new BinaryReader(File.OpenRead(worldPath))){
   var hdr=new object[]{br,null,null};var ok=(bool)wf.GetMethod("LoadFileFormatHeader",F).Invoke(null,hdr);var positions=(int[])hdr[2];steps.Add("format "+ok+" positions "+string.Join(",",positions.Take(4)));
   br.BaseStream.Position=positions[0];try{C(wf,null,"LoadHeader",br);}catch(Exception e){steps.Add("LoadHeader stopped in "+((e.InnerException??e).StackTrace.Split('\n')[0].Trim()));}
   int mx=(int)G(main,"maxTilesX"),my=(int)G(main,"maxTilesY");steps.Add("size "+mx+"x"+my);var arr=Array.CreateInstance(tileT,8401,2401);for(int x=0;x<mx;x++)for(int y=0;y<my;y++)arr.SetValue(N(tileT),x,y);S(main,"tile",arr);
   try{C(wf,null,"LoadWorldFlags",br,(int)G(wf,"_versionNumber"));}catch(Exception e){steps.Add("LoadWorldFlags stopped in "+((e.InnerException??e).StackTrace.Split('\n')[0].Trim()));}steps.Add("header at "+br.BaseStream.Position+" expect "+positions[1]);
   br.BaseStream.Position=positions[1];var wg=T("Terraria.WorldGen");if(G(wg,"tileCounts")==null)S(wg,"tileCounts",new int[(ushort)G(T("Terraria.ID.TileID"),"Count")]);try{C(wf,null,"LoadWorldTiles",br,(bool[])hdr[1]);}catch(Exception e){var ie=e.InnerException??e;var fr0=new System.Diagnostics.StackTrace(ie,false).GetFrame(0);steps.Add("LoadWorldTiles stopped in "+fr0.GetMethod().Name+" IL_"+fr0.GetILOffset().ToString("x4")+" "+ie.GetType().Name);}steps.Add("tiles at "+br.BaseStream.Position+" expect "+positions[2]);}
  tiles=(Array)G(main,"tile");
  var sc=JsonDocument.Parse(File.ReadAllText(scenarioPath)).RootElement;
  // A's start cells (the scenario fixture applied, as A's run recorded them before update 1)
  foreach(var c in sc.GetProperty("start").GetProperty("tiles").EnumerateArray())SetCell(c.EnumerateArray().Select(e=>e.GetInt32()).ToArray());
  NaturalSteps=steps;Scenario=sc;return null;}
 static List<string> NaturalSteps;static JsonElement Scenario;
 // one natural run from the update-38 birth; hit plan "frame:damage:direction,…" (damage k = kill: life + 3)
 static object NaturalRun(int id,int type,int frames,string plan){var sc=Scenario;
  var rows=sc.GetProperty("rows").EnumerateArray().ToList();
  Vector2 V(JsonElement e){var a=e.EnumerateArray().Select(x=>BitConverter.UInt32BitsToSingle(x.GetUInt32())).ToArray();return new Vector2(a[0],a[1]);}
  ClearNpcs();ResetPools();S(main,"dayTime",false);S(main,"time",0d);
  var plr=N(playerT);S(plr,"active",true);S(plr,"whoAmI",0);S(plr,"statLifeMax",100);S(plr,"statLifeMax2",100);S(plr,"statLife",100);((Array)G(main,"player")).SetValue(plr,0);
  S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));
  const int tick0=38;S(plr,"position",V(rows[tick0-1].GetProperty("player").GetProperty("position")));
  var sp=N(spawnerT);var birthRng=Rng();var born=C(spawnerT,sp,"SpawnNPC",51832,8288,type,0,0f,0f,0f,0f,255);int slot=(int)G(born,"whoAmI");var afterBirth=Rng();var birthState=NpcState(born);
  var list=new List<object>();var moves=new List<object>();var events=new List<object>();var recorded=new List<object>();string fail=null;
  var hits=plan=="-"?new string[0][]:plan.Split(',').Select(h=>h.Split(':')).ToArray();
  try{for(int f=0;f<frames;f++){int ti=tick0-1+f;var ppos=ti<rows.Count?V(rows[ti].GetProperty("player").GetProperty("position")):(Vector2)G(plr,"position");S(plr,"position",ppos);moves.Add(new[]{U(ppos.X),U(ppos.Y)});
    if(ti<rows.Count){var s1=rows[ti].GetProperty("slots")[1];recorded.Add(new{tick=rows[ti].GetProperty("tick").GetInt32(),frame=f,active=s1.GetProperty("active").GetBoolean(),netID=s1.GetProperty("netID").GetInt32(),position=s1.GetProperty("position").EnumerateArray().Select(x=>x.GetUInt32()).ToArray()});}
    S(main,"screenPosition",new Vector2(ppos.X+10-960,ppos.Y+21-540));S(plr,"nearbyActiveNPCs",0f);
    var npc=((Array)G(main,"npc")).GetValue(slot);if(!(bool)G(npc,"active"))break;
    C(npcT,npc,"UpdateNPC",slot);list.Add(new{frame=f,npc=NpcState(npc),gravity=U((float)G(npcT,"gravity")),nearby=U((float)G(plr,"nearbyActiveNPCs")),rng=Rng()});
    var h=hits.FirstOrDefault(x=>int.Parse(x[0])==f);if(h!=null&&(bool)G(npc,"active")){int dmg=h[1]=="k"?(int)G(npc,"life")+3:int.Parse(h[1]);int dir=int.Parse(h[2]);var d0=ActiveSlots("dust");var g0=ActiveSlots("gore");var i0=ActiveSlots("item");var before=Rng();
     S(npc,"justHit",true);S(npc,"life",(int)G(npc,"life")-dmg);C(npcT,npc,"HitEffect",dir,(double)dmg);var afterHit=Rng();var dust=NewDust(d0);var gore=NewGore(g0);
     object loot=null;bool dead=(int)G(npc,"life")<=0;var npcAtDeath=NpcState(npc);if(dead){var i1=ActiveSlots("item");C(npcT,npc,"checkDead");loot=new{items=NewItems(i1),rng=Rng(),active=(bool)G(npc,"active")};}
     events.Add(new{frame=f,damage=dmg,direction=dir,before,afterHit,dust,gore,dead,npcAtDeath,loot});if(dead)break;}}}
  catch(Exception e){fail=(e.InnerException??e).ToString();}
  // the region the NPC and the line to the player cross, as cells; solidity of every tile type in it
  var cells=new List<int[]>();var seen=new SortedSet<int>();for(int x=3170;x<3310;x++)for(int y=470;y<600;y++){var c=Cell(x,y);cells.Add(c);if(c[3]!=0)seen.Add(c[2]);}
  var solid=(bool[])G(main,"tileSolid");var top=(bool[])G(main,"tileSolidTop");
  NaturalOut=new{world=Scenario.GetProperty("world").GetString(),steps=NaturalSteps,maxTilesX=(int)G(main,"maxTilesX"),maxTilesY=(int)G(main,"maxTilesY"),worldSurface=UD((double)G(main,"worldSurface")),rockLayer=UD((double)G(main,"rockLayer")),
   activeTime=(int)G(npcT,"activeTime"),expert=(bool)C(main,null,"get_expertMode"),tileRules=seen.ToDictionary(t=>t.ToString(),t=>new[]{solid[t],top[t]})};
  return new{id,plan,type,seed=42,burn=0,luck=0u,dayTime=false,room=new[]{3170,3309,470,599},cells,player=moves.Count>0?moves[0]:null,birthTile=new[]{3239,518},birthRng,afterBirth,slot,birth=birthState,moves,frames=list,events,recorded,failure=fail};}
 static void Main(string[] args){
  var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,a)=>{var p=Path.Combine(root,a.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));
  relogic=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"ReLogic.dll"));fna=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"FNA.dll"));
  main=T("Terraria.Main");playerT=T("Terraria.Player");spawnerT=T("Terraria.NPC+Spawner");npcT=T("Terraria.NPC");tileT=T("Terraria.Tile");S(T("Terraria.Program"),"SavePath",Path.Combine(root,"save"));
  var instance=RuntimeHelpers.GetUninitializedObject(main);GC.SuppressFinalize(instance);S(main,"instance",instance);S(main,"rand",N(T("Terraria.Utilities.UnifiedRandom"),42));C(main,null,"Initialize_TileAndNPCData1");C(main,null,"Initialize_TileAndNPCData2");S(main,"myPlayer",0);S(main,"netMode",0);S(main,"dedServ",true);C(T("Terraria.Lighting"),null,"Initialize");RuntimeHelpers.RunClassConstructor(T("Terraria.GameContent.TownNPCProfiles").TypeHandle);S(main,"dedServ",false);S(main,"gameMenu",false);
  // (fixture) the drop database and resolver as Main.Initialize_AlmostEverything builds them; a fresh bestiary tracker
  var db=N(T("Terraria.GameContent.ItemDropRules.ItemDropDatabase"));C(db.GetType(),db,"Populate");S(main,"ItemDropsDB",db);S(main,"ItemDropSolver",N(T("Terraria.GameContent.ItemDropRules.ItemDropResolver"),db));
  S(main,"BestiaryTracker",N(T("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
  S(npcT,"savedBartender",true);S(npcT,"savedAngler",true);S(npcT,"downedBoss3",false);S(main,"screenWidth",1920);S(main,"screenHeight",1080);
  // declared texture sizes (real XNB headers)
  var ta=T("Terraria.GameContent.TextureAssets");
  for(int k=4;k<args.Length;k++){if(Opt(args[k]))continue;var kv=args[k].Split('=');var wh=kv[1].Split('x');var nm=kv[0].Split('_');var arr=(Array)G(ta,nm[0]=="NPC"?"Npc":nm[0]);FakeAsset(arr,int.Parse(nm[1]),int.Parse(wh[0]),int.Parse(wh[1]));}
  Mode=args.FirstOrDefault(a=>a.StartsWith("mode="))?.Substring(5)??"mixed";
  if(Mode!="natural"){S(main,"maxTilesX",W);S(main,"maxTilesY",H);S(main,"worldSurface",Surface);S(main,"rockLayer",Rock);tiles=Array.CreateInstance(tileT,W,H);for(int x=0;x<W;x++)for(int y=0;y<H;y++)tiles.SetValue(N(tileT),x,y);S(main,"tile",tiles);}
  ClearNpcs();var projs=(Array)G(main,"projectile");for(int i=0;i<projs.Length;i++){var q=N(T("Terraria.Projectile"));S(q,"whoAmI",i);projs.SetValue(q,i);}var pls=(Array)G(main,"player");for(int i=0;i<pls.Length;i++){var q=N(playerT);S(q,"whoAmI",i);pls.SetValue(q,i);}
  var types=args[2].Split(',').Select(int.Parse).ToArray();int count=int.Parse(args[3]);
  var cases=new List<object>();
  // mode=expert: Main.expertMode through a world-file-data object and the difficulty override (Main.get_Difficulty)
  if(Mode=="expert"){S(main,"ActiveWorldFileData",N(T("Terraria.IO.WorldFileData"),"expert.wld",false));S(main,"_gameModeDifficultyOverride",(float?)(float)G(T("Terraria.DataStructures.GameDifficultyLevel"),"Expert"));Console.WriteLine("expertMode "+C(main,null,"get_expertMode"));}var fx=new Random(20261120+types[0]+(Mode=="flight"?1000:Mode=="loot"?2000:Mode=="expert"?3000:Mode=="focus"?4000:0));float[] lucks={0f,0f,0f,0.3f,-0.3f,1f,-1f};
  if(Mode=="natural"){Natural(args.First(a=>a.StartsWith("world=")).Substring(6),args.First(a=>a.StartsWith("scenario=")).Substring(9),types[0],count);var plans=args.First(a=>a.StartsWith("hits=")).Substring(5).Split(';');for(int k=0;k<plans.Length;k++)cases.Add(NaturalRun(k,types[0],count,plans[k]));}
  else for(int k=0;k<count;k++){int type=types[k%types.Length];cases.Add(Case(k,fx,type,Mode=="loot"?1:(Mode=="flight"||Mode=="expert"||Mode=="focus")?fx.Next(900,1600):fx.Next(300,900),fx.Next(1,1000000),fx.Next(0,60),lucks[fx.Next(lucks.Length)],fx.Next(2)==0));}
  var frameCount=((int[])G(main,"npcFrameCount"));
  // the drop rules registered for each type (not the global ones): rule class, public fields, chained / nested rules
  object Rule(object rule,int depth){if(rule==null||depth>6)return null;var t=rule.GetType();var fields=new Dictionary<string,object>();var kids=new List<object>();
   foreach(var f in t.GetFields(BindingFlags.Public|BindingFlags.Instance)){var v=f.GetValue(rule);if(v is int||v is bool||v is float||v is double||v is string)fields[f.Name]=v is float fv?(object)U(fv):v;else if(v is int[] ia)fields[f.Name]=ia;
    else if(v is System.Collections.IEnumerable en&&!(v is string)){foreach(var x in en){if(x==null)continue;var xt=x.GetType();var inner=xt.GetProperty("RuleToChain")?.GetValue(x)??xt.GetField("RuleToChain")?.GetValue(x);kids.Add(new{link=xt.Name,fields=xt.GetFields(BindingFlags.Public|BindingFlags.Instance).Where(g=>g.FieldType.IsPrimitive).ToDictionary(g=>g.Name,g=>g.GetValue(x)),rule=inner!=null?Rule(inner,depth+1):(x.GetType().GetInterfaces().Any(i=>i.Name=="IItemDropRule")?Rule(x,depth+1):null)});}}
    else if(v!=null&&v.GetType().GetInterfaces().Any(i=>i.Name=="IItemDropRule"))kids.Add(new{link=f.Name,rule=Rule(v,depth+1)});
    else if(v!=null)fields[f.Name]=v.GetType().Name;}
   var chained=t.GetProperty("ChainedRules")?.GetValue(rule) as System.Collections.IEnumerable;
   if(chained!=null)foreach(var x in chained){var xt=x.GetType();var inner=xt.GetProperty("RuleToChain")?.GetValue(x);kids.Add(new{link=xt.Name,fields=xt.GetFields(BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance).Where(g=>g.FieldType.IsPrimitive).ToDictionary(g=>g.Name,g=>g.GetValue(x)),rule=Rule(inner,depth+1)});}
   return new{rule=t.Name,fields,kids};}
  // per type: HitSound / DeathSound (LegacySoundStyle Type, Style), banner id and banner item, and the prefix pools of droppable items
  var info=new Dictionary<string,object>();foreach(var t in types){var n=N(npcT);C(npcT,n,"SetDefaults",t);object Snd(object st)=>st==null?null:new{type=(int)G(st,"SoundId"),style=(int)G(st,"Style")};
   info[t.ToString()]=new{hit=Snd(G(n,"HitSound")),death=Snd(G(n,"DeathSound")),bannerID=(int)C(npcT,n,"BannerID"),frameCount=((int[])G(main,"npcFrameCount"))[t]};}
  var pools=new Dictionary<string,object>();foreach(var it in (args.FirstOrDefault(a=>a.StartsWith("pools="))?.Substring(6)??"18,1325,5097").Split(',').Select(int.Parse)){var item=N(T("Terraria.Item"));C(item.GetType(),item,"SetDefaults",it);var pool=(int[])C(item.GetType(),item,"GetRollablePrefixes");var rej=new List<int>();
   if(pool!=null)foreach(var pf in pool){var a=new object[]{pf,0f,0f,0f,0f,0f,0f,0,0,0,0f};if(!(bool)item.GetType().GetMethod("TryGetPrefixStatMultipliersForItem",F).Invoke(item,a))rej.Add(pf);}
   pools[it.ToString()]=new{pool,rejected=rej};}
  var rulesOut=new Dictionary<string,object>();var dbo=G(main,"ItemDropsDB");foreach(var t in types){var rl=(System.Collections.IEnumerable)C(dbo.GetType(),dbo,"GetRulesForNPCID",t,false);var lst=new List<object>();foreach(var x in rl)lst.Add(Rule(x,0));rulesOut[t.ToString()]=lst;}
  using var o=new FileStream(args[0],FileMode.CreateNew);JsonSerializer.Serialize(o,new{desktopSha256=args[1],types,surface=Surface,rock=Rock,npcFrameCount=types.ToDictionary(t=>t.ToString(),t=>frameCount[t]),mode=Mode,textures=args.Skip(4).Where(a=>!Opt(a)).ToArray(),natural=NaturalOut,rules=rulesOut,info,pools,cases});Console.WriteLine("captured "+cases.Count);}
}
