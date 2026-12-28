// Metadata-only resource fixture for a cold dedServ=false native update host.
// No Player/NPC method replacement; no GPU texture contents or rendering claim.
using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
using Microsoft.Xna.Framework.Graphics;
using Newtonsoft.Json.Linq;
public static class TownAssetBootstrap {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 static FieldInfo Field(Type t,string n){for(var p=t;p!=null;p=p.BaseType){var f=p.GetField(n,F|BindingFlags.DeclaredOnly);if(f!=null)return f;}throw new MissingFieldException(t.FullName,n);}
 public static void Init(string metadataPath){
  // Real constructor initializes locks/cache; false prevents starting the absent async loader.
  var mainAssets=typeof(Terraria.Main).GetField("Assets",F);
  var repoType=mainAssets.FieldType.Assembly.GetType("ReLogic.Content.AssetRepository",true);
  var repo=Activator.CreateInstance(repoType,F,null,new object[]{null,null,false},null);
  var request=repoType.GetMethods(F).Single(m=>m.Name=="Request"&&m.IsGenericMethodDefinition&&m.GetParameters().Length==2).MakeGenericMethod(typeof(Texture2D));
  var modeType=request.GetParameters()[1].ParameterType;
  // Every name is a declared real Images/TownNPCs XNB path without extension.
  foreach(var entry in JObject.Parse(File.ReadAllText(metadataPath))){
   var asset=request.Invoke(repo,new object[]{entry.Key,Enum.ToObject(modeType,0)}); // DoNotLoad: original creates/cache asset without loader.
   var texture=(Texture2D)FormatterServices.GetUninitializedObject(typeof(Texture2D));GC.SuppressFinalize(texture);
   Field(typeof(Texture2D),"<Width>k__BackingField").SetValue(texture,(int)entry.Value["width"]);
   Field(typeof(Texture2D),"<Height>k__BackingField").SetValue(texture,(int)entry.Value["height"]);
   asset.GetType().GetProperty("Value",F).SetValue(asset,texture,null);
   var state=asset.GetType().GetProperty("State",F);
   state.SetValue(asset,Enum.Parse(state.PropertyType,"Loaded"),null);
  }
  // Assign before any cold TownNPCProfiles/Profile type initialization with dedServ=false.
  mainAssets.SetValue(null,repo);
 }
}
