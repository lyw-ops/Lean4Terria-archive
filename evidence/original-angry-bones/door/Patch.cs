using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class Patch
{
    static Instruction Number(int value) => Instruction.Create(OpCodes.Ldc_I4, value);

    static void Main(string[] args)
    {
        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(Path.GetDirectoryName(args[0]));
        using var module = ModuleDefinition.ReadModule(args[0], new ReaderParameters { AssemblyResolver = resolver });
        var main = module.GetType("Terraria.Main");
        var randomField = main.Fields.Single(f => f.Name == "rand");
        var rng = module.GetType("Terraria.Utilities.UnifiedRandom");
        var table = rng.Fields.Single(f => f.Name == "SeedArray");
        var index = rng.Fields.Single(f => f.Name == "inext");
        var write = rng.Methods.Single(m => m.Name == "Next" && m.Parameters.Count == 1)
            .Body.Instructions.Select(i => i.Operand).OfType<MethodReference>()
            .First(m => m.DeclaringType.FullName == "System.Console" && m.Parameters[0].ParameterType.FullName == "System.Object");
        var spawner = module.GetTypes().Single(t => t.Name == "Spawner" && t.Methods.Any(m => m.Name == "SpawnAnNPC"));

        Instruction[] Print() => new[] {
            Instruction.Create(OpCodes.Box, module.TypeSystem.Int32), Instruction.Create(OpCodes.Call, write)
        };
        Instruction[] PrintValue(Instruction load) => new[] {load}.Concat(Print()).ToArray();

        // Keep original targets attached to the original operation through a new
        // first instruction so branches entering a sampled leaf still log it.
        void Before(MethodDefinition method, Instruction original, params Instruction[] added)
        {
            var il = method.Body.GetILProcessor();
            foreach (var i in method.Body.Instructions.ToArray())
            {
                if (i.Operand is Instruction dest && dest == original) i.Operand = added[0];
                if (i.Operand is Instruction[] table)
                    for (int j = 0; j < table.Length; j++)
                        if (table[j] == original) table[j] = added[0];
            }
            foreach (var ins in added) il.InsertBefore(original, ins);
        }

        // Growing existing bodies requires promoting short jumps whose distance
        // would otherwise exceed an sbyte. Always promote the whole modified body.
        void Widen(MethodDefinition method)
        {
            foreach (var ins in method.Body.Instructions)
                ins.OpCode = ins.OpCode.Code switch {
                    Code.Br_S => OpCodes.Br, Code.Brfalse_S => OpCodes.Brfalse, Code.Brtrue_S => OpCodes.Brtrue,
                    Code.Beq_S => OpCodes.Beq, Code.Bge_S => OpCodes.Bge, Code.Bgt_S => OpCodes.Bgt,
                    Code.Ble_S => OpCodes.Ble, Code.Blt_S => OpCodes.Blt, Code.Bne_Un_S => OpCodes.Bne_Un,
                    Code.Bge_Un_S => OpCodes.Bge_Un, Code.Bgt_Un_S => OpCodes.Bgt_Un,
                    Code.Ble_Un_S => OpCodes.Ble_Un, Code.Blt_Un_S => OpCodes.Blt_Un,
                    Code.Leave_S => OpCodes.Leave, _ => ins.OpCode
                };
        }

        // Copy the real native index and all 56 entries without drawing a sample.
        var dump = new MethodDefinition("DumpNightSpawnRandom", MethodAttributes.Assembly | MethodAttributes.HideBySig,
                                        module.TypeSystem.Void);
        rng.Methods.Add(dump);
        var rngIl = dump.Body.GetILProcessor();
        void Emit(params Instruction[] instructions) { foreach (var ins in instructions) rngIl.Append(ins); }
        Emit(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, index));
        Emit(Print());
        for (int i = 0; i < 56; i++)
        {
            Emit(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, table),
                 Number(i), Instruction.Create(OpCodes.Ldelem_I4));
            Emit(Print());
        }
        Emit(Instruction.Create(OpCodes.Ret));
        Instruction[] Dump() => new[] { Instruction.Create(OpCodes.Ldsfld, randomField), Instruction.Create(OpCodes.Call, dump) };

        var npc = module.GetType("Terraria.NPC");
        var entity = module.GetType("Terraria.Entity");
        var npcType = npc.Fields.Single(f => f.Name == "type");
        var active = npc.Fields.Single(f => f.Name == "active");
        var bitsType = module.GetTypeReferences().First(t => t.FullName == "System.BitConverter");
        var bytes = new ArrayType(module.TypeSystem.Byte);
        var getBytes = new MethodReference("GetBytes", bytes, bitsType);
        getBytes.Parameters.Add(new ParameterDefinition(module.TypeSystem.Single));
        var toInt = new MethodReference("ToInt32", module.TypeSystem.Int32, bitsType);
        toInt.Parameters.Add(new ParameterDefinition(bytes));
        toInt.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));

        FieldDefinition Field(string name) =>
            npc.Fields.FirstOrDefault(f => f.Name == name) ?? entity.Fields.Single(f => f.Name == name);

        Instruction[] FloatBits() => new[] {
            Instruction.Create(OpCodes.Call, getBytes), Number(0), Instruction.Create(OpCodes.Call, toInt)
        };

        var capture = new MethodDefinition("WriteNightEnemyState", MethodAttributes.Private | MethodAttributes.HideBySig,
                                           module.TypeSystem.Void);
        capture.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        npc.Methods.Add(capture);
        void Add(params Instruction[] group)
        {
            foreach (var i in group) capture.Body.GetILProcessor().Append(i);
        }
        Add(PrintValue(Instruction.Create(OpCodes.Ldarg_1)));
        foreach (var name in new[] {
            "whoAmI", "type", "netID", "aiStyle", "active", "width", "height", "target", "oldTarget",
            "direction", "directionY", "oldDirection", "oldDirectionY", "spriteDirection", "life",
            "lifeMax", "damage", "defDamage", "defense", "timeLeft", "collideX", "collideY",
            "noTileCollide", "noGravity", "wet", "justHit", "netUpdate", "stairFall", "soundDelay",
            "aiAction", "despawnEncouraged", "scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots"
        })
        {
            var f = Field(name);
            Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, f));
            if (f.FieldType.FullName == "System.Single") Add(FloatBits());
            Add(Print());
        }
        foreach (var name in new[] { "position", "velocity", "oldPosition", "oldVelocity" })
        {
            var f = Field(name);
            foreach (var member in new[] { "X", "Y" })
            {
                Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldflda, f),
                    Instruction.Create(OpCodes.Ldfld, new FieldReference(member, module.TypeSystem.Single, f.FieldType)));
                Add(FloatBits());
                Add(Print());
            }
        }
        foreach (var name in new[] { "ai", "localAI" })
        {
            for (int i = 0; i < 4; i++)
            {
                Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, Field(name)),
                    Number(i), Instruction.Create(OpCodes.Ldelem_R4));
                Add(FloatBits());
                Add(Print());
            }
        }
        foreach (var name in new[] { "targetRect", "frame" })
        {
            var f = Field(name);
            foreach (var member in new[] { "X", "Y", "Width", "Height" })
            {
                Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldflda, f),
                    Instruction.Create(OpCodes.Ldfld, new FieldReference(member, module.TypeSystem.Int32, f.FieldType)));
                Add(Print());
            }
        }
        Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, Field("frameCounter")),
            Instruction.Create(OpCodes.Conv_R4));
        Add(FloatBits());
        Add(Print());
        Add(Dump());
        Add(Instruction.Create(OpCodes.Ret));

        Instruction[] Snapshot(int marker) => new[] {
            Instruction.Create(OpCodes.Ldarg_0), Number(marker), Instruction.Create(OpCodes.Call, capture)
        };

        void Instrument(string methodName, int start, int end, bool traceBlocks)
        {
            var method = npc.Methods.Single(m => m.Name == methodName);
            var originals = method.Body.Instructions.ToArray();
            var tracked = new VariableDefinition(module.TypeSystem.Boolean);
            method.Body.Variables.Add(tracked);
            var entry = originals[0];
            var finish = Instruction.Create(OpCodes.Nop);
            var chosen = Instruction.Create(OpCodes.Ldc_I4_1);
            var setFlag = Instruction.Create(OpCodes.Stloc, tracked);
            Before(method, entry, new[] {
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, active),
                Instruction.Create(OpCodes.Brfalse, finish),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(31),
                Instruction.Create(OpCodes.Beq, chosen),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(294),
                Instruction.Create(OpCodes.Beq, chosen),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(295),
                Instruction.Create(OpCodes.Beq, chosen),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(296),
                Instruction.Create(OpCodes.Beq, chosen),
                finish, Number(0), Instruction.Create(OpCodes.Br, setFlag), chosen, setFlag,
                Instruction.Create(OpCodes.Ldloc, tracked), Instruction.Create(OpCodes.Brfalse, entry)
            }.Concat(Snapshot(start)).ToArray());
            if (traceBlocks)
            {
                var blocks = new System.Collections.Generic.HashSet<Instruction>();
                foreach (var i in originals)
                {
                    if (i.Operand is Instruction point) blocks.Add(point);
                    if (i.Operand is Instruction[] points) blocks.UnionWith(points);
                    if (i.OpCode.FlowControl == FlowControl.Cond_Branch && i.Next != null) blocks.Add(i.Next);
                }
                foreach (var block in originals.Where(i => i != entry && i.OpCode != OpCodes.Ret && blocks.Contains(i)))
                    Before(method, block, PrintValue(Number(-420020)).Concat(PrintValue(Number(block.Offset))).ToArray());
            }
            foreach (var ret in originals.Where(i => i.OpCode == OpCodes.Ret))
                Before(method, ret, new[] {
                    Instruction.Create(OpCodes.Ldloc, tracked), Instruction.Create(OpCodes.Brfalse, ret)
                }.Concat(Snapshot(end)).ToArray());
            Widen(method);
        }

        Instrument("UpdateNPC", -420000, -420001, false);
        Instrument("AI_003_Fighters", -420010, -420011, true);
        Instrument("UpdateCollision", -420030, -420031, false);
        Instrument("Collision_MoveSlopesAndStairFall", -420032, -420033, false);
        var phase = main.Methods.Single(m => m.Name == "UpdateWorld_NPCs");
        Before(phase, phase.Body.Instructions[0], PrintValue(Number(-420100)));
        Widen(phase);

        var spawnPhase = main.Methods.Single(m => m.Name == "UpdateWorld_SpawnNPCs");
        Before(spawnPhase, spawnPhase.Body.Instructions[0], PrintValue(Number(-440000)));
        Widen(spawnPhase);
        var attempt = spawner.Methods.Single(m => m.Name == "TrySpawnAnNPC");
        foreach (var ret in attempt.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(attempt, ret, PrintValue(Number(-440001)).Concat(PrintValue(Number(ret.Offset)))
                .Append(Instruction.Create(OpCodes.Dup)).Concat(Print()).ToArray());
        Widen(attempt);
        var spawn = spawner.Methods.Single(m => m.Name == "SpawnNPC" && m.Parameters.Count == 9);
        var start = PrintValue(Number(-440002)).AsEnumerable();
        foreach (var p in spawn.Parameters.Take(4))
            start = start.Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, p)));
        Before(spawn, spawn.Body.Instructions[0], start.ToArray());
        foreach (var ret in spawn.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(spawn, ret, PrintValue(Number(-440003))
                .Concat(PrintValue(Instruction.Create(OpCodes.Ldloc, spawn.Body.Variables[0]))).ToArray());
        Widen(spawn);
        // Door observations call the untouched native methods after logging their inputs.
        var worldGen = module.GetType("Terraria.WorldGen");
        void Observe(MethodDefinition method, int marker, bool returnsBool = false) {
            var first = method.Body.Instructions[0];
            var log = PrintValue(Number(marker)).AsEnumerable();
            foreach (var parameter in method.Parameters) {
                log = log.Append(Instruction.Create(OpCodes.Ldarg, parameter));
                if (parameter.ParameterType.FullName == "System.Single") log = log.Concat(FloatBits());
                log = log.Concat(Print());
            }
            Before(method, first, log.ToArray());
            if (returnsBool) foreach (var ret in method.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
                Before(method, ret, PrintValue(Number(marker - 1)).Append(Instruction.Create(OpCodes.Dup)).Concat(Print()).ToArray());
            Widen(method);
        }
        Observe(worldGen.Methods.Single(m => m.Name == "OpenDoor"), -460010, true);
        Observe(worldGen.Methods.Single(m => m.Name == "KillTile"), -460020);
        Observe(module.GetType("Terraria.Audio.SoundEngine").Methods.Single(m => m.Name == "PlaySound" && m.Parameters.Count == 6), -460030);
        void ObservePartial(MethodDefinition method, int marker, int[] arguments, bool result = false) {
            var log = PrintValue(Number(marker)).AsEnumerable();
            foreach (var a in arguments) log = log.Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, method.Parameters[a])));
            Before(method, method.Body.Instructions[0], log.ToArray());
            if (result) foreach (var ret in method.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
                Before(method, ret, PrintValue(Number(marker - 1)).Append(Instruction.Create(OpCodes.Dup)).Concat(Print()).ToArray());
            Widen(method);
        }
        ObservePartial(worldGen.Methods.Single(m => m.Name == "KillTile_GetTileDustAmount"), -460040, new[]{0}, true);
        ObservePartial(worldGen.Methods.Single(m => m.Name == "KillTile_MakeTileDust"), -460050, new[]{0,1}, true);
        ObservePartial(module.GetType("Terraria.Dust").Methods.Single(m => m.Name == "NewDust" && m.Parameters.Count == 9), -460060, new[]{3}, true);
        var mark = new MethodDefinition("ProbeDoorMarker", MethodAttributes.Public | MethodAttributes.Static,
            module.TypeSystem.Void);
        mark.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        main.Methods.Add(mark);
        foreach (var ins in PrintValue(Number(-460000)).Concat(PrintValue(Instruction.Create(OpCodes.Ldarg_0)))) mark.Body.GetILProcessor().Append(ins);
        mark.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
        var doorRandom = new MethodDefinition("ProbeDoorRandom", MethodAttributes.Public | MethodAttributes.Static, module.TypeSystem.Void);
        doorRandom.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        main.Methods.Add(doorRandom);
        foreach(var ins in PrintValue(Number(-460070)).Concat(PrintValue(Instruction.Create(OpCodes.Ldarg_0))).Concat(Dump())) doorRandom.Body.GetILProcessor().Append(ins);
        doorRandom.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call, worldGen.Methods.Single(m=>m.Name=="get_genRand")));
        doorRandom.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,dump));
        doorRandom.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
        var cursor = new MethodDefinition("ProbeRandomCursor", MethodAttributes.Public | MethodAttributes.Static,
            module.TypeSystem.Int32);
        main.Methods.Add(cursor);
        foreach (var ins in new[] {Instruction.Create(OpCodes.Ldsfld, randomField), Instruction.Create(OpCodes.Ldfld,index), Instruction.Create(OpCodes.Conv_I4), Instruction.Create(OpCodes.Ret)}) cursor.Body.GetILProcessor().Append(ins);
        module.Write(args[1]);
    }
}
