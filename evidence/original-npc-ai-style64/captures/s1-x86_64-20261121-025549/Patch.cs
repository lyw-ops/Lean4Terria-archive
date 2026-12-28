using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// leafkit Cecil patcher for the aiStyle-64 (Firefly/Lightning Bug/Lavafly/Faeling) leaf: NPC.AI() is the unit under test. Run under the .NET 8 dotnet as:
//   Patch <vanilla Terraria.exe> <out Terraria.exe> <LeafProbe.exe>
// RECORDING HOOKS ONLY, with one declared body replacement (Dust.NewDust, client visual pool: returns the dedicated-server
// "no slot" index 6000 like the original does for netMode 2, and records its nine arguments; see REPORT).
//   NPC.AI()                    entry / before every ret : Probe.OnAiEnter(npc) / Probe.OnAiExit(npc)  (state before/after the call;
//                               short branches are widened first so inserting the exit hooks cannot overflow them)
//   Lighting.AddLight(int,int,float,float,float) body replaced: Probe.OnAddLight(...) records the request (light engine is client-only)
//   NPC.TargetClosest(bool)     entry/exit : Probe.OnTcEnter(npc, face) / Probe.OnTcExit(npc)  (callee return values)
//   UnifiedRandom.InternalSample entry     : Probe.OnRaw(this)                                  (raw draw counter)
//   NPC.GiveTownUniqueDataToNPCsThatNeedIt body replaced by a no-op (town NPC profiles need texture assets)
//   NPC.FindFrame body replaced by a no-op (sprite frame; needs texture metadata)
//   CombatText.NewText(string overload) body replaced by a no-op (UI text; needs fonts)
//   Dust.NewDust(9 args)        body replaced: Probe.OnNewDust(...) returns 6000 (the aiStyle-64 branch itself makes no dust; UpdateNPC may)
static class Patch
{
    static MethodDefinition One(ModuleDefinition m, string type, string name, Func<MethodDefinition, bool> pick)
    {
        var t = m.GetType(type) ?? throw new Exception("no type " + type);
        var l = t.Methods.Where(x => x.Name == name && pick(x)).ToList();
        if (l.Count != 1) throw new Exception(type + "::" + name + " matches " + l.Count);
        return l[0];
    }

    static void EntryHook(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args, bool skipBody = false)
    {
        var il = target.Body.GetILProcessor(); var first = target.Body.Instructions[0];
        for (int i = 0; i < args; i++) il.InsertBefore(first, il.Create(OpCodes.Ldarg, i));
        il.InsertBefore(first, il.Create(OpCodes.Call, m.ImportReference(hook)));
        if (skipBody) il.InsertBefore(first, il.Create(OpCodes.Ret));
    }

    // Replace the whole body by `ldarg 0..n-1 ; call hook ; ret` (Mono JITs dead code too and would run type initializers in it).
    static void ReplaceBody(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args)
    {
        var body = target.Body; var il = body.GetILProcessor();
        body.Instructions.Clear(); body.ExceptionHandlers.Clear(); body.Variables.Clear();
        for (int i = 0; i < args; i++) il.Append(il.Create(OpCodes.Ldarg, i));
        il.Append(il.Create(OpCodes.Call, m.ImportReference(hook)));
        il.Append(il.Create(OpCodes.Ret));
    }

    // Insert `ldarg.0 ; call hook` before the single `ret`; every branch that targeted the ret is retargeted to the hook.
    static void ExitHook(ModuleDefinition m, MethodDefinition target, MethodReference hook)
    {
        var body = target.Body; var il = body.GetILProcessor();
        var rets = body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToList();
        if (rets.Count != 1) throw new Exception(target.FullName + " has " + rets.Count + " rets");
        var ret = rets[0];
        var ld = il.Create(OpCodes.Ldarg_0); var call = il.Create(OpCodes.Call, m.ImportReference(hook));
        il.InsertBefore(ret, ld); il.InsertBefore(ret, call);
        foreach (var i in body.Instructions)
        {
            if (i.Operand == ret) i.Operand = ld;
            else if (i.Operand is Instruction[] sw) for (int k = 0; k < sw.Length; k++) if (sw[k] == ret) sw[k] = ld;
        }
        foreach (var h in body.ExceptionHandlers) { if (h.TryEnd == ret) h.TryEnd = ld; if (h.HandlerEnd == ret) h.HandlerEnd = ld; }
    }

    // Widen every short branch to its long form (so inserting instructions cannot overflow a short offset).
    static void Widen(MethodDefinition target)
    {
        foreach (var i in target.Body.Instructions)
        {
            var n = i.OpCode.Name;
            if (!n.EndsWith(".s") || (i.OpCode.FlowControl != FlowControl.Branch && i.OpCode.FlowControl != FlowControl.Cond_Branch)) continue;
            var f = typeof(OpCodes).GetField(i.OpCode.Code.ToString().Replace("_S", ""));
            if (f == null) throw new Exception("no long form for " + n);
            i.OpCode = (OpCode)f.GetValue(null);
        }
    }

    // Insert `ldarg.0 ; call hook` before EVERY ret; branches that targeted a ret are retargeted to its hook.
    static void ExitHookAll(ModuleDefinition m, MethodDefinition target, MethodReference hook)
    {
        Widen(target);
        var body = target.Body; var il = body.GetILProcessor();
        var rets = body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToList();
        var map = new System.Collections.Generic.Dictionary<Instruction, Instruction>();
        foreach (var ret in rets)
        {
            var ld = il.Create(OpCodes.Ldarg_0); var call = il.Create(OpCodes.Call, m.ImportReference(hook));
            il.InsertBefore(ret, ld); il.InsertBefore(ret, call); map[ret] = ld;
        }
        foreach (var i in body.Instructions)
        {
            if (i.Operand is Instruction t && map.TryGetValue(t, out var nt) && !map.ContainsValue(i)) i.Operand = nt;
            else if (i.Operand is Instruction[] sw) for (int k = 0; k < sw.Length; k++) if (map.TryGetValue(sw[k], out var nt2)) sw[k] = nt2;
        }
        foreach (var h in body.ExceptionHandlers)
        {
            if (h.TryEnd != null && map.TryGetValue(h.TryEnd, out var a)) h.TryEnd = a;
            if (h.HandlerEnd != null && map.TryGetValue(h.HandlerEnd, out var b)) h.HandlerEnd = b;
        }
        Console.Error.WriteLine("AI(): " + rets.Count + " rets hooked");
    }

    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(a[2]);
        MethodDefinition Hook(string name) => probe.GetType("Probe").Methods.Single(x => x.Name == name);
        var ai = One(game, "Terraria.NPC", "AI", x => x.Parameters.Count == 0);
        EntryHook(game, ai, Hook("OnAiEnter"), 1);
        ExitHookAll(game, ai, Hook("OnAiExit"));
        var light = One(game, "Terraria.Lighting", "AddLight", x => x.Parameters.Count == 5 && x.Parameters[0].ParameterType.Name == "Int32");
        ReplaceBody(game, light, Hook("OnAddLight"), 5);
        var tc = One(game, "Terraria.NPC", "TargetClosest", x => x.Parameters.Count == 1);
        EntryHook(game, tc, Hook("OnTcEnter"), 2);
        ExitHook(game, tc, Hook("OnTcExit"));
        var raw = One(game, "Terraria.Utilities.UnifiedRandom", "InternalSample", x => x.Parameters.Count == 0);
        EntryHook(game, raw, Hook("OnRaw"), 1);
        var dust = One(game, "Terraria.Dust", "NewDust", x => x.Parameters.Count == 9);
        ReplaceBody(game, dust, Hook("OnNewDust"), 9);
        // NPC.FindFrame (sprite frame selection, graphics only) pulls TownNPCProfiles/texture metadata when JIT-compiled;
        // the leaf's state has no frame fields, so its body is replaced by a no-op (declared in REPORT).
        var frame = One(game, "Terraria.NPC", "FindFrame", x => x.Parameters.Count == 0);
        ReplaceBody(game, frame, Hook("OnFindFrame"), 1);
        // CombatText.NewText(Rectangle, Color, string, bool, bool) measures with FontAssets (absent headless): damage numbers are UI
        // only, so the body is replaced by a no-op returning the "no slot" index 100 (declared in REPORT).
        var ctext = One(game, "Terraria.CombatText", "NewText", x => x.Parameters.Count == 5 && x.Parameters[2].ParameterType.Name == "String");
        ReplaceBody(game, ctext, Hook("OnCombatText"), 5);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        game.Write(output);
    }
}
