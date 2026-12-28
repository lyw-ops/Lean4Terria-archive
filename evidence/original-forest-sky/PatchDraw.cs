using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

public static class PatchDraw
{
    public static void Main(string[] args)
    {
        using var fna = ModuleDefinition.ReadModule(args[0]);
        using var probe = ModuleDefinition.ReadModule(args[1]);
        var batch = fna.GetType("Microsoft.Xna.Framework.Graphics.SpriteBatch");
        var draw = batch.Methods.Single(m => m.Name == "Draw" && m.Parameters.Count == 9
            && m.Parameters[6].ParameterType.FullName == "System.Single"
            && m.Parameters[2].ParameterType.FullName == "System.Nullable`1<Microsoft.Xna.Framework.Rectangle>");
        var sink = probe.GetType("Probe").Methods.Single(m => m.Name == "CaptureDraw");
        var body = draw.Body;
        body.Instructions.Clear();
        body.ExceptionHandlers.Clear();
        body.Variables.Clear();
        var il = body.GetILProcessor();
        il.Append(il.Create(OpCodes.Ldarg_0));
        foreach (var p in draw.Parameters) il.Append(il.Create(OpCodes.Ldarg, p));
        il.Append(il.Create(OpCodes.Call, fna.ImportReference(sink)));
        il.Append(il.Create(OpCodes.Ret));
        fna.Write(args[2]);
    }
}
