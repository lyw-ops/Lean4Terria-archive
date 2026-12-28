using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class Patch
{
    static void Check(string path, string root, bool exists)
    {
        if (Path.GetFullPath(path) != path || Path.GetDirectoryName(path) != root)
            throw new IOException("File is outside the private run: " + path);
        for (var dir = new DirectoryInfo(root); dir != null; dir = dir.Parent)
            if (!dir.Exists || dir.LinkTarget != null) throw new IOException("Unsafe run directory: " + dir);
        var file = new FileInfo(path);
        if (file.LinkTarget != null || file.Exists != exists) throw new IOException("Unsafe file: " + path);
    }

    static void Skip(MethodDefinition method)
    {
        var body = method.Body;
        var il = body.GetILProcessor();
        body.Instructions.Clear();
        body.ExceptionHandlers.Clear();
        body.Variables.Clear();
        if (method.ReturnType.FullName != "System.Void")
        {
            if (!method.ReturnType.IsValueType)
                il.Append(il.Create(OpCodes.Ldnull));
            else
            {
                var empty = new VariableDefinition(method.ReturnType);
                body.Variables.Add(empty);
                il.Append(il.Create(OpCodes.Ldloca, empty));
                il.Append(il.Create(OpCodes.Initobj, method.ReturnType));
                il.Append(il.Create(OpCodes.Ldloc, empty));
            }
        }
        il.Append(il.Create(OpCodes.Ret));
    }

    static void Main(string[] args)
    {
        foreach (var path in args.Skip(1).Take(2)) Check(path, args[0], true);
        Check(args[3], args[0], false);
        using var game = AssemblyDefinition.ReadAssembly(args[1], new ReaderParameters { InMemory = true });
        using var probe = AssemblyDefinition.ReadAssembly(args[2], new ReaderParameters { InMemory = true });
        var module = game.MainModule;
        var hooks = probe.MainModule.GetType("DrawProbe");
        var main = module.GetType("Terraria.Main");
        Skip(main.Methods.Single(m => m.Name == "LoadNPC" && m.Parameters.Count == 1));
        MethodReference Hook(string name) => module.ImportReference(hooks.Methods.Single(m => m.Name == name));
        var lighting = module.GetType("Terraria.Lighting");
        var lightColor = lighting.Methods.Single(m => m.Name == "GetColor" && m.Parameters.Count == 2 &&
            m.Parameters.All(p => p.ParameterType.FullName == "System.Int32"));
        Skip(lightColor);
        lightColor.Body.Instructions.Clear();
        var code = lightColor.Body.GetILProcessor();
        foreach (var p in lightColor.Parameters) code.Append(code.Create(OpCodes.Ldarg, p));
        code.Append(code.Create(OpCodes.Call, Hook("FixtureLight")));
        code.Append(code.Create(OpCodes.Ret));
        var drawer = main.Methods.Single(m => m.Name == "DrawNPCDirect" && m.Parameters.Count == 4);
        foreach (var call in drawer.Body.Instructions)
            if (call.Operand is MethodReference target && target.DeclaringType.FullName == "Microsoft.Xna.Framework.Graphics.SpriteBatch" &&
                target.Name == "Draw" && target.Parameters.Count == 9)
            {
                call.OpCode = OpCodes.Call;
                call.Operand = Hook(target.Parameters[6].ParameterType.FullName == "Microsoft.Xna.Framework.Vector2" ? "CaptureVectorSprite" : "CaptureSprite");
            }
        using var output = new FileStream(args[3], FileMode.CreateNew);
        game.Write(output);
    }
}
