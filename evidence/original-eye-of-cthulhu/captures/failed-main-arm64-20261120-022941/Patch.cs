using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// leafkit Cecil patch for the Eye of Cthulhu leaf. It changes NO original method: it ADDS one static method,
// Terraria.Main::ProbeWorldTimePhase(double entryTime), whose body is an exact instruction-for-instruction copy of
// Main.UpdateTime from IL_0758 (the ShouldNormalEventsBeAbleToStart call) to the end, with only local 1 (UpdateTime's
// pre-addition time) initialised from the parameter. This is the caller slice OriginalWorldTimePhase.advance models
// (same technique as .lake/original-world-time-phase/PhaseSlice.cs), so the natural Eye spawn runs through the real
// caller into the real NPC.SpawnOnPlayer.
static class Patch
{
    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var m = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        var main = m.GetType("Terraria.Main");
        var source = main.Methods.Single(x => x.Name == "UpdateTime");
        var selected = source.Body.Instructions.Where(i => i.Offset >= 0x758).ToArray();
        if (selected[0].OpCode != OpCodes.Call || !((MethodReference)selected[0].Operand).Name.Contains("ShouldNormalEvents"))
            throw new Exception("source offset contract changed");
        var target = new MethodDefinition("ProbeWorldTimePhase", MethodAttributes.Public | MethodAttributes.Static, m.TypeSystem.Void);
        target.Parameters.Add(new ParameterDefinition("entryTime", ParameterAttributes.None, m.TypeSystem.Double));
        target.Body.InitLocals = true;
        foreach (var v in source.Body.Variables) target.Body.Variables.Add(new VariableDefinition(v.VariableType));
        var il = target.Body.GetILProcessor();
        il.Append(Instruction.Create(OpCodes.Ldarg_0));
        il.Append(Instruction.Create(OpCodes.Stloc, target.Body.Variables[1]));
        var map = selected.ToDictionary(i => i, i => Instruction.Create(OpCodes.Nop));
        foreach (var old in selected)
        {
            var n = map[old]; n.OpCode = old.OpCode; n.Operand = old.Operand;
            if (n.Operand is VariableDefinition v) n.Operand = target.Body.Variables[v.Index];
            if (n.Operand is Instruction t) n.Operand = map[t];
            if (n.Operand is Instruction[] ts) n.Operand = ts.Select(t => map[t]).ToArray();
            il.Append(n);
        }
        main.Methods.Add(target);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        m.Write(output);
        Console.WriteLine("added Main.ProbeWorldTimePhase (copy of UpdateTime IL0758..end); original methods unchanged");
    }
}
