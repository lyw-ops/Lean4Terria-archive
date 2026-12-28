using System;using System.IO;using System.Linq;using Mono.Cecil;
static class FnaWindowDump {
 static void Main(string[] args){using var module=ModuleDefinition.ReadModule(args[0]);
  foreach(var t in module.GetTypes()){
   bool game=t.FullName=="Microsoft.Xna.Framework.Game"||t.FullName=="Microsoft.Xna.Framework.GameWindow"||t.Name.Contains("GameWindow");
   var wanted=t.Methods.Where(m=>m.HasBody&&((game&&new[]{".ctor","get_ClientBounds","get_Handle","get_Title","set_Title","get_Window","get_GraphicsDevice","set_IsMouseVisible","get_IsMouseVisible"}.Contains(m.Name))||m.Name=="CreateWindow"||m.Name=="ProgramInit"||(t.Name=="FNAPlatform"&&m.Name==".cctor"))).ToArray();
   if(!game&&wanted.Length==0)continue;
   using var w=new StreamWriter(Path.Combine(args[1],t.Name+".metadata"));w.WriteLine(t.FullName+" base="+t.BaseType);
   foreach(var f in t.Fields)w.WriteLine("FIELD "+f.Attributes+" "+f.FullName);foreach(var p in t.Properties)w.WriteLine("PROPERTY "+p.FullName);
   foreach(var m in t.Methods.Where(m=>game||wanted.Contains(m))) {w.WriteLine("METHOD "+m.Attributes+" "+m.FullName);if(!m.HasBody)continue;foreach(var i in m.Body.Instructions)w.WriteLine(i);foreach(var h in m.Body.ExceptionHandlers)w.WriteLine("EH "+h.HandlerType+" "+h.CatchType+" try "+h.TryStart?.Offset+".."+h.TryEnd?.Offset+" handler "+h.HandlerStart?.Offset+".."+h.HandlerEnd?.Offset);}
  }
  var platform=module.GetTypes().First(t=>t.Name=="FNAPlatform");using(var w=new StreamWriter(Path.Combine(args[1],"FNAPlatform.fields"))){foreach(var f in platform.Fields)w.WriteLine(f.Attributes+" "+f.FullName);}
 }
}
