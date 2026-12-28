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
 static object NpcSounds(){var rows=new System.Collections.Generic.List<object>();int count=Convert.ToInt32(typeof(Terraria.ID.NPCID).GetField("Count",F).GetValue(null));for(int t=-65;t<count;t++){if(t==0)continue;try{var n=new NPC();n.SetDefaults(t);if(n.type==0)continue;rows.Add(new{id=t,n.type,n.netID,hit=StyleOf(n.HitSound),death=StyleOf(n.DeathSound)});}catch(Exception e){rows.Add(new{id=t,error=e.GetType().Name});}}return rows;}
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
  if((bool?)(d["missingFonts"])==true)Field(typeof(Terraria.GameContent.FontAssets),"CombatText").SetValue(null,null);
  Write(new{kind="textFixture",config=d,initial=Main.combatText.Select(TextEntry).ToArray(),soundStyleRandom=styleRandom,maleSlotInstances=prefilled,nextInstanceId,deathTexts=(bool?)(d["english"])==true?DeathTexts():null,npcSounds=(bool?)(d["npcSoundSurvey"])==true?NpcSounds():null,npcDefaults=(bool?)(d["npcDefaultsSurvey"])==true?NpcDefaults():null,persistentBuff=(bool?)(d["npcSoundSurvey"])==true?Enumerable.Range(0,Main.persistentBuff.Length).Where(i=>Main.persistentBuff[i]).ToArray():null,buffCount=Main.persistentBuff.Length,voiceVariant=p.voiceVariant,voicePitchOffset=U(p.voicePitchOffset),lavaTime=p.lavaTime,lavaMax=p.lavaMax,wet=p.wet,lavaWet=p.lavaWet,wetCount=(int)p.wetCount});
 }
}
