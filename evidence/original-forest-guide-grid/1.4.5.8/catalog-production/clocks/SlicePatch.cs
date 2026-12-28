// Cecil CIL slices of vanilla 1.4.5.8 (method of ../../../../original-guide-shared-clock/ClockPatch.cs): the original
// instructions of a method range are copied unchanged into a new public static method of Terraria.Main; a branch to
// the end of the range becomes `ret`; `ldarg.1` (the instance method's first parameter) is remapped to the new
// method's parameter 0. The original methods stay as they are.
//   ProbeEssScaleStep()                 = Main.DoDraw   [IL_139d, IL_13f8): the essScale step
//   ProbeGlobalTime(ref GameTime)       = Main.DoUpdate [IL_0066, IL_008c): GlobalTimeWrappedHourly
// usage: SlicePatch <input TerrariaServer.exe> <output TerrariaServer.exe>   (fresh output in the same private dir)
using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class SlicePatch
{
    static void CloneSlice(ModuleDefinition module, MethodDefinition source, string name, int start, int finish,
                           TypeReference parameter)
    {
        var result = new MethodDefinition(name, MethodAttributes.Public | MethodAttributes.Static, module.TypeSystem.Void);
        if (parameter != null) result.Parameters.Add(new ParameterDefinition("p0", ParameterAttributes.None, parameter));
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
            if (instruction.OpCode == OpCodes.Ldarg_0)
                throw new InvalidOperationException("Slice reads `this`: " + instruction);
            if (instruction.OpCode == OpCodes.Ldarg_1)
            {
                if (parameter == null) throw new InvalidOperationException("Slice reads a parameter: " + instruction);
                target.OpCode = OpCodes.Ldarg_0;
            }
            result.Body.GetILProcessor().Append(target);
        }
        result.Body.GetILProcessor().Append(end);
    }

    static void Main(string[] args)
    {
        var input = new FileInfo(args[0]);
        var output = new FileInfo(args[1]);
        if (input.LinkTarget != null || output.Exists || output.LinkTarget != null || input.DirectoryName != output.DirectoryName)
            throw new IOException("Expected fresh files in one private directory");
        using var module = ModuleDefinition.ReadModule(input.FullName, new ReaderParameters { InMemory = true });
        var main = module.GetType("Terraria.Main");
        var draw = main.Methods.Single(m => m.Name == "DoDraw");
        var update = main.Methods.Single(m => m.Name == "DoUpdate");
        if (draw.Body.Instructions.Single(i => i.Offset == 0x139d).Operand is not FieldReference paused || paused.Name != "gamePaused" ||
            draw.Body.Instructions.Single(i => i.Offset == 0x13f3).Operand is not FieldReference ess || ess.Name != "essScale")
            throw new InvalidOperationException("Unexpected DoDraw image");
        if (update.Body.Instructions.Single(i => i.Offset == 0x0066).Operand is not FieldReference timerPaused || timerPaused.Name != "GlobalTimerPaused" ||
            update.Body.Instructions.Single(i => i.Offset == 0x0087).Operand is not FieldReference global || global.Name != "GlobalTimeWrappedHourly")
            throw new InvalidOperationException("Unexpected DoUpdate image");
        CloneSlice(module, draw, "ProbeEssScaleStep", 0x139d, 0x13f8, null);
        CloneSlice(module, update, "ProbeGlobalTime", 0x0066, 0x008c, update.Parameters[0].ParameterType);
        using var stream = new FileStream(output.FullName, FileMode.CreateNew);
        module.Write(stream);
    }
}
