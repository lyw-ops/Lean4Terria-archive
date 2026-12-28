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
        // Read-only CIL audit of pristine desktop and server copies, before observers.
        var auditDir = Path.GetDirectoryName(args[1]);
        foreach (var source in new[]{"vanilla-desktop.exe", "vanilla-server.exe"}) {
            using var original = ModuleDefinition.ReadModule(Path.Combine(auditDir, source));
            var wanted = new[]{"ItemCheck", "ItemCheckWrapped", "ItemCheck_OwnerOnlyCode", "PlaceThing", "PlaceThing_Tiles", "TileTargetDesired", "get_CCed", "CheckDismount", "get_DismountOnItemUse", "get_GamepadDisableCursorItemIcon"};
            foreach(var t in original.GetTypes()) foreach(var m in t.Methods.Where(m=>m.HasBody && wanted.Contains(m.Name))) {
                using var w = new StreamWriter(Path.Combine(auditDir,source+"-"+t.Name+"."+m.Name+".il"));
                w.WriteLine(m.FullName);foreach(var i in m.Body.Instructions) w.WriteLine(i);
            }
        }
        var main = module.GetType("Terraria.Main");
        var continuity = module.GetType("Terraria.GameContent.SmartCursorHelper").Fields.Single(f=>f.Name=="_lockedContinuityCoords");
        var pointType = ((GenericInstanceType)continuity.FieldType).GenericArguments[0];
        var pointCtor = new MethodReference(".ctor",module.TypeSystem.Void,pointType){HasThis=true};
        pointCtor.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));pointCtor.Parameters.Add(new ParameterDefinition(module.TypeSystem.Int32));
        var nullableCtor = new MethodReference(".ctor",module.TypeSystem.Void,continuity.FieldType){HasThis=true};
        nullableCtor.Parameters.Add(new ParameterDefinition(((GenericInstanceType)continuity.FieldType).ElementType.GenericParameters[0]));
        var setContinuity = new MethodDefinition("ProbeSetContinuity",MethodAttributes.Public|MethodAttributes.Static,module.TypeSystem.Void);
        foreach(var p in new[]{module.TypeSystem.Boolean,module.TypeSystem.Int32,module.TypeSystem.Int32})setContinuity.Parameters.Add(new ParameterDefinition(p));
        main.Methods.Add(setContinuity);var ci=setContinuity.Body.GetILProcessor();var done=Instruction.Create(OpCodes.Ret);var set=Instruction.Create(OpCodes.Ldarg_1);
        ci.Append(Instruction.Create(OpCodes.Ldarg_0));ci.Append(Instruction.Create(OpCodes.Brtrue,set));
        ci.Append(Instruction.Create(OpCodes.Ldsflda,continuity));ci.Append(Instruction.Create(OpCodes.Initobj,continuity.FieldType));ci.Append(Instruction.Create(OpCodes.Br,done));
        ci.Append(set);ci.Append(Instruction.Create(OpCodes.Ldarg_2));ci.Append(Instruction.Create(OpCodes.Newobj,pointCtor));ci.Append(Instruction.Create(OpCodes.Newobj,nullableCtor));ci.Append(Instruction.Create(OpCodes.Stsfld,continuity));ci.Append(done);
        var randomField = main.Fields.Single(f => f.Name == "rand");
        var rng = module.GetType("Terraria.Utilities.UnifiedRandom");
        var table = rng.Fields.Single(f => f.Name == "SeedArray");
        var index = rng.Fields.Single(f => f.Name == "inext");
        // Read the actual cursor without consuming a random number.
        var cursor = new MethodDefinition("ProbeRandomCursor", MethodAttributes.Public | MethodAttributes.Static, module.TypeSystem.Int32);
        main.Methods.Add(cursor);
        var cursorIl = cursor.Body.GetILProcessor();
        cursorIl.Append(Instruction.Create(OpCodes.Ldsfld, randomField));
        cursorIl.Append(Instruction.Create(OpCodes.Ldfld, index));
        cursorIl.Append(Instruction.Create(OpCodes.Conv_I4));
        cursorIl.Append(Instruction.Create(OpCodes.Ret));

        // Optional declared headless fixture: real, unloaded Asset<T> objects
        // for Gore.Update's IsLoaded query. No Gore/NPC/collision method changes.
        var textureGores = module.GetType("Terraria.GameContent.TextureAssets").Fields.Single(f => f.Name == "Gore");
        var assetType = ((ArrayType)textureGores.FieldType).ElementType;
        var typeType = new TypeReference("System", "Type", module, module.TypeSystem.CoreLibrary);
        var handleType = new TypeReference("System", "RuntimeTypeHandle", module, module.TypeSystem.CoreLibrary, true);
        var formatterType = new TypeReference("System.Runtime.Serialization", "FormatterServices", module, module.TypeSystem.CoreLibrary);
        var getType = new MethodReference("GetTypeFromHandle", typeType, typeType);
        getType.Parameters.Add(new ParameterDefinition(handleType));
        var uninitialized = new MethodReference("GetUninitializedObject", module.TypeSystem.Object, formatterType);
        uninitialized.Parameters.Add(new ParameterDefinition(typeType));
        var assets = new MethodDefinition("ProbeInitUnloadedGoreAssets", MethodAttributes.Public | MethodAttributes.Static, module.TypeSystem.Void);
        main.Methods.Add(assets);
        var assetsIl = assets.Body.GetILProcessor();
        var count = module.GetType("Terraria.ID.GoreID").Fields.Single(f => f.Name == "Count");
        assetsIl.Append(count.HasConstant ? Number(Convert.ToInt32(count.Constant)) : Instruction.Create(OpCodes.Ldsfld,count));
        assetsIl.Append(Instruction.Create(OpCodes.Newarr,assetType));
        assetsIl.Append(Instruction.Create(OpCodes.Stsfld,textureGores));
        foreach(var typ in new[]{151,152,153})
        {
            assetsIl.Append(Instruction.Create(OpCodes.Ldsfld,textureGores));
            assetsIl.Append(Number(typ));
            assetsIl.Append(Instruction.Create(OpCodes.Ldtoken,assetType));
            assetsIl.Append(Instruction.Create(OpCodes.Call,getType));
            assetsIl.Append(Instruction.Create(OpCodes.Call,uninitialized));
            assetsIl.Append(Instruction.Create(OpCodes.Castclass,assetType));
            assetsIl.Append(Instruction.Create(OpCodes.Stelem_Ref));
        }
        assetsIl.Append(Instruction.Create(OpCodes.Ret));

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
            "aiAction", "despawnEncouraged", "scale", "rotation", "stepSpeed", "gfxOffY", "npcSlots", "friendlyRegen"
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
        Add(Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, Field("immune")),
            Number(255), Instruction.Create(OpCodes.Ldelem_I4));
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
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(123),
                Instruction.Create(OpCodes.Beq, chosen),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(685),
                Instruction.Create(OpCodes.Beq, chosen),
                Instruction.Create(OpCodes.Ldarg_0), Instruction.Create(OpCodes.Ldfld, npcType), Number(70),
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
        Instrument("AI", -420010, -420011, false);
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

        var birth = npc.Methods.Single(m => m.Name == "NewNPC" && m.Parameters.Count == 10);
        var birthEntry = birth.Body.Instructions[0];
        var isSlime = Instruction.Create(OpCodes.Ldarg, birth.Parameters[3]);
        Before(birth, birthEntry, new[] { isSlime, Number(123), Instruction.Create(OpCodes.Bne_Un, birthEntry) }
            .Concat(PrintValue(Number(-440004)))
            .Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, birth.Parameters[1])))
            .Concat(PrintValue(Instruction.Create(OpCodes.Ldarg, birth.Parameters[2]))).ToArray());
        foreach (var ret in birth.Body.Instructions.Where(i => i.OpCode == OpCodes.Ret).ToArray())
            Before(birth, ret, new[] {
                Instruction.Create(OpCodes.Ldarg, birth.Parameters[3]), Number(123),
                Instruction.Create(OpCodes.Bne_Un, ret)
            }.Concat(PrintValue(Number(-440005))).Append(Instruction.Create(OpCodes.Dup)).Concat(Print()).ToArray());
        Widen(birth);

        // ---- client-caller-integration additions (record-only counters and one cloned DoDraw slice) ----
        // Main.ProbeDrawLighting: the original Main.DoDraw instructions IL_0390..03be (renderNow: renderCount = 99,
        // two GetAreaToLight/LightTiles, renderCount = 99), IL_03cc..03d1 (renderNow = false) and IL_0eac..0eb5
        // (the ordinary GetAreaToLight/LightTiles), cloned in order with the original locals. A branch leaving a
        // range at its end continues with the next range. Nothing else of DoDraw (GPU) is run.
        var draw = main.Methods.Single(m => m.Name == "DoDraw");
        var lightDraw = new MethodDefinition("ProbeDrawLighting", MethodAttributes.Public, module.TypeSystem.Void);
        main.Methods.Add(lightDraw);
        lightDraw.Body.InitLocals = true;
        lightDraw.Body.MaxStackSize = draw.Body.MaxStackSize;
        foreach (var v in draw.Body.Variables) lightDraw.Body.Variables.Add(new VariableDefinition(v.VariableType));
        var ranges = new[] { (0x0390, 0x03bf), (0x03cc, 0x03d2), (0x0eac, 0x0eb6) };
        var pieces = ranges.Select(r => draw.Body.Instructions.Where(i => r.Item1 <= i.Offset && i.Offset < r.Item2).ToArray()).ToArray();
        if (pieces[0][0].OpCode != OpCodes.Ldsfld || ((FieldReference)pieces[0][0].Operand).Name != "renderNow") throw new Exception("DoDraw slice 1");
        if (pieces[1].Length != 2 || ((FieldReference)pieces[1][1].Operand).Name != "renderNow") throw new Exception("DoDraw slice 2");
        if (pieces[2].Length != 2 || ((MethodReference)pieces[2][1].Operand).Name != "LightTiles") throw new Exception("DoDraw slice 3");
        var clones = pieces.SelectMany(x => x).ToDictionary(i => i, _ => Instruction.Create(OpCodes.Nop));
        var drawEnd = Instruction.Create(OpCodes.Ret);
        for (int r = 0; r < pieces.Length; r++)
        {
            var next = r + 1 < pieces.Length ? clones[pieces[r + 1][0]] : drawEnd;
            foreach (var i in pieces[r])
            {
                var d = clones[i];
                d.OpCode = i.OpCode;
                d.Operand = i.Operand switch {
                    Instruction t => clones.TryGetValue(t, out var c) ? c : t.Offset == ranges[r].Item2 ? next : throw new Exception("DoDraw external branch " + t),
                    VariableDefinition v => lightDraw.Body.Variables[v.Index],
                    ParameterDefinition _ => throw new Exception("DoDraw parameter"),
                    _ => i.Operand };
                lightDraw.Body.GetILProcessor().Append(d);
            }
        }
        lightDraw.Body.GetILProcessor().Append(drawEnd);
        Widen(lightDraw);

        // Entry counters: read-only observation of how often the original bodies ran.
        FieldDefinition Counter(string name)
        {
            var f = new FieldDefinition("ProbeCount" + name, FieldAttributes.Public | FieldAttributes.Static, module.TypeSystem.Int32);
            main.Fields.Add(f);
            return f;
        }
        Instruction[] Bump(FieldDefinition f) => new[] {
            Instruction.Create(OpCodes.Ldsfld, f), Instruction.Create(OpCodes.Ldc_I4_1),
            Instruction.Create(OpCodes.Add), Instruction.Create(OpCodes.Stsfld, f) };
        void CountEntry(MethodDefinition method, string name)
        {
            Before(method, method.Body.Instructions[0], Bump(Counter(name)));
            Widen(method);
        }
        var player = module.GetType("Terraria.Player");
        var selection = player.NestedTypes.Single(t => t.Name == "SelectedItemState");
        var scene = module.GetType("Terraria.SceneMetrics");
        var engine = module.GetType("Terraria.Graphics.Light.LightingEngine");
        CountEntry(engine.Methods.Single(m => m.Name == "ProcessArea"), "ProcessArea");
        CountEntry(main.Methods.Single(m => m.Name == "UpdateSceneMetrics"), "MainUpdateSceneMetrics");
        CountEntry(main.Methods.Single(m => m.Name == "BlackFadeCameraTeleport"), "BlackFade");
        CountEntry(scene.Methods.Single(m => m.Name == "Scan"), "Scan");
        CountEntry(scene.Methods.Single(m => m.Name == "ScanTiles"), "ScanTiles");
        CountEntry(scene.Methods.Single(m => m.Name == "AddPlayerEffects"), "AddPlayerEffects");
        CountEntry(player.Methods.Single(m => m.Name == "UpdateSceneMetrics"), "PlayerUpdateSceneMetrics");
        CountEntry(player.Methods.Single(m => m.Name == "UpdateBiomes"), "UpdateBiomes");
        CountEntry(player.Methods.Single(m => m.Name == "dropItemCheck"), "DropItemCheck");
        CountEntry(player.Methods.Single(m => m.Name == "DropSelectedItem" && m.Parameters.Count == 0), "DropSelectedItem");
        CountEntry(player.Methods.Single(m => m.Name == "ItemCheck" && m.Parameters.Count == 0), "ItemCheck");
        CountEntry(player.Methods.Single(m => m.Name == "ResetEffects"), "ResetEffects");
        CountEntry(selection.Methods.Single(m => m.Name == "Select"), "Select");
        CountEntry(selection.Methods.Single(m => m.Name == "Update"), "SelectionUpdate");
        CountEntry(selection.Methods.Single(m => m.Name == "OnSelectionChanged"), "SelectionChanged");
        // Select's PlaySound(12): count the call sites reached (the dedicated host plays no sound).
        var select = selection.Methods.Single(m => m.Name == "Select");
        var menuTick = Counter("SelectSound");
        foreach (var call in select.Body.Instructions.Where(i => i.Operand is MethodReference r &&
                     r.DeclaringType.FullName == "Terraria.Audio.SoundEngine" && r.Name == "PlaySound").ToArray())
            Before(select, call, Bump(menuTick));
        Widen(select);
        // ---- original-candle-placement additions (record-only entry / call-site counters) ----
        var worldGen = module.GetType("Terraria.WorldGen");
        var tileObject = module.GetType("Terraria.TileObject");
        var dustType = module.GetType("Terraria.Dust");
        var itemType = module.GetType("Terraria.Item");
        CountEntry(player.Methods.Single(m => m.Name == "ItemCheck_OwnerOnlyCode"), "OwnerOnly");
        CountEntry(player.Methods.Single(m => m.Name == "PlaceThing"), "PlaceThing");
        var iconWrite=Counter("PlacementIconWrite");
        var tilesMethod=player.Methods.Single(m=>m.Name=="PlaceThing_Tiles");
        foreach(var site in tilesMethod.Body.Instructions.Where(i=>i.OpCode==OpCodes.Stfld && i.Operand is FieldReference f && f.Name=="cursorItemIconEnabled").ToArray())
            Before(tilesMethod,site,Bump(iconWrite));
        Widen(tilesMethod);
        CountEntry(player.Methods.Single(m => m.Name == "PlaceThing_Tiles"), "PlaceThingTiles");
        CountEntry(player.Methods.Single(m => m.Name == "PlaceThing_Tiles_PlaceIt"), "PlaceIt");
        CountEntry(player.Methods.Single(m => m.Name == "ItemCheck_StartActualUse"), "StartUse");
        CountEntry(player.Methods.Single(m => m.Name == "ItemCheck_EmitHeldItemLight"), "HeldLight");
        CountEntry(player.Methods.Single(m => m.Name == "TileInteractionsUse"), "TileInteractionsUse");
        CountEntry(player.Methods.Single(m => m.Name == "PickTile"), "PickTile");
        CountEntry(tileObject.Methods.Single(m => m.Name == "CanPlace"), "CanPlace");
        CountEntry(tileObject.Methods.Single(m => m.Name == "Place"), "ObjectPlace");
        CountEntry(worldGen.Methods.Single(m => m.Name == "KillTile"), "KillTile");
        CountEntry(worldGen.Methods.Single(m => m.Name == "PlaceTile"), "PlaceTile");
        CountEntry(worldGen.Methods.Single(m => m.Name == "CheckOnTable1x1"), "CheckOnTable");
        CountEntry(worldGen.Methods.Single(m => m.Name == "SquareTileFrame" && m.Parameters.Count == 3), "SquareTileFrame");
        var newDust = Counter("NewDust");
        foreach (var m in dustType.Methods.Where(m => m.Name == "NewDust" && m.HasBody).ToArray())
        { Before(m, m.Body.Instructions[0], Bump(newDust)); Widen(m); }
        var newItem = Counter("NewItem");
        foreach (var m in itemType.Methods.Where(m => m.Name == "NewItem" && m.HasBody).ToArray())
        { Before(m, m.Body.Instructions[0], Bump(newItem)); Widen(m); }
        // Call sites of SoundEngine.PlaySound reached inside the two methods (the dedicated host plays no sound).
        void CountSoundSites(MethodDefinition method, string name)
        {
            var f = Counter(name);
            foreach (var call in method.Body.Instructions.Where(i => i.Operand is MethodReference r &&
                         r.DeclaringType.FullName == "Terraria.Audio.SoundEngine" && r.Name == "PlaySound").ToArray())
                Before(method, call, Bump(f));
            Widen(method);
        }
        CountSoundSites(player.Methods.Single(m => m.Name == "PlaceThing_Tiles_PlaceIt"), "PlaceItSound");
        CountSoundSites(player.Methods.Single(m => m.Name == "ItemCheck_StartActualUse"), "UseSound");
        // Dump the methods under test from this private copy, before instrumentation offsets matter to nobody.
        module.Write(args[1]);
    }
}
