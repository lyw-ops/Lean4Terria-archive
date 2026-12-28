using System;
using System.IO;
using System.Linq;
using System.Globalization;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class CompareMethods {
  static string Operand(object o) => o switch {
    null => "", MethodReference m => m.FullName, FieldReference f => f.FullName,
    TypeReference t => t.FullName, Instruction i => i.Offset.ToString(),
    Instruction[] a => string.Join(",",a.Select(i=>i.Offset)),
    VariableDefinition v => "local:"+v.Index, ParameterDefinition p => "arg:"+p.Index,
    float f => f.ToString("R",CultureInfo.InvariantCulture),
    double d => d.ToString("R",CultureInfo.InvariantCulture), _ => o.ToString()
  };
  static string Body(MethodDefinition m) =>
    string.Join("\n",m.Body.Instructions.Select(i=>i.Offset+" "+i.OpCode+" "+Operand(i.Operand)));
  static void Main(string[] args) {
    using var desktop=ModuleDefinition.ReadModule(args[0]);
    using var server=ModuleDefinition.ReadModule(args[1]);
    var names=new[]{"OpenDoor","KillTile","KillTile_GetTileDustAmount","KillTile_MakeTileDust",
      "KillTile_PlaySounds","IsLockedDoor","CheckTileBreakability","get_genRand"};
    int count=0;
    foreach(var type in new[]{"Terraria.WorldGen","Terraria.NPC"}) {
      var methods=desktop.GetType(type).Methods.Where(m=>m.HasBody &&
        (type=="Terraria.NPC"?m.Name=="AI_003_Fighters":names.Contains(m.Name)));
      foreach(var method in methods) {
        var other=server.GetType(type).Methods.Single(m=>m.FullName==method.FullName);
        if(Body(method)!=Body(other))throw new Exception("CIL differs: "+method.FullName);
        count++;Console.WriteLine("IDENTICAL "+method.FullName);
      }
    }
    Console.WriteLine("PASS "+count+" desktop/server method bodies with resolved generic types/methods");
  }
}
