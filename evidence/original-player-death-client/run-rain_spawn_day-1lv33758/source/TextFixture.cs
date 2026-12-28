using System;using System.Linq;using System.Reflection;using System.Runtime.Serialization;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;using Terraria;using Newtonsoft.Json.Linq;
public static partial class ClientRecorder {
 static float B(JToken j){return BitConverter.ToSingle(BitConverter.GetBytes((uint)j),0);}
 static Rectangle R(JToken j){return new Rectangle((int)j[0],(int)j[1],(int)j[2],(int)j[3]);}
 static object Construct(Type t,params object[] args){return Activator.CreateInstance(t,F,null,args,null);}
 static void Fonts(string path){var data=JObject.Parse(System.IO.File.ReadAllText(path));var type=typeof(ReLogic.Content.Asset<>).Assembly.GetType("ReLogic.Graphics.DynamicSpriteFont");var pageType=type.Assembly.GetType("ReLogic.Graphics.FontPage");var f=Field(typeof(Terraria.GameContent.FontAssets),"CombatText");var array=Array.CreateInstance(f.FieldType.GetElementType(),2);int k=0;
  foreach(string key in new[]{"Combat_Text","Combat_Crit","Mouse_Text"}){var d=data[key];var pages=Array.CreateInstance(pageType,d["pages"].Count());int n=0;foreach(var p in d["pages"]){var texture=(Texture2D)FormatterServices.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,(int)p["texture"]["width"]);Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,(int)p["texture"]["height"]);pages.SetValue(Construct(pageType,texture,p["glyphs"].Select(R).ToList(),p["padding"].Select(R).ToList(),p["chars"].Select(c=>((string)c)[0]).ToList(),p["kerning"].Select(v=>new Vector3(B(v[0]),B(v[1]),B(v[2]))).ToList()),n++);}var font=Construct(type,B(d["spacing_bits"]),(int)d["line_spacing"],((string)d["default"])[0]);type.GetMethod("SetPages",F).Invoke(font,new object[]{pages});var asset=Construct(array.GetType().GetElementType(),"Fonts/"+key);asset.GetType().GetProperty("Value",F).SetValue(asset,font,null);var state=asset.GetType().GetProperty("State",F);state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"),null);if(k<2)array.SetValue(asset,k);else Field(typeof(Terraria.GameContent.FontAssets),"MouseText").SetValue(null,asset);k++;}f.SetValue(null,array);
 }

 static object TextEntry(CombatText t){return new{t.active,t.text,position=V(t.position),velocity=V(t.velocity),alpha=U(t.alpha),t.alphaDir,scale=U(t.scale),rotation=U(t.rotation),color=t.color.PackedValue,t.lifeTime,t.crit,t.dot};}
 public static void TryPlayerUpdate(int who){
  try{Main.player[who].Update(who);}
  catch(NullReferenceException e){if(e.StackTrace==null||!e.StackTrace.Contains("CombatText.NewText"))throw;Write(new{kind="expectedFontException",tick,phase,error=e.ToString()});return;}
  throw new Exception("Expected a real original CombatText font exception");
 }
 // NPC sound survey (Claude, 2026-11-19): HitSound / DeathSound of every NPC type as the game's own SetDefaults leaves them
 static object StyleOf(object s){if(s==null)return null;var t=s.GetType();Func<string,object> g=name=>{var p=t.GetProperty(name,F);if(p!=null)return p.GetValue(s,null);var f=t.GetField(name,F);return f==null?null:f.GetValue(s);};return new{id=Convert.ToInt32(g("SoundId")),style=Convert.ToInt32(g("Style")),volume=U(Convert.ToSingle(g("Volume"))),variance=U(Convert.ToSingle(g("PitchVariance")))};}
 // NPC defaults survey (Claude, 2026-11-19): the fields SetDefaults leaves for every id
 static object NpcDefaults(){var rows=new System.Collections.Generic.List<object>();int count=Convert.ToInt32(typeof(Terraria.ID.NPCID).GetField("Count",F).GetValue(null));for(int t=-65;t<count;t++){if(t==0)continue;try{var n=new NPC();n.SetDefaults(t);if(n.type==0)continue;rows.Add(new{id=t,n.type,n.netID,n.aiStyle,n.width,n.height,n.lifeMax,n.damage,n.defense,knockBackResist=U(n.knockBackResist),value=U(n.value),scale=U(n.scale),n.alpha,color=n.color.PackedValue,npcSlots=U(n.npcSlots),n.noGravity,n.noTileCollide,n.friendly,n.townNPC,n.catchItem,n.rarity,n.lavaImmune,n.buffImmune.Length,givenName=n.GivenName,typeName=n.TypeName});}catch(Exception e){rows.Add(new{id=t,error=e.GetType().Name});}}return rows;}
 // drop rules survey: every rule object of ItemDropDatabase.GetRulesForNPCID, its type and plain fields, nested rules recursively
 static object RuleOf(object r,int depth){if(r==null)return null;var t=r.GetType();var fields=new System.Collections.Generic.Dictionary<string,object>();foreach(var f in t.GetFields(BindingFlags.Instance|BindingFlags.Public|BindingFlags.NonPublic)){var v=f.GetValue(r);if(v==null){fields[f.Name]=null;continue;}var vt=v.GetType();if(vt.IsPrimitive||v is string||vt.IsEnum)fields[f.Name]=vt==typeof(float)?(object)U((float)v):v.ToString();else if(depth<4&&v is System.Collections.IEnumerable en)fields[f.Name]=en.Cast<object>().Select(x=>x==null?null:(x.GetType().IsPrimitive?x:RuleOf(x,depth+1))).ToArray();else if(depth<4&&(vt.Namespace??"").StartsWith("Terraria"))fields[f.Name]=RuleOf(v,depth+1);else fields[f.Name]=vt.Name;}
  var chained=t.GetProperty("ChainedRules");if(chained!=null&&depth<4){var list=chained.GetValue(r) as System.Collections.IEnumerable;if(list!=null)fields["ChainedRules"]=list.Cast<object>().Select(c=>new{type=c.GetType().Name,rule=RuleOf(c.GetType().GetProperty("RuleToChain").GetValue(c),depth+1)}).ToArray();}
  return new{type=t.Name,fields};}
 static object NpcDrops(int[] ids){var db=Main.ItemDropsDB;return ids.Select(id=>new{id,rules=db.GetRulesForNPCID(id,false).Select(r=>RuleOf(r,0)).ToArray()}).ToArray();}
 static object NpcSounds(){var rows=new System.Collections.Generic.List<object>();int count=Convert.ToInt32(typeof(Terraria.ID.NPCID).GetField("Count",F).GetValue(null));for(int t=-65;t<count;t++){if(t==0)continue;try{var n=new NPC();n.SetDefaults(t);if(n.type==0)continue;rows.Add(new{id=t,n.type,n.netID,hit=StyleOf(n.HitSound),death=StyleOf(n.DeathSound)});}catch(Exception e){rows.Add(new{id=t,error=e.GetType().Name});}}return rows;}
 // time-caller supplement (Claude, 2026-11-19): static NPC data read by NPC.AnyDanger, BirthdayParty and the census
 static object NpcSets(){var n=new NPC();var boss=new System.Collections.Generic.List<int>();for(int t=1;t<Terraria.ID.NPCID.Count;t++){n=new NPC();n.SetDefaults(t);if(n.boss)boss.Add(t);}
  return new{count=(int)Terraria.ID.NPCID.Count,boss=boss.ToArray(),danger=Enumerable.Range(0,Terraria.ID.NPCID.Sets.DangerThatPreventsOtherDangers.Length).Where(i=>Terraria.ID.NPCID.Sets.DangerThatPreventsOtherDangers[i]).ToArray(),townPet=Enumerable.Range(0,Terraria.ID.NPCID.Sets.IsTownPet.Length).Where(i=>Terraria.ID.NPCID.Sets.IsTownPet[i]).ToArray()};}
 // housing supplement (Claude, 2026-11-19): the static tables, scalars and room statics WorldGen.QuickFindHome reads
 static int[] Idx(bool[] a){return Enumerable.Range(0,a.Length).Where(i=>a[i]).ToArray();}
 static object WG(string n){var f=typeof(WorldGen).GetField(n,BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic);return f==null?null:f.GetValue(null);}
 static object Housing(){var rn=typeof(Terraria.ID.TileID.Sets).GetNestedType("RoomNeeds");
  Func<string,int[]> R=n=>(int[])rn.GetField(n).GetValue(null);
  var cats=new System.Collections.Generic.List<int[]>();for(int t=-65;t<Terraria.ID.NPCID.Count;t++){NPC s;if(Terraria.ID.ContentSamples.NpcsByNetId.TryGetValue(t,out s))cats.Add(new int[]{t,(int)s.housingCategory});}
  var ht=(bool[])WG("houseTile");
  return new{tileSolid=Idx(Main.tileSolid),tileSolidTop=Idx(Main.tileSolidTop),wallHouse=Idx(Main.wallHouse),housingWalls=Idx(Terraria.ID.TileID.Sets.HousingWalls),ignoredInHouseScore=Idx(Terraria.ID.TileID.Sets.IgnoredInHouseScore),basicChest=Idx(Terraria.ID.TileID.Sets.BasicChest),
   chair=R("CountsAsChairTypes"),table=R("CountsAsTableTypes"),torch=R("CountsAsTorchTypes"),door=R("CountsAsDoorTypes"),tileCount=(int)Terraria.ID.TileID.Count,wallCount=(int)Terraria.ID.WallID.Count,
   mushroomTileThreshold=Terraria.SceneMetrics.MushroomTileThreshold,maxNPCs=Main.maxNPCs,maxRoomTiles=WG("maxRoomTiles"),maxRoomSize=WG("maxRoomSize"),lastMaxTilesY=WG("lastMaxTilesY"),
   maxTiles=new int[]{Main.maxTilesX,Main.maxTilesY},housingCategories=cats.ToArray(),
   room=new{canSpawn=WG("canSpawn"),roomX1=WG("roomX1"),roomX2=WG("roomX2"),roomY1=WG("roomY1"),roomY2=WG("roomY2"),numRoomTiles=WG("numRoomTiles"),hiScore=WG("hiScore"),bestX=WG("bestX"),bestY=WG("bestY"),sharedRoomX=WG("sharedRoomX"),houseTileTrue=ht==null?null:Idx(ht)},
   npcs=Enumerable.Range(0,Main.maxNPCs).Where(i=>Main.npc[i].active).Select(i=>new{slot=i,Main.npc[i].type,Main.npc[i].townNPC,Main.npc[i].homeless,Main.npc[i].homeTileX,Main.npc[i].homeTileY,Main.npc[i].housingCategory}).ToArray()};}
 public static void TextFixture(string config,string fontPath){
  Fonts(fontPath);var d=JObject.Parse(config);var p=Main.player[Main.myPlayer];p.statLife=(int)d["life"];p.statMana=(int)d["mana"];Main.NoPooling=(bool)d["noPooling"];
  // equipment supplement: declared base maxima, immunity, and what the player wears (the game's own SetDefaults / Prefix)
  if(d["lifeMax"]!=null)p.statLifeMax=(int)d["lifeMax"];if(d["manaMax"]!=null)p.statManaMax=(int)d["manaMax"];
  if(d["immuneTime"]!=null){p.immuneTime=(int)d["immuneTime"];p.immune=p.immuneTime>0;}
  if(d["extraAccessory"]!=null)p.extraAccessory=(bool)d["extraAccessory"];if(d["lifeRegenCount"]!=null)p.lifeRegenCount=(int)d["lifeRegenCount"];
  // hurt supplement (Claude, 2026-11-19): the saved voice, a declared SoundStyle pitch stream, a player already standing in lava
  if(d["voiceVariant"]!=null)p.voiceVariant=(int)d["voiceVariant"];if(d["voicePitchOffsetBits"]!=null)p.voicePitchOffset=B(d["voicePitchOffsetBits"]);
  object styleRandom=null;if(d["soundStyleSeed"]!=null){var sf=Field(typeof(Terraria.Audio.SoundStyle),"_random");sf.SetValue(null,new Terraria.Utilities.UnifiedRandom((int)d["soundStyleSeed"]));styleRandom=RngOf(sf.GetValue(null));}
  // KillMe's death message goes through the chat layout, which reads Language.ActiveCulture: declared English (1), as the other probes set it
  if((bool?)(d["english"])==true){var lang=typeof(Terraria.Localization.LanguageManager);lang.GetMethod("SetLanguage",F,null,new[]{typeof(int)},null).Invoke(lang.GetField("Instance",F).GetValue(null),new object[]{1});}
  // coverage supplement: instances already in the three male slots before the first update (played through the original engine at fixture time, on the fixture's own Main.rand)
  object prefilled=null;if((bool?)(d["prefillMaleSlots"])==true){for(int k=0;k<200&&!(lastInstanceOfAsset.ContainsKey("SoundPlayerHit:0")&&lastInstanceOfAsset.ContainsKey("SoundPlayerHit:1")&&lastInstanceOfAsset.ContainsKey("SoundPlayerHit:2"));k++)Terraria.Audio.SoundEngine.PlaySound(1,-1,-1,1,1f,0f);prefilled=new[]{lastInstanceOfAsset["SoundPlayerHit:0"],lastInstanceOfAsset["SoundPlayerHit:1"],lastInstanceOfAsset["SoundPlayerHit:2"]};}
  // death supplement: a declared dust budget (a small one makes the pool crowded for a 100-particle burst)
  if(d["maxDustToDraw"]!=null)Main.maxDustToDraw=(int)d["maxDustToDraw"];
  if((bool?)(d["inLava"])==true){p.wet=true;p.lavaWet=true;p.wetCount=(byte)(int)d["wetCount"];}
  if(d["lavaTime"]!=null)p.lavaTime=(int)d["lavaTime"];
  // fall supplement: a declared start in the air and a declared fallStart (a fall already under way)
  if(d["airTiles"]!=null)p.position.Y-=16*(int)d["airTiles"];if(d["fallStart"]!=null)p.fallStart=(int)d["fallStart"];if(d["fallSpeedBits"]!=null)p.velocity.Y=B(d["fallSpeedBits"]);
  if(d["armor"]!=null)foreach(var row in d["armor"]){int slot=(int)row[0];p.armor[slot].SetDefaults((int)row[1]);int prefix=(int)row[2];if(prefix!=0&&!p.armor[slot].Prefix(prefix))throw new Exception("fixture prefix refused");if(p.armor[slot].prefix!=prefix)throw new Exception("fixture prefix changed");}
  foreach(var row in d["items"]){int slot=(int)row[0];var item=new Item();item.SetDefaults((int)row[1]);item.stack=(int)row[2];var w=new WorldItem(item);w.whoAmI=slot;w.position=p.position;w.playerIndexTheItemIsReservedFor=p.whoAmI;w.grabDelayPlayer=p.whoAmI;Main.item[slot]=w;}
  for(int i=0;i<100;i++){var t=new CombatText();if(i<(int)d["busy"]){t.active=true;t.lifeTime=(int)d["busyLife"];}Main.combatText[i]=t;}
  if(d["actors"]!=null){for(int i=0;i<200;i++)Main.npc[i]=new NPC();foreach(var row in d["actors"]){int slot=(int)row[0];int actual=NPC.NewNPC(NPC.GetSpawnSourceForNaturalSpawn(),(int)row[2],(int)row[3],(int)row[1],slot);if(actual!=slot)throw new Exception("fixture NPC slot mismatch");}}
  // night-enemy supplement: a declared life for a fixture NPC after its SetDefaults (both sides apply it)
  if(d["actorLife"]!=null)foreach(var row in d["actorLife"])Main.npc[(int)row[0]].life=(int)row[1];
  // night supplement: a declared night clock (both sides apply it); Main.halloween / xMas stay as LoadWorld set them
  if(d["nightTime"]!=null){Main.dayTime=false;Main.time=(double)d["nightTime"];}
  // time-caller supplement: a declared clock (dayTime, time) and census counter, applied on both sides
  if(d["fixtureClock"]!=null){Main.dayTime=(bool)d["fixtureClock"][0];Main.time=(double)d["fixtureClock"][1];}
  if(d["checkForSpawns"]!=null)Main.checkForSpawns=(int)d["checkForSpawns"];
  // rain supplement: declared ongoing rain (Main.raining, rainTime, maxRaining; cloudAlpha as SetOngoingToTemps sets it)
  if(d["fixtureRain"]!=null){Main.raining=true;Main.rainTime=(int)d["fixtureRain"][0];Main.maxRaining=(float)d["fixtureRain"][1];Main.cloudAlpha=Main.maxRaining;}
  // outer-weather supplement: a declared weather stream and the statics DoUpdate's weather block reads (both sides apply them)
  if(d["fixtureWeather"]!=null){var w=d["fixtureWeather"];weatherRandom=new Terraria.Utilities.UnifiedRandom((int)w["seed"]);
   Main.windSpeedTarget=(float)w["windTarget"];Main.windSpeedCurrent=(float)w["windCurrent"];Main.windCounter=(int)w["windCounter"];Main.extremeWindCounter=(int)w["extremeWindCounter"];Main.weatherCounter=(int)w["weatherCounter"];
   Main.numClouds=(int)w["numClouds"];Main.numCloudsTemp=(int)w["numCloudsTemp"];Main.cloudBGActive=(float)w["cloudBGActive"];Main.cloudBGAlpha=(float)w["cloudBGAlpha"];
   Field(typeof(Main),"ambientCounter").SetValue(null,(int)w["ambientCounter"]);var amb=Field(typeof(Main),"AmbienceServer").GetValue(null);Field(amb.GetType(),"_updatesUntilNextAttempt").SetValue(amb,(int)w["ambienceDelay"]);Main.atmo=(float)w["atmo"];}
  // housing supplement: a declared home of a fixture-kept town NPC (slot, homeTileX, homeTileY, homeless)
  if(d["townHome"]!=null)foreach(var row in d["townHome"]){var n=Main.npc[(int)row[0]];n.homeTileX=(int)row[1];n.homeTileY=(int)row[2];n.homeless=(bool)row[3];}
  if((bool?)(d["missingFonts"])==true)Field(typeof(Terraria.GameContent.FontAssets),"CombatText").SetValue(null,null);
  Write(new{kind="textFixture",config=d,nowTicks=DateTime.Now.Ticks,halloween=Main.halloween,xMas=Main.xMas,dayTime=Main.dayTime,initial=Main.combatText.Select(TextEntry).ToArray(),soundStyleRandom=styleRandom,maleSlotInstances=prefilled,nextInstanceId,deathTexts=(bool?)(d["english"])==true?DeathTexts():null,npcSounds=(bool?)(d["npcSoundSurvey"])==true?NpcSounds():null,npcDefaults=(bool?)(d["npcDefaultsSurvey"])==true?NpcDefaults():null,icesSnow=(bool?)(d["tileSetsSurvey"])==true?Enumerable.Range(0,Terraria.ID.TileID.Sets.IcesSnow.Length).Where(i=>Terraria.ID.TileID.Sets.IcesSnow[i]).ToArray():null,npcSets=(bool?)(d["npcSetsSurvey"])==true?NpcSets():null,housing=(bool?)(d["housingSurvey"])==true?Housing():null,npcDrops=d["npcDropIds"]!=null?NpcDrops(d["npcDropIds"].Select(x=>(int)x).ToArray()):null,persistentBuff=(bool?)(d["npcSoundSurvey"])==true?Enumerable.Range(0,Main.persistentBuff.Length).Where(i=>Main.persistentBuff[i]).ToArray():null,buffCount=Main.persistentBuff.Length,voiceVariant=p.voiceVariant,voicePitchOffset=U(p.voicePitchOffset),lavaTime=p.lavaTime,lavaMax=p.lavaMax,wet=p.wet,lavaWet=p.lavaWet,wetCount=(int)p.wetCount});
 }
}
