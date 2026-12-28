// DIAGNOSTIC ONLY (never evidence): adds a call BowProbe.DiagSample(value) at every return of
// Terraria.Utilities.UnifiedRandom.InternalSample in a private clone of Terraria.exe.
using System.IO; using System.Linq; using Mono.Cecil; using Mono.Cecil.Cil;
public static class DiagPatch {
  public static void Main(string[] a) {
    var r = new DefaultAssemblyResolver(); r.AddSearchDirectory(Path.GetDirectoryName(a[0])); r.AddSearchDirectory(Path.GetDirectoryName(a[1]));
    var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { AssemblyResolver = r });
    var probe = ModuleDefinition.ReadModule(a[1], new ReaderParameters { AssemblyResolver = r });
    var hook = game.ImportReference(probe.GetType("BowProbe").Methods.Single(m => m.Name == "DiagSample"));
    var s = game.GetType("Terraria.Utilities.UnifiedRandom").Methods.Single(m => m.Name == "InternalSample");
    var il = s.Body.GetILProcessor();
    foreach (var ret in s.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray()) {
      ret.OpCode = OpCodes.Dup; var call = il.Create(OpCodes.Call, hook); il.InsertAfter(ret, call); il.InsertAfter(call, il.Create(OpCodes.Ret));
    }
    game.Write(a[2]);
  }
}
