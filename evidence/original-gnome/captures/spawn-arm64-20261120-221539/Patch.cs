using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Recording-only patch of Spawner.SpawnAnNPC:
//   tag 1 before IL_74f1 (entry of the gnome decisions): records Main.rand
//   tag 2 before IL_75e4 (reached only when no gnome was born): records Main.rand, then returns
// Branches that targeted those instructions are retargeted to the hook. Everything else is original.
static class Patch {
 static void Hook(MethodDefinition m, int offset, int tag, bool ret, MethodReference hook) {
  var il = m.Body.GetILProcessor(); var target = m.Body.Instructions.Single(i => i.Offset == offset);
  var first = Instruction.Create(OpCodes.Ldc_I4, tag); il.InsertBefore(target, first);
  il.InsertBefore(target, Instruction.Create(OpCodes.Call, hook));
  if (ret) il.InsertBefore(target, Instruction.Create(OpCodes.Ret));
  foreach (var i in m.Body.Instructions) {
   if (i.Operand == target && i != first) i.Operand = first;
   if (i.Operand is Instruction[] sw) for (int k = 0; k < sw.Length; k++) if (sw[k] == target) sw[k] = first;
  }
  foreach (var h in m.Body.ExceptionHandlers) { if (h.TryStart == target) h.TryStart = first; if (h.HandlerStart == target) h.HandlerStart = first; if (h.TryEnd == target) h.TryEnd = first; if (h.HandlerEnd == target) h.HandlerEnd = first; }
 }
 static void Main(string[] args) {
  var resolver = new DefaultAssemblyResolver(); resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(args[1]))); resolver.AddSearchDirectory(Path.GetDirectoryName(Path.GetFullPath(args[0])));
  using var module = ModuleDefinition.ReadModule(args[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
  using var probe = ModuleDefinition.ReadModule(args[2]);
  var hook = module.ImportReference(probe.GetType("Probe").Methods.Single(m => m.Name == "CapturePoint"));
  var spawner = module.GetType("Terraria.NPC").NestedTypes.Single(t => t.Name == "Spawner");
  var m = spawner.Methods.Single(x => x.Name == "SpawnAnNPC");
  var c = m.Body.Instructions.Single(i => i.Offset == 0x75ac); if (!(c.Operand is MethodReference r) || r.Name != "CheckToSpawnUndergroundGnomes") throw new Exception("unexpected SpawnAnNPC image at 75ac");
  var t2 = m.Body.Instructions.Single(i => i.Offset == 0x75e4); if (t2.OpCode != OpCodes.Ldsfld) throw new Exception("unexpected SpawnAnNPC image at 75e4");
  Hook(m, 0x74f1, 1, false, hook);
  Hook(m, 0x75e4, 2, true, hook);
  using var output = new FileStream(args[1], FileMode.CreateNew); module.Write(output);
 }
}
