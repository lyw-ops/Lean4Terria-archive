using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class ClockPatch
{
    static void CloneSlice(ModuleDefinition module, MethodDefinition source, string name, int start, int finish)
    {
        var result = new MethodDefinition(name, MethodAttributes.Public | MethodAttributes.Static, module.TypeSystem.Void);
        source.DeclaringType.Methods.Add(result);
        result.Body.InitLocals = true;
        result.Body.MaxStackSize = source.Body.MaxStackSize;
        foreach (var local in source.Body.Variables)
            result.Body.Variables.Add(new VariableDefinition(local.VariableType));
        var original = source.Body.Instructions.Where(i => start <= i.Offset && i.Offset < finish).ToArray();
        var copied = original.ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
        var end = Instruction.Create(OpCodes.Ret);
        foreach (var instruction in original)
        {
            var target = copied[instruction];
            target.OpCode = instruction.OpCode;
            target.Operand = instruction.Operand switch {
                Instruction destination => copied.TryGetValue(destination, out var inside) ? inside : end,
                VariableDefinition local => result.Body.Variables[local.Index],
                _ => instruction.Operand
            };
            if (instruction.Operand is Instruction branchTarget && !copied.ContainsKey(branchTarget) && branchTarget.Offset != finish)
                throw new InvalidOperationException("Unexpected external branch " + instruction);
            result.Body.GetILProcessor().Append(target);
        }
        result.Body.GetILProcessor().Append(end);
    }

    static void Main(string[] args)
    {
        var input = new FileInfo(args[0]);
        var output = new FileInfo(args[1]);
        if (input.LinkTarget != null || output.Exists || output.LinkTarget != null ||
            input.DirectoryName != output.DirectoryName)
            throw new IOException("Expected fresh files in one private directory");
        using var module = ModuleDefinition.ReadModule(input.FullName, new ReaderParameters { InMemory = true });
        var main = module.GetType("Terraria.Main");
        var draw = main.Methods.Single(m => m.Name == "DoDraw");
        if (draw.Body.Instructions.Single(i => i.Offset == 0x01d0).Operand is not FieldReference field || field.Name != "stackSplit")
            throw new InvalidOperationException("Unexpected DoDraw image");
        CloneSlice(module, draw, "ProbeBeginDrawClock", 0x01d0, 0x029d);
        CloneSlice(module, draw, "ProbeEndDrawClock", 0x1b56, 0x1bb7);
        using var stream = new FileStream(output.FullName, FileMode.CreateNew);
        module.Write(stream);
    }
}
