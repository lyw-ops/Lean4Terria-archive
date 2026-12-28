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

        var console=new TypeReference("System","Console",module,module.TypeSystem.CoreLibrary);
        var write=new MethodReference("WriteLine",module.TypeSystem.Void,console);
        write.Parameters.Add(new ParameterDefinition(module.TypeSystem.Object));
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
        using var helper=ModuleDefinition.ReadModule(args[3]);
        var recording=helper.GetType("ClientRecorder");
        MethodReference Hook(string name)=>module.ImportReference(recording.Methods.Single(m=>m.Name==name));
        foreach(string name in new[]{"Init","Phase","Stage","Snapshot","Finish","AdvanceClock","SetupPickup","PickupStep","PickupMetadata","PickupVoidMetadata"}){
            var original=recording.Methods.Single(m=>m.Name==name);
            var wrapper=new MethodDefinition("ProbeClient"+name,MethodAttributes.Public|MethodAttributes.Static,module.ImportReference(original.ReturnType));
            foreach(var arg in original.Parameters)wrapper.Parameters.Add(new ParameterDefinition(module.ImportReference(arg.ParameterType)));
            main.Methods.Add(wrapper);foreach(var arg in wrapper.Parameters)wrapper.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ldarg,arg));
            wrapper.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,Hook(name)));wrapper.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
        }
        void Record(MethodDefinition m,string entry,string returned){
            var first=m.Body.Instructions[0];var added=m.Parameters.Select(p=>Instruction.Create(OpCodes.Ldarg,p)).Concat(new[]{Instruction.Create(OpCodes.Call,Hook(entry))}).ToArray();Before(m,first,added);
            foreach(var ret in m.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray())Before(m,ret,Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Call,Hook(returned)));
            Widen(m);
        }
        Record(dustType.Methods.Single(m=>m.Name=="NewDust"&&m.Parameters.Count==9),"NewDust","DustReturned");
        Record(module.GetType("Terraria.Audio.SoundEngine").Methods.Single(m=>m.Name=="PlaySound"&&m.Parameters.Count==6&&m.Parameters[0].ParameterType.FullName=="System.Int32"),"Sound","SoundReturned");
        foreach(var m in module.GetType("Terraria.Lighting").Methods.Where(m=>m.Name=="AddLight"&&m.IsStatic)){
            var signature=string.Join(",",m.Parameters.Select(p=>p.ParameterType.Name));var hook=signature switch{
                "Int32,Int32,Single,Single,Single"=>"LightI","Int32,Int32,Int32,Single"=>"LightT","Vector2,Single,Single,Single"=>"LightV","Vector2,Vector3"=>"LightV3","Vector2,Int32"=>"LightVT",_=>throw new Exception("unknown AddLight "+signature)};
            Before(m,m.Body.Instructions[0],m.Parameters.Select(p=>Instruction.Create(OpCodes.Ldarg,p)).Concat(new[]{Instruction.Create(OpCodes.Call,Hook(hook))}).ToArray());Widen(m);
        }
        foreach(var m in module.GetTypes().Where(t=>t.FullName.Contains("Terraria.Graphics.Light")).SelectMany(t=>t.Methods).Where(m=>m.Name=="AddLight"&&m.HasBody&&m.Parameters.Count==3&&m.Parameters[0].ParameterType.FullName=="System.Int32"&&m.Parameters[2].ParameterType.Name=="Vector3")){
          Before(m,m.Body.Instructions[0],m.Parameters.Select(p=>Instruction.Create(OpCodes.Ldarg,p)).Concat(new[]{Instruction.Create(OpCodes.Call,Hook("LightEngine"))}).ToArray());Widen(m);
        }
        var legacyMethod=module.GetType("Terraria.Audio.LegacySoundPlayer").Methods.Single(m=>m.Name=="PlaySound");
        Before(legacyMethod,legacyMethod.Body.Instructions[0],Instruction.Create(OpCodes.Call,Hook("BeginLegacy")));
        foreach(var end in legacyMethod.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray())Before(legacyMethod,end,Instruction.Create(OpCodes.Call,Hook("EndLegacy")));
        foreach(var eh in legacyMethod.Body.ExceptionHandlers.Where(h=>h.HandlerType==ExceptionHandlerType.Catch)){
          var prior=eh.HandlerStart;var added=new[]{Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Call,Hook("LegacyException"))};Before(legacyMethod,prior,added);
          // EH boundaries are half-open: retain a shared try-end/catch-start
          // boundary at the inserted observer, never overlap the two regions.
          foreach(var other in legacyMethod.Body.ExceptionHandlers){
            if(other.TryEnd==prior)other.TryEnd=added[0];
            if(other.HandlerEnd==prior)other.HandlerEnd=added[0];
            if(other.FilterStart==prior)other.FilterStart=added[0];
          }
          eh.HandlerStart=added[0];
        }
        Widen(legacyMethod);
        foreach(var m in rng.Methods.Where(m=>m.Name=="Next"&&(m.Parameters.Count==1||m.Parameters.Count==2))){
          Instruction Low()=>m.Parameters.Count==1?Number(0):Instruction.Create(OpCodes.Ldarg,m.Parameters[0]);
          Instruction High()=>Instruction.Create(OpCodes.Ldarg,m.Parameters.Last());
          Before(m,m.Body.Instructions[0],Instruction.Create(OpCodes.Ldarg_0),Low(),High(),Instruction.Create(OpCodes.Call,Hook("BeginRoll")));
          foreach(var end in m.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray())Before(m,end,Instruction.Create(OpCodes.Dup),Instruction.Create(OpCodes.Ldarg_0),Low(),High(),Instruction.Create(OpCodes.Call,Hook("EndRoll")));
          Widen(m);
        }
        foreach(var method in player.Methods.Where(m=>m.HasBody&&new[]{"GrabItems","PickupItem","GetItem","GetItem_VoidVault","GetItem_FillIntoOccupiedSlot","GetItem_FillEmptyInventorySlot","GetItem_FillIntoOccupiedSlot_VoidBag","GetItem_FillEmptyInventorySlot_VoidBag","FillAmmo","Heal","HealEffect","ManaEffect"}.Contains(m.Name)).Concat(module.GetType("Terraria.CombatText").Methods.Where(m=>m.Name=="NewText"))){
          var added=new System.Collections.Generic.List<Instruction>{Instruction.Create(OpCodes.Ldstr,method.DeclaringType.Name+"."+method.Name),Number(method.Parameters.Count),Instruction.Create(OpCodes.Newarr,module.TypeSystem.Object)};
          foreach(var arg in method.Parameters){added.Add(Instruction.Create(OpCodes.Dup));added.Add(Number(arg.Index));added.Add(Instruction.Create(OpCodes.Ldarg,arg));if(arg.ParameterType.IsValueType)added.Add(Instruction.Create(OpCodes.Box,arg.ParameterType));added.Add(Instruction.Create(OpCodes.Stelem_Ref));}added.Add(Instruction.Create(OpCodes.Call,Hook("AuditEnter")));Before(method,method.Body.Instructions[0],added.ToArray());
          foreach(var ret in method.Body.Instructions.Where(i=>i.OpCode==OpCodes.Ret).ToArray()){
            var tail=new System.Collections.Generic.List<Instruction>();if(method.ReturnType.FullName=="System.Void")tail.Add(Instruction.Create(OpCodes.Ldnull));else{tail.Add(Instruction.Create(OpCodes.Dup));if(method.ReturnType.IsValueType)tail.Add(Instruction.Create(OpCodes.Box,method.ReturnType));}tail.Add(Instruction.Create(OpCodes.Call,Hook("AuditExit")));Before(method,ret,tail.ToArray());
          }Widen(method);
        }
        Directory.CreateDirectory(Path.Combine(Path.GetDirectoryName(args[1]),"client-il"));
        foreach(var m in main.Methods.Where(m=>(m.Name.Contains("Dust")||m.Name=="DoUpdateInWorld_Inner"||m.Name=="LoadItem")&&m.HasBody)){
          File.WriteAllLines(Path.Combine(Path.GetDirectoryName(args[1]),"client-il",m.Name+".il"),new[]{m.FullName}.Concat(m.Body.Instructions.Select(i=>i.ToString())));
        }
        using var relogic=ModuleDefinition.ReadModule(Path.Combine(Path.GetDirectoryName(args[0]),"ReLogic.dll"));
        foreach(var t in relogic.GetTypes().Where(t=>t.Name=="AssetRepository"||t.Name=="AssetReaderCollection")){
          File.WriteAllLines(Path.Combine(Path.GetDirectoryName(args[1]),"client-il",t.Name+".metadata"),t.Fields.Select(f=>f.ToString()).Concat(t.Methods.Where(m=>m.HasBody&&(m.IsConstructor||m.Name.Contains("Request")||m.Name.Contains("Transfer"))).SelectMany(m=>new[]{m.FullName}.Concat(m.Body.Instructions.Select(i=>i.ToString())))));
        }
        var legacy=module.GetType("Terraria.Audio.LegacySoundPlayer");
        var layout=new System.Collections.Generic.Dictionary<string,int>();
        int Literal(Instruction prior){
          if(prior.OpCode==OpCodes.Conv_I2||prior.OpCode==OpCodes.Conv_I4)return Literal(prior.Previous);
          if(prior.OpCode==OpCodes.Ldsfld){var field=((FieldReference)prior.Operand).Resolve();if(field.HasConstant)return Convert.ToInt32(field.Constant);var store=field.DeclaringType.Methods.Single(m=>m.IsConstructor&&m.IsStatic).Body.Instructions.Single(i=>i.OpCode==OpCodes.Stsfld&&((FieldReference)i.Operand).Name==field.Name);return Literal(store.Previous);}
          return prior.OpCode.Code switch{Code.Ldc_I4=>Convert.ToInt32(prior.Operand),Code.Ldc_I4_S=>Convert.ToInt32(prior.Operand),Code.Ldc_I4_0=>0,Code.Ldc_I4_1=>1,Code.Ldc_I4_2=>2,Code.Ldc_I4_3=>3,Code.Ldc_I4_4=>4,Code.Ldc_I4_5=>5,Code.Ldc_I4_6=>6,Code.Ldc_I4_7=>7,Code.Ldc_I4_8=>8,_=>throw new Exception("unknown legacy array size "+prior)};
        }
        foreach(var ins in legacy.Methods.Single(m=>m.IsConstructor&&!m.IsStatic).Body.Instructions.Where(i=>i.OpCode==OpCodes.Newarr)){
          int amount=Literal(ins.Previous);
          if(ins.Next.OpCode!=OpCodes.Stfld)throw new Exception("unknown legacy array field");
          layout.Add(((FieldReference)ins.Next.Operand).Name,amount);
        }
        File.WriteAllText(Path.Combine(Path.GetDirectoryName(args[0]),"sound-array-layout.json"),System.Text.Json.JsonSerializer.Serialize(layout));
        using var fna=ModuleDefinition.ReadModule(args[4],new ReaderParameters{AssemblyResolver=resolver});
        var instance=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffectInstance");
        foreach(string prop in new[]{"Volume","Pan","Pitch","State"}){
          var field=new FieldDefinition("probe"+prop,FieldAttributes.Public,prop=="State"?fna.TypeSystem.Int32:fna.TypeSystem.Single);instance.Fields.Add(field);
          foreach(var m in instance.Methods.Where(m=>m.Name=="get_"+prop||m.Name=="set_"+prop)){
            m.Body=new MethodBody(m);var il=m.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));
            if(m.Name.StartsWith("set_")){il.Append(Instruction.Create(OpCodes.Ldarg_1));il.Append(Instruction.Create(OpCodes.Stfld,field));}else il.Append(Instruction.Create(OpCodes.Ldfld,field));il.Append(Instruction.Create(OpCodes.Ret));
          }
        }
        foreach(var m in instance.Methods.Where(m=>new[]{"Play","Stop","Pause","Resume","Dispose"}.Contains(m.Name)&&m.ReturnType.FullName=="System.Void")){
          m.Body=new MethodBody(m);var il=m.Body.GetILProcessor();il.Append(Instruction.Create(OpCodes.Ldarg_0));il.Append(Instruction.Create(OpCodes.Ldc_I4,m.Name=="Play"||m.Name=="Resume"?0:m.Name=="Pause"?1:2));il.Append(Instruction.Create(OpCodes.Stfld,instance.Fields.Single(f=>f.Name=="probeState")));il.Append(Instruction.Create(OpCodes.Ret));
        }
        var create=fna.GetType("Microsoft.Xna.Framework.Audio.SoundEffect").Methods.Single(m=>m.Name=="CreateInstance");create.Body=new MethodBody(create);
        create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ldarg_0));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Call,fna.ImportReference(recording.Methods.Single(m=>m.Name=="AudioCreate"))));create.Body.GetILProcessor().Append(Instruction.Create(OpCodes.Ret));
        // No-GPU window backend fixture: keep the original Game/Main ctor and
        // real SDL dummy/FNAWindow, while omitting GPU-only window attributes.
        var window=fna.GetType("Microsoft.Xna.Framework.SDL3_FNAPlatform").Methods.Single(m=>m.Name=="CreateWindow");
        var prepare=window.Body.Instructions.Single(i=>i.Operand is MethodReference r&&r.Name=="FNA3D_PrepareWindowAttributes");
        prepare.OpCode=OpCodes.Ldc_I4_0;prepare.Operand=null;
        using var fnaOut=new FileStream(args[5],FileMode.CreateNew);fna.Write(fnaOut);
        module.Write(args[1]);
    }
}
