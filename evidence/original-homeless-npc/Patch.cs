using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// OriginalHomelessNpc Cecil patcher (leafkit). Run under the .NET 8 dotnet as: Patch <vanilla Terraria.exe> <out Terraria.exe> <LeafProbe.exe>
// Only side effects outside the leaf's scope are replaced (texture asset requests); no body of WorldGen.* / NPC.* logic is touched.
// The legacy .NET 8 host gave Main.Assets a proxy that answered every Request with null; the shipped Mono has no DispatchProxy, so the
// same effect is made here: inside the town-NPC profile constructors every `Main.Assets.Request<Texture2D>(name, mode)` call is
// replaced by `pop; pop; pop; ldnull` (arguments still evaluated, result null). Everything else in the constructors runs unchanged
// (v1 skipped whole bodies, which left VariantNPCProfile._variants null and made RollVariation throw: see Patch.v1-skipbody.cs.bak).
static class Patch
{
    static void EntryHook(ModuleDefinition m, MethodDefinition target, MethodReference hook, int args, bool skipBody = false)
    {
        var il = target.Body.GetILProcessor(); var first = target.Body.Instructions[0];
        for (int i = 0; i < args; i++) il.InsertBefore(first, il.Create(OpCodes.Ldarg, i));
        il.InsertBefore(first, il.Create(OpCodes.Call, m.ImportReference(hook)));
        if (skipBody) il.InsertBefore(first, il.Create(OpCodes.Ret));
    }

    static void Main(string[] a)
    {
        var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[1])));
        resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(System.IO.Path.GetFullPath(a[0])));
        using var game = ModuleDefinition.ReadModule(a[0], new ReaderParameters { InMemory = true, AssemblyResolver = resolver });
        using var probe = ModuleDefinition.ReadModule(a[2]);
        int n = 0;
        foreach (var t in game.GetTypes().Where(t => t.FullName.StartsWith("Terraria.GameContent.Profiles/")))
            foreach (var c in t.Methods.Where(x => x.IsConstructor && !x.IsStatic && x.HasBody))
            {
                var il = c.Body.GetILProcessor();
                foreach (var ins in c.Body.Instructions.Where(i => i.Operand is GenericInstanceMethod g && g.Name == "Request"
                             && g.DeclaringType.FullName == "ReLogic.Content.IAssetRepository").ToList())
                {
                    var g = (GenericInstanceMethod)ins.Operand;
                    if (g.Parameters.Count != 2 || !g.HasThis) throw new Exception("unexpected Request overload in " + c.FullName);
                    ins.OpCode = OpCodes.Pop; ins.Operand = null;   // same Instruction object: branch targets stay valid
                    var a1 = il.Create(OpCodes.Pop); var a2 = il.Create(OpCodes.Pop); var nul = il.Create(OpCodes.Ldnull);
                    il.InsertAfter(ins, a1); il.InsertAfter(a1, a2); il.InsertAfter(a2, nul);
                    n++; Console.WriteLine("nulled Request in " + c.FullName);
                }
            }
        // the announcement broadcast ends in the chat window (UI only: it measures text with a font that headless runs do not have);
        // the text is recorded by the probe and the body skipped, as the legacy host's null chat monitor did
        var chat = game.GetType("Terraria.GameContent.UI.Chat.RemadeChatMonitor").Methods.Single(x => x.Name == "NewTextMultiline");
        EntryHook(game, chat, probe.GetType("Probe").Methods.Single(x => x.Name == "OnChatText"), 2, skipBody: true);
        // observation only (bodies run): the announcement's NetworkText and AchievementsHelper.NotifyProgressionEvent(id)
        var bc = game.GetType("Terraria.Chat.ChatHelper").Methods.Single(x => x.Name == "BroadcastChatMessage" && x.Parameters.Count == 3);
        EntryHook(game, bc, probe.GetType("Probe").Methods.Single(x => x.Name == "OnBroadcast"), 1);
        var pe = game.GetType("Terraria.GameContent.Achievements.AchievementsHelper").Methods.Single(x => x.Name == "NotifyProgressionEvent");
        EntryHook(game, pe, probe.GetType("Probe").Methods.Single(x => x.Name == "OnProgressionEvent"), 1);
        Console.WriteLine("hooked " + bc.FullName + " and " + pe.FullName);
        if (n != 6) throw new Exception("expected 6 profile Request calls, got " + n);
        using var output = new System.IO.FileStream(a[1], System.IO.FileMode.CreateNew);
        game.Write(output);
    }
}
