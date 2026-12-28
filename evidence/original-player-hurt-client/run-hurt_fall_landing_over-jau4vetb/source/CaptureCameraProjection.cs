// Explicit no-GPU initial-state projection, not a CaptureCamera constructor replay.
// Precondition: the existing host has created CaptureManager.Instance while initializing
// Lighting, but its camera is null. All runtime getter/world calls remain dedServ=false.
using System;
using System.Reflection;
using System.Runtime.Serialization;
public static class CaptureCameraProjection {
 const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Static|BindingFlags.Instance;
 public static void Init(){
  if(Terraria.Main.dedServ)throw new InvalidOperationException("projection must be installed for client runtime");
  var game=typeof(Terraria.Main).Assembly;
  var managerType=game.GetType("Terraria.Graphics.Capture.CaptureManager",true);
  var manager=managerType.GetField("Instance",F).GetValue(null);
  var cameraField=managerType.GetField("_camera",F);
  if(cameraField.GetValue(manager)!=null)return; // Preserve a real pre-existing camera and its state.
  var cameraType=game.GetType("Terraria.Graphics.Capture.CaptureCamera",true);
  var camera=FormatterServices.GetUninitializedObject(cameraType);GC.SuppressFinalize(camera);
  cameraType.GetField("_captureLock",F).SetValue(camera,new object());
  var queueField=cameraType.GetField("_renderQueue",F);
  queueField.SetValue(camera,Activator.CreateInstance(queueField.FieldType));
  // All other instance fields are their zero/null initial state, specifically
  // _activeSettings=null. GPU graphics/spriteBatch/renderTargets remain absent.
  cameraType.GetField("CameraExists",F).SetValue(null,true);
  typeof(Terraria.Main).GetField("CaptureModeDisabled",F).SetValue(null,true);
  cameraField.SetValue(manager,camera);
 }
}
