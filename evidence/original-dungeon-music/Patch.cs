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

    static void InstrumentReturns(MethodDefinition method, MethodReference hook, bool random)
    {
        var il = method.Body.GetILProcessor();
        foreach (var ret in method.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
        {
            // Keep branch targets at the old ret instruction.
            ret.OpCode = OpCodes.Dup;
            var p = ret;
            if (random)
            {
                var load = il.Create(OpCodes.Ldarg_0);
                il.InsertAfter(p, load);
                p = load;
            }
            else
            {
                foreach (var opcode in new[] { OpCodes.Ldarg_0, OpCodes.Ldarg_1, OpCodes.Ldarg_2, OpCodes.Ldarg_3 })
                {
                    var load = il.Create(opcode);
                    il.InsertAfter(p, load);
                    p = load;
                }
                var start = il.Create(OpCodes.Ldarg_S, method.Parameters[4]);
                il.InsertAfter(p, start);
                p = start;
            }
            var call = il.Create(OpCodes.Call, hook);
            il.InsertAfter(p, call);
            il.InsertAfter(call, il.Create(OpCodes.Ret));
        }
    }

    static void Main(string[] args)
    {
        var root = args[0];
        foreach (var path in args.Skip(1).Take(2)) Check(path, root, true);
        Check(args[3], root, false);
        using var game = AssemblyDefinition.ReadAssembly(args[1], new ReaderParameters { InMemory = true });
        using var probe = AssemblyDefinition.ReadAssembly(args[2], new ReaderParameters { InMemory = true });
        var module = game.MainModule;
        var hooks = probe.MainModule.GetType("Probe");
        MethodReference Hook(string name) => module.ImportReference(hooks.Methods.Single(m => m.Name == name));
        var rng = module.GetType("Terraria.Utilities.UnifiedRandom");
        InstrumentReturns(rng.Methods.Single(m => m.Name == "InternalSample"), Hook("RecordSample"), true);
        var npc = module.GetType("Terraria.NPC");
        InstrumentReturns(npc.Methods.Single(m => m.Name == "NewNPC" && m.Parameters.Count == 10), Hook("RecordSpawn"), false);
        var drawButtons = module.GetType("Terraria.GameContent.UI.NPCChatPanel").Methods.Single(m => m.Name == "DrawButtons");
        var buttonTest = drawButtons.Body.Instructions.Single(i =>
            i.Operand is MethodReference m && m.DeclaringType.Name == "Rectangle" && m.Name == "Contains");
        var panelIL = drawButtons.Body.GetILProcessor();
        var duplicate = panelIL.Create(OpCodes.Dup);
        var bounds = panelIL.Create(OpCodes.Ldloc, drawButtons.Body.Variables[5]);
        var action = panelIL.Create(OpCodes.Ldloc, drawButtons.Body.Variables[7]);
        panelIL.InsertAfter(buttonTest, duplicate);
        panelIL.InsertAfter(duplicate, bounds);
        panelIL.InsertAfter(bounds, action);
        panelIL.InsertAfter(action, panelIL.Create(OpCodes.Call, Hook("RecordButton")));
        var draw = module.GetType("Terraria.UI.Chat.ChatManager");
        foreach (var method in draw.Methods.Where(m => m.HasBody &&
            (m.Name == "DrawColorCodedStringShadow" || m.Name == "DrawColorCodedString"))) Skip(method);
        Skip(module.GetType("Terraria.UI.Gamepad.UILinkPointNavigator").Methods.Single(m => m.Name == "SetPosition"));
        Skip(module.GetType("Terraria.UI.IngameUIWindows").Methods.Single(m => m.Name == "CloseAll"));
        Skip(module.GetType("Terraria.GameContent.Achievements.AchievementsHelper").Methods.Single(m => m.Name == "TryGrantingBestiary100PercentAchievement"));
        // Other rendering setup stays in native code. Only asset I/O is skipped.
        Skip(module.GetType("Terraria.Main").Methods.Single(m => m.Name == "LoadNPC" && m.Parameters.Count == 1));
        if (args.Length > 4 && args[4] == "boss-ui")
        {
            var helper = module.GetType("Terraria.GameContent.UI.BigProgressBar.BigProgressBarHelper");
            var fancyBar = helper.Methods.Single(m => m.Name == "DrawFancyBar" && m.Parameters.Count == 5);
            var body = fancyBar.Body.Instructions;
            body[0].OpCode = OpCodes.Call;
            body[0].Operand = Hook("BarTexture");
            for (int index = 1; index < 5; ++index)
            {
                body[index].OpCode = OpCodes.Nop;
                body[index].Operand = null;
            }
            foreach (var drawCall in body.Where(i => i.Operand is MethodReference m &&
              m.DeclaringType.Name == "SpriteBatch" && m.Name == "Draw").ToArray())
            {
                var vectorScale = ((MethodReference)drawCall.Operand).Parameters[6].ParameterType.Name == "Vector2";
                drawCall.OpCode = OpCodes.Call;
                drawCall.Operand = Hook(vectorScale ? "RecordBarScaled" : "RecordBarSprite");
            }
            var border = module.GetType("Terraria.Utils").Methods.Single(m => m.Name == "DrawBorderStringFourWay");
            foreach (var call in border.Body.Instructions.Where(i => i.Operand is MethodReference m &&
              m.DeclaringType.Name == "DynamicSpriteFontExtensionMethods" && m.Name == "DrawString").ToArray())
                call.Operand = Hook("RecordBarText");
        }
        if (args.Length > 4 && args[4] == "dungeon-music")
        {
            var update = module.GetType("Terraria.Main").Methods.Single(m => m.Name == "UpdateAudio");
            var updateIL = update.Body.GetILProcessor();
            foreach (var handler in update.Body.ExceptionHandlers.Where(h => h.HandlerType == ExceptionHandlerType.Catch))
            {
                var caught = updateIL.Create(OpCodes.Dup);
                var report = updateIL.Create(OpCodes.Call, Hook("ReportMusicError"));
                updateIL.InsertBefore(handler.HandlerStart, caught);
                updateIL.InsertAfter(caught, report);
                if (handler.TryEnd == handler.HandlerStart) handler.TryEnd = caught;
                handler.HandlerStart = caught;
            }
            var legacy = module.GetType("Terraria.Audio.LegacyAudioSystem");
            foreach (var method in legacy.Methods.Where(m => m.HasBody))
            {
                var il = method.Body.GetILProcessor();
                foreach (var instruction in method.Body.Instructions.Where(i => i.Operand is MethodReference called
                        && called.DeclaringType.Name == "WaveBank" && called.Name == "get_IsPrepared").ToArray())
                {
                    instruction.OpCode = OpCodes.Pop;
                    instruction.Operand = null;
                    il.InsertAfter(instruction, il.Create(OpCodes.Ldc_I4_1));
                }
            }
            var engine = module.GetType("Terraria.Audio.SoundEngine");
            Skip(engine.Methods.Single(m => m.Name == "Update"));
            Skip(engine.Methods.Single(m => m.Name == "StopAmbientSounds"));
            Skip(legacy.Methods.Single(m => m.Name == "UpdateAudioEngine"));
            var focus = module.GetType("Terraria.FocusHelper").Methods.Single(m => m.Name == "get_AllowMusic");
            focus.Body.Instructions.Clear();
            focus.Body.ExceptionHandlers.Clear();
            focus.Body.GetILProcessor().Emit(OpCodes.Ldc_I4_1);
            focus.Body.GetILProcessor().Emit(OpCodes.Ret);
        }
        using var output = new FileStream(args[3], FileMode.CreateNew);
        game.Write(output);
    }
}
