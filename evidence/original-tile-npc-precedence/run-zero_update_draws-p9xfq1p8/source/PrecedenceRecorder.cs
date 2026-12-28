using System;using System.Linq;using System.Reflection;using Microsoft.Xna.Framework;using Terraria;using Newtonsoft.Json.Linq;
public static partial class ClientRecorder {
 static int candleX,candleY,guideSlot;static int updateNumber,drawNumber;static bool fullWorld;
 static object InvokeMain(string name,params object[] args){return typeof(Main).GetMethod(name,F).Invoke(Main.instance,args);}
 static IDisposable Swap(string name){return (IDisposable)typeof(Main).GetMethod("SwapRandom",F).Invoke(null,new object[]{name});}
 static object Streams(){var names=new[]{"UpdatePlayers","SpawnNPC","UpdateNPCs","UpdateDust","UpdateTime"};var output=new System.Collections.Generic.Dictionary<string,object>();foreach(string n in names)using(Swap(n))output.Add(n,Rng());return output;}
 static object PrecedenceState(){var p=Main.player[Main.myPlayer];var n=Main.npc[guideSlot];var cache=G(Main.instance,"_mouseTextCache");return new{updateNumber,drawNumber,random=Rng(),p.tileInteractionHappened,p.tileInteractAttempted,p.releaseUseTile,p.controlUseTile,p.mouseInterface,p.noThrow,p.cursorItemIconEnabled,p.cursorItemIconID,p.cursorItemIconText,quickGrappleCooldown=G(p,"_quickGrappleCooldown"),frameX=Main.tile[candleX,candleY].frameX,buffType=p.buffType,buffTime=p.buffTime,p.itemTime,p.itemTimeMax,p.itemAnimation,p.itemAnimationMax,Main.npcChatRelease,Main.HoveringOverAnNPC,bubble=Main.instance.currentNPCShowingChatBubble,talkNPC=p.talkNPC,Main.npcChatText,Main.mouseRight,Main.mouseText,mouseCacheValid=G(cache,"isValid"),mouseCacheText=G(cache,"cursorText"),position=V(p.position),velocity=V(p.velocity),guide=new{slot=guideSlot,n.type,n.active,position=V(n.position),n.width,n.height,frame=new[]{n.frame.X,n.frame.Y,n.frame.Width,n.frame.Height}}};}
 public static void PrecedenceCheckpoint(string name){if(output!=null)Write(new{kind="checkpoint",stage=name,state=PrecedenceState()});}
 public static void PrecedenceSetup(string config){var d=JObject.Parse(config);candleX=(int)d["target"][0];candleY=(int)d["target"][1];guideSlot=Enumerable.Range(0,200).First(i=>Main.npc[i].active&&Main.npc[i].type==22);var n=Main.npc[guideSlot];var at=d["guide"];
  n.position=new Vector2((float)at[0],(float)at[1]);n.velocity=Vector2.Zero;n.netOffset=Vector2.Zero;n.frame=new Rectangle(0,0,40,56);n.frameCounter=0;
  var p=Main.player[Main.myPlayer];p.releaseUseTile=(bool)(d["releaseUseTile"]??true);p.tileInteractionHappened=(bool)(d["tileInteractionHappened"]??false);p.tileInteractAttempted=false;p.controlUseTile=false;p.mouseInterface=false;p.noThrow=0;p.SetTalkNPC((bool)(d["alreadyTalking"]??false)?guideSlot:-1);Main.npcChatText="";Main.npcChatRelease=true;Main.instance.currentNPCShowingChatBubble=-1;Main.HoveringOverAnNPC=false;Main.mouseText=false;Main.mouseRight=false;Main.mouseRightRelease=true;
  Main.rand=new Terraria.Utilities.UnifiedRandom(42);updateNumber=drawNumber=0;fullWorld=(bool)(d["fullWorld"]??true);Write(new{kind="precedenceInit",config=d,fullWorld,initial=PrecedenceState(),streams=Streams()});
 }
 public static void PrecedenceUpdate(){updateNumber++;phase="player";tick=updateNumber;PrecedenceCheckpoint("beforeUpdate");using(Swap("UpdatePlayers"))Main.player[Main.myPlayer].Update(Main.myPlayer);PrecedenceCheckpoint("afterPlayer");
  if(fullWorld){foreach(var pair in new[]{new[]{"SpawnNPCs","UpdateWorld_SpawnNPCs"},new[]{"UpdateNPCs","UpdateWorld_NPCs"},new[]{"UpdateGores","UpdateWorld_Gores"},new[]{"UpdateProjectiles","UpdateWorld_Projectiles"},new[]{"UpdateItems","UpdateWorld_Items"},new[]{"UpdateDust","UpdateWorld_Dust"},new[]{"UpdateTime","UpdateWorld_Time"}})using(Swap(pair[0]))InvokeMain(pair[1]);}
  Write(new{kind="afterUpdate",state=PrecedenceState(),streams=Streams()});
 }
 public static void PrecedenceDraw(int x,int y){drawNumber++;phase="draw";PrecedenceCheckpoint("beforeDraw");InvokeMain("ProbeDrawLighting");
  // This helper is the original four-instruction bubble reset, extracted by
  // Cecil from the end of DrawEmoteBubblesInWorld. GPU emote drawing is outside scope.
  typeof(Main).GetMethod("ProbeResetPrecedenceBubble",F).Invoke(null,new object[0]);PrecedenceCheckpoint("afterBubbleReset");
  InvokeMain("DrawInterface_24_InterfaceLogic2");Main.HoveringOverAnNPC=false;
  InvokeMain("HoverOverNPCs",new Rectangle(x,y,1,1));PrecedenceCheckpoint("afterHover");
  InvokeMain("DrawInterface_41_InterfaceLogic4");PrecedenceCheckpoint("afterLateInterface");
  Write(new{kind="afterDraw",state=PrecedenceState(),streams=Streams()});
 }
}
