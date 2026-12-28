using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Recording hooks for the grass leaf. Replaced (declared adapters, identical on the Lean side):
//   WorldGen.SquareTileFrame(int,int,bool) -> records the request, no framing (the framing owner applies it)
//   WorldGen.PlaceTile(int,int,int,bool,bool,int,int) -> records the request, places nothing, returns false
// Observed only: the `Tile.type` store of SpreadGrass (IL_0306) is routed through a recorder that performs the same store.
static class GrassPatch {
 static MethodDefinition One(TypeDefinition t, string name, Func<MethodDefinition,bool> p) { var l = t.Methods.Where(m => m.Name == name && p(m)).ToList(); if (l.Count != 1) throw new Exception(t.FullName + "::" + name + " matches " + l.Count); return l[0]; }
 static void Main(string[] args) {
  using var module = ModuleDefinition.ReadModule(args[0], new ReaderParameters { InMemory = true });
  using var probe = ModuleDefinition.ReadModule(args[2]);
  MethodReference Hook(string n) => module.ImportReference(probe.GetType("GrassProbe").Methods.Single(m => m.Name == n));
  var wg = module.GetType("Terraria.WorldGen");
  var frame = One(wg, "SquareTileFrame", m => m.Parameters.Count == 3);
  { var il = frame.Body.GetILProcessor(); var first = frame.Body.Instructions[0];
    for (int i = 0; i < 3; i++) il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg, frame.Parameters[i]));
    il.InsertBefore(first, Instruction.Create(OpCodes.Call, Hook("CaptureFrame"))); il.InsertBefore(first, Instruction.Create(OpCodes.Ret)); }
  var place = One(wg, "PlaceTile", m => m.Parameters.Count == 7);
  { var il = place.Body.GetILProcessor(); var first = place.Body.Instructions[0];
    for (int i = 0; i < 7; i++) il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg, place.Parameters[i]));
    il.InsertBefore(first, Instruction.Create(OpCodes.Call, Hook("CapturePlace"))); il.InsertBefore(first, Instruction.Create(OpCodes.Ldc_I4_0)); il.InsertBefore(first, Instruction.Create(OpCodes.Ret)); }
  var spread = One(wg, "SpreadGrass", m => m.Parameters.Count == 6);
  { var ins = spread.Body.Instructions.Single(i => i.Offset == 0x0306);
    if (ins.OpCode != OpCodes.Stfld || ((FieldReference)ins.Operand).Name != "type") throw new Exception("unexpected SpreadGrass image");
    ins.OpCode = OpCodes.Call; ins.Operand = Hook("SetType"); }
  foreach (var name in new[] { "UpdateWorld_GrassGrowth", "SpreadGrass", "SpreadGrassWalls" }) {
   var m = One(wg, name, _ => true); using var w = new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]), "WorldGen." + name + "-" + m.MetadataToken.ToInt32() + ".il"));
   w.WriteLine(m.FullName); foreach (var i in m.Body.Instructions) w.WriteLine(i); }
  using var output = new FileStream(args[1], FileMode.CreateNew); module.Write(output);
 }
}
