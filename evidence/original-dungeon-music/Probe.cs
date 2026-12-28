using System;
using System.Collections;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;
using Microsoft.Xna.Framework;
using Microsoft.Xna.Framework.Graphics;

public static class Probe
{
    const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Assembly game, relogic;
    static Type main, npc, random, panel;
    static object mainInstance, player;
    static object watchedRandom;
    static Dictionary<string, string> localization;
    static List<int> samples;
    static List<string> sites;
    static List<object> births;
    static List<(string kind, Rectangle rect, bool hovered)> hitboxes;

    public static void RecordButton(bool hovered, Rectangle rect, object button) =>
        hitboxes?.Add((button.GetType().Name, rect, hovered));

    static Type Type(string name) => game.GetType(name, true);
    static FieldInfo Field(Type t, string name)
    {
        for (; t != null; t = t.BaseType)
        {
            var field = t.GetField(name, Members | BindingFlags.DeclaredOnly);
            if (field != null) return field;
        }
        throw new MissingFieldException(name);
    }
    static object Get(object owner, string field) => Field(owner.GetType(), field).GetValue(owner);
    static void Set(object owner, string field, object value) => Field(owner.GetType(), field).SetValue(owner, value);
    static void Set(Type owner, string field, object value) => Field(owner, field).SetValue(null, value);
    static object Get(Type owner, string field) => Field(owner, field).GetValue(null);
    static object New(Type kind, params object[] args) =>
        Activator.CreateInstance(kind, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic, null, args, null);
    static object Call(Type type, object owner, string name, params object[] args)
    {
        try { return type.InvokeMember(name, Members | BindingFlags.InvokeMethod, null, owner, args); }
        catch (TargetInvocationException error) when (error.InnerException != null)
        {
            System.Runtime.ExceptionServices.ExceptionDispatchInfo.Capture(error.InnerException).Throw();
            throw;
        }
    }
    static object Prop(object owner, string name) => owner.GetType().GetProperty(name, Members).GetValue(owner);
    static uint U(float n) => BitConverter.SingleToUInt32Bits(n);
    static uint[] Vec(Vector2 v) => new[] { U(v.X), U(v.Y) };
    static uint[] Vec(object v) => Vec((Vector2)v);
    static Array Npcs => (Array)Get(main, "npc");
    static int[] Protection => (int[])Get(npc, "spawnSlotProtected");
    static object Npc(int slot) => Npcs.GetValue(slot);
    static object Rng(object rng) => new { index = Convert.ToUInt32(Get(rng, "inext")), table = ((int[])Get(rng, "SeedArray")).ToArray() };

    public static void RecordSample(int value, object rng)
    {
        if (!ReferenceEquals(rng, watchedRandom)) return;
        samples.Add(value);
        var methods = new StackTrace().GetFrames().Select(frame => frame.GetMethod())
            .Where(method => method.DeclaringType?.Assembly == game).Take(6);
        sites.Add(string.Join(" → ", methods.Select(method => method.DeclaringType.Name + "." + method.Name)));
    }

    public static void RecordSpawn(int slot, object source, int x, int y, int type, int start)
    {
        if (births == null) return;
        births.Add(new { slot, source = source?.GetType().Name, x, y, type, start, atSamples = samples.Count,
            state = slot < (int)Get(main, "maxNPCs") ? State(slot) : null });
    }

    static object Observe(object rng, Action action)
    {
        watchedRandom = rng;
        samples = new List<int>();
        sites = new List<string>();
        births = new List<object>();
        var before = Rng(rng);
        action();
        var result = new { before, after = Rng(rng), samples, sites, births };
        watchedRandom = null;
        births = null;
        return result;
    }

    static object State(int slot)
    {
        var n = Npc(slot);
        int I(string field) => (int)Get(n, field);
        bool B(string field) => (bool)Get(n, field);
        return new {
            slot, who = I("whoAmI"), type = I("type"), netID = I("netID"), aiStyle = I("aiStyle"),
            active = B("active"), life = I("life"), lifeMax = I("lifeMax"),
            width = I("width"), height = I("height"), target = I("target"), direction = I("direction"),
            directionY = I("directionY"), spriteDirection = I("spriteDirection"),
            position = Vec(Get(n, "position")), velocity = Vec(Get(n, "velocity")),
            rotation = U((float)Get(n, "rotation")), ai = ((float[])Get(n, "ai")).Select(U).ToArray(),
            frameY = ((Rectangle)Get(n, "frame")).Y,
            localAI = ((float[])Get(n, "localAI")).Select(U).ToArray(), timeLeft = I("timeLeft"),
            damage = I("damage"), defense = I("defense"), defDamage = I("defDamage"), defDefense = I("defDefense"),
            knockback = U((float)Get(n, "knockBackResist")), scale = U((float)Get(n, "scale")),
            npcSlots = U((float)Get(n, "npcSlots")), replaceable = B("CanBeReplacedByOtherNPCs"),
            noGravity = B("noGravity"), noTileCollide = B("noTileCollide"), boss = B("boss"),
            friendly = B("friendly"), townNPC = B("townNPC"), wet = B("wet"), netUpdate = B("netUpdate"),
            protect = Protection[slot]
        };
    }

    static object TalkState() => new {
        talk = (int)Prop(player, "talkNPC"), text = (string)Get(main, "npcChatText"),
        releasing = (bool)Get(main, "npcChatRelease"), hover = (bool)Get(main, "HoveringOverAnNPC"),
        noThrow = (int)Get(player, "noThrow"), mouseInterface = (bool)Get(player, "mouseInterface"),
        mouseLeftRelease = (bool)Get(main, "mouseLeftRelease")
    };

    static void Fill(string name, Type kind)
    {
        var array = (Array)Get(main, name);
        for (int i = 0; i < array.Length; ++i) array.SetValue(New(kind), i);
    }

    static object PlaceNpc(int slot, int type, Vector2 position)
    {
        var n = New(npc);
        Call(npc, n, "SetDefaults", type, New(Type("Terraria.NPCSpawnParams")));
        Set(n, "whoAmI", slot);
        Set(n, "position", position);
        Set(n, "active", true);
        Npcs.SetValue(n, slot);
        return n;
    }

    static void MouseFont()
    {
        var fontType = relogic.GetType("ReLogic.Graphics.DynamicSpriteFont", true);
        var font = New(fontType, 0f, 18, 'x');
        var glyphType = Field(fontType, "_defaultCharacterData").FieldType;
        var glyph = RuntimeHelpers.GetUninitializedObject(glyphType);
        foreach (var field in glyphType.GetFields(Members).Where(f => !f.IsStatic))
        {
            if (field.FieldType == typeof(Rectangle)) field.SetValue(glyph, new Rectangle(0, 0, 8, 16));
            if (field.FieldType == typeof(Vector3)) field.SetValue(glyph, new Vector3(0f, 8f, 0f));
        }
        Set(font, "_defaultCharacterData", glyph);
        Set(font, "_spriteCharacters", Array.CreateInstance(glyphType, 0));
        var fieldAsset = Field(Type("Terraria.GameContent.FontAssets"), "MouseText");
        var asset = New(fieldAsset.FieldType, "FixtureMouseText");
        asset.GetType().GetProperty("Value", Members).SetValue(asset, font);
        fieldAsset.SetValue(null, asset);
        Field(Type("Terraria.GameContent.FontAssets"), "ItemStack").SetValue(null, asset);
        var combatAsset = Field(Type("Terraria.GameContent.FontAssets"), "CombatText");
        var fonts = Array.CreateInstance(fieldAsset.FieldType, 2);
        fonts.SetValue(asset, 0);
        fonts.SetValue(asset, 1);
        combatAsset.SetValue(null, fonts);
    }

    static void Textures()
    {
        var assets = Type("Terraria.GameContent.TextureAssets");
        foreach (var (category, id, width, height) in new[] {
            ("Npc", 35, 114, 264), ("Npc", 36, 58, 156), ("Npc", 37, 40, 1176),
            ("Gore", 54, 26, 26), ("Gore", 55, 26, 26), ("Gore", 56, 26, 26), ("Gore", 57, 26, 26),
            ("Gore", 58, 26, 26), ("Gore", 59, 20, 14), ("Gore", 60, 16, 16) })
        {
            var tex = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
            GC.SuppressFinalize(tex);
            Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(tex, width);
            Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(tex, height);
            var entries = (Array)Get(assets, category);
            var asset = New(entries.GetType().GetElementType(), "Fixture/" + category + "_" + id);
            asset.GetType().GetProperty("Value", Members).SetValue(asset, tex);
            var state = asset.GetType().GetProperty("State", Members);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            entries.SetValue(asset, id);
        }
    }

    static void World()
    {
        const int width = 360, height = 290, floor = 151;
        Set(main, "maxTilesX", width);
        Set(main, "maxTilesY", height);
        Set(main, "rightWorld", (float)(width * 16));
        Set(main, "bottomWorld", (float)(height * 16));
        Set(main, "worldSurface", (double)floor);
        Set(main, "rockLayer", 230d);
        Set(main, "dungeonX", 137);
        Set(main, "dungeonY", floor - 1);
        Set(main, "time", 1000d);
        Set(main, "netMode", 0);
        Set(main, "dedServ", false);
        Set(main, "gameMenu", false);
        Set(main, "ignoreErrors", false);
        Set(main, "myPlayer", 0);
        Set(main, "screenPosition", new Vector2(1750, 1820));
        Set(main, "screenWidth", 1120);
        Set(main, "screenHeight", 704);
        ((bool[])Get(main, "tileSolid"))[0] = true;
        var tileType = Type("Terraria.Tile");
        var tiles = Array.CreateInstance(tileType, width, height);
        var active = tileType.GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int x = 0; x < width; ++x)
        for (int y = 0; y < height; ++y)
        {
            var tile = New(tileType);
            if (y >= floor) active.Invoke(tile, new object[] { true });
            tiles.SetValue(tile, x, y);
        }
        Set(main, "tile", tiles);
        Fill("player", Type("Terraria.Player"));
        Fill("projectile", Type("Terraria.Projectile"));
        Fill("item", Type("Terraria.WorldItem"));
        player = ((Array)Get(main, "player")).GetValue(0);
        Set(player, "whoAmI", 0);
        Set(player, "active", true);
        Set(player, "tileRangeX", 5);
        Set(player, "tileRangeY", 3);
        Set(main, "BestiaryTracker", New(Type("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
        Set(main, "ShopHelper", New(Type("Terraria.GameContent.ShopHelper")));
        Call(Type("Terraria.ID.ContentSamples"), null, "Initialize");
        var lang = Type("Terraria.Localization.LanguageManager");
        Call(lang, Get(lang, "Instance"), "SetLanguage", 1);
        Call(Type("Terraria.Lang"), null, "InitializeLegacyLocalization");
        localization = Enumerable.Range(82, 11).Select(id => "LegacyDialog." + id)
            .Concat(new[] { "LegacyInterface.50", "LegacyInterface.52", "NPCName.SkeletronHead" })
            .ToDictionary(key => key, key => (string)Prop(
                Call(Type("Terraria.Localization.Language"), null, "GetText", key), "Value"));
        MouseFont();
        Textures();
        Call(Type("Terraria.GameContent.NPCInteractions"), null, "Initialize");
    }

    static object[] Buttons(object ui)
    {
        Call(panel, ui, "PrepareInteractions");
        return ((IEnumerable)Get(ui, "_interactions")).Cast<object>().Select(button => (object)new {
            kind = button.GetType().Name, text = (string)Call(button.GetType(), button, "GetText") }).ToArray();
    }

    static object RunCase(string label, int seed, bool day, int maxLife, int maxLifeWithBuffs, int hp, int defense,
        int oldSlot, int[] blocked, int[] protectedSlots, bool evening = false, bool pointerOutside = false, bool holdLeft = false,
        int rounds = 0, int dawn = -1, int playerDeath = -1, int farAway = -1)
    {
        Fill("npc", npc);
        Fill("dust", Type("Terraria.Dust"));
        Fill("gore", Type("Terraria.Gore"));
        Array.Clear(Protection, 0, Protection.Length);
        foreach (int i in blocked) PlaceNpc(i, 1, new Vector2(2800, 2300));
        foreach (int i in protectedSlots) Protection[i] = 2;
        var old = PlaceNpc(oldSlot, 37, new Vector2(2192.75f, 2376.5f));
        var size = new Point((int)Get(old, "width"), (int)Get(old, "height"));
        Set(old, "homeTileX", 137);
        Set(old, "homeTileY", 150);
        Set(old, "frame", new Rectangle(0, 0, 40, 56));
        var px = label == "left-of-old" ? 2150.5f : 2230.25f;
        Set(player, "position", new Vector2(px, 2372.5f));
        Set(player, "statLifeMax", maxLife);
        Set(player, "statLifeMax2", maxLifeWithBuffs);
        Set(player, "statLife", hp);
        Set(player, "statDefense", defense);
        Set(player, "dead", false);
        Set(player, "mouseInterface", false);
        Set(player, "tileInteractionHappened", false);
        Call(player.GetType(), player, "SetTalkNPC", -1);
        Set(main, "npcChatText", "");
        Set(main, "dayTime", day);
        Set(main, "mouseRight", true);
        Set(main, "npcChatRelease", true);
        Set(main, "mouseText", true);
        Set(main, "HoveringOverAnNPC", false);
        Set(main, "mouseLeft", false);
        Set(main, "mouseLeftRelease", true);
        var baseRng = New(random, seed);
        var npcRng = New(random, seed + 203);
        var streams = (IDictionary)Activator.CreateInstance(Field(main, "_rngs").FieldType);
        streams["UpdateNPCs"] = npcRng;
        Set(main, "_rngs", streams);
        Set(main, "rand", baseRng);
        var ui = New(panel);
        var oldBefore = State(oldSlot);
        var mouse = new Point(2192 + size.X / 2, 2376 + size.Y / 2);
        var looked = Observe(baseRng, () => Call(main, mainInstance, "HoverOverNPCs", new Rectangle(mouse.X, mouse.Y, 1, 1)));
        var chat = TalkState();
        var firstButtons = Buttons(ui);
        if (evening) Set(main, "dayTime", false);
        object[] buttons = null;
        var menu = Observe(baseRng, () => { buttons = Buttons(ui); });
        var panelArea = new Rectangle(300, 200, 420, 110);
        Set(main, "mouseX", 950);
        Set(main, "mouseY", 0);
        hitboxes = new List<(string, Rectangle, bool)>();
        Call(panel, ui, "DrawButtons", panelArea, Color.White);
        var curseBox = hitboxes.Find(box => box.kind == "OldManCurse").rect;
        var measured = hitboxes.Select(box => new { box.kind, x = box.rect.X, y = box.rect.Y,
            width = box.rect.Width, height = box.rect.Height }).ToArray();
        Set(main, "mouseLeft", !day || evening);
        if (!pointerOutside && curseBox.Width > 0)
        {
            Set(main, "mouseX", curseBox.X + curseBox.Width / 2);
            Set(main, "mouseY", curseBox.Y + curseBox.Height / 2);
        }
        if (holdLeft) Set(main, "mouseLeftRelease", false);
        hitboxes.Clear();
        var click = Observe(baseRng, () => Call(panel, ui, "DrawButtons", panelArea, Color.White));
        var hit = hitboxes.Where(box => box.hovered).Select(box => box.kind).ToArray();
        hitboxes = null;
        var afterClick = Enumerable.Range(0, (int)Get(main, "maxNPCs"))
            .Where(slot => (bool)Get(Npc(slot), "active") && (int)Get(Npc(slot), "type") != 1)
            .Select(State).ToArray();
        var afterUi = TalkState();
        var stage = new List<object>();
        if (afterClick.Length > 1)
        {
            using ((IDisposable)Call(main, null, "SwapRandom", "UpdateNPCs"))
            {
                for (int slot = 0; slot < (int)Get(main, "maxNPCs"); ++slot)
                {
                    var current = Npc(slot);
                    int type = (int)Get(current, "type");
                    if (!(bool)Get(current, "active") || (type != 35 && type != 36 && type != 37)) continue;
                    int currentSlot = slot;
                    var before = State(slot);
                    var movement = Observe(npcRng, () => Call(npc, current, "UpdateNPC", currentSlot));
                    var after = State(slot);
                    var encounter = Enumerable.Range(0, (int)Get(main, "maxNPCs"))
                        .Where(i => (bool)Get(Npc(i), "active") && (int)Get(Npc(i), "type") == 36).Select(State).ToArray();
                    stage.Add(new { slot, type, before, movement, after, encounter });
                }
            }
        }
        if (!ReferenceEquals(Get(main, "rand"), baseRng)) throw new Exception("NPC phase did not restore the draw RNG");
        var fight = new List<object>();
        var dust = (Array)Get(main, "dust");
        var gore = (Array)Get(main, "gore");
        var tracked = Enumerable.Range(0, (int)Get(main, "maxNPCs"))
            .Where(i => ((int)Get(Npc(i), "type") is 35 or 36)).ToArray();
        for (int frame = 2; frame <= rounds; ++frame)
        {
            var position = new Vector2((farAway > 0 && frame >= farAway ? 4580.125f : px + ((frame / 3) % 260 - 130) * 0.4375f),
                frame % 97 < 42 ? 2354.75f : 2372.5f);
            Set(player, "position", position);
            bool dead = playerDeath > 0 && frame >= playerDeath;
            bool daytime = dawn > 0 && frame >= dawn;
            Set(player, "dead", dead);
            Set(main, "dayTime", daytime);
            // Leave Dust.NewDust enabled, with normal local visibility and a fresh free pool for each NPC phase.
            for (int i = 0; i < dust.Length; ++i) Set(dust.GetValue(i), "active", false);
            for (int i = 0; i < gore.Length; ++i) Set(gore.GetValue(i), "active", false);
            Call(npc, null, "UpdateProtectedSpawnSlots");
            using ((IDisposable)Call(main, null, "SwapRandom", "UpdateNPCs"))
            {
                var movement = Observe(npcRng, () => {
                    foreach (int slot in tracked)
                        if ((bool)Get(Npc(slot), "active")) Call(npc, Npc(slot), "UpdateNPC", slot);
                });
                var effects = (frame == 2 || (farAway > 0 && frame == 129)) ? new {
                    dust = dust.Cast<object>().Where(d => (bool)Get(d, "active"))
                        .Select(d => new { type = Get(d, "type"), position = Vec(Get(d, "position")),
                            velocity = Vec(Get(d, "velocity")), scale = U((float)Get(d, "scale")),
                            noGravity = Get(d, "noGravity") }).ToArray(),
                    gore = gore.Cast<object>().Where(g => (bool)Get(g, "active"))
                        .Select(g => new { type = Get(g, "type"), position = Vec(Get(g, "position")),
                            velocity = Vec(Get(g, "velocity")) }).ToArray()
                } : null;
                fight.Add(new { frame, position = Vec(position), dead, daytime, movement, parts = tracked.Select(State).ToArray(), effects });
            }
        }
        return new {
            label, seed, npcSeed = seed + 203, day, evening, maxLife, maxLifeWithBuffs, hp, defense,
            mouse = new [] { mouse.X, mouse.Y }, px = U(px), py = U(2372.5f), oldSlot, blocked, protectedSlots,
            pointerOutside, holdLeft, oldBefore, looked, chat, firstButtons, menu, buttons, measured, hit, click, afterClick, afterUi, stage, fight
        };
    }

    public static void Main(string[] args)
    {
        var dir = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (context, asm) =>
        {
            var path = Path.Combine(dir, asm.Name + ".dll");
            return File.Exists(path) ? context.LoadFromAssemblyPath(path) : null;
        };
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir, "Terraria.exe"));
        relogic = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(dir, "ReLogic.dll"));
        Run(args);
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] args)
    {
        Set(Type("Terraria.Program"), "SavePath", Path.Combine(AppContext.BaseDirectory, "save"));
        main = Type("Terraria.Main");
        npc = Type("Terraria.NPC");
        random = Type("Terraria.Utilities.UnifiedRandom");
        panel = Type("Terraria.GameContent.UI.NPCChatPanel");
        mainInstance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        Set(main, "instance", mainInstance);
        Set(main, "rand", New(random, 1212));
        Call(main, null, "Initialize_TileAndNPCData1");
        World();
        if (args.Length > 2 && args[2] == "guardian")
        {
            CaptureGuardian(args[0], args[1]);
            return;
        }
        if (args.Length > 2 && args[2] == "mechanic")
        {
            CaptureMechanic(args[0], args[1], args[3]);
            return;
        }
        if (args.Length > 2 && args[2] == "dungeon-music") { CaptureDungeonMusic(args[0], args[1]); return; }
        if (args.Length > 2 && args[2] == "boss-ui")
        {
            CaptureBossUi(args[0], args[1]);
            return;
        }
        if (args.Length > 2 && args[2] == "loot")
        {
            CaptureLoot(args[0], args[1]);
            return;
        }
        var none = Array.Empty<int>();
        object Case(string label, int seed, bool day, int life, int effective, int hp, int defense, bool evening = false,
            bool outside = false, int old = 0, int[] blocked = null, int[] protect = null, bool hold = false)
            => RunCase(label, seed, day, life, effective, hp, defense, old, blocked ?? none, protect ?? none, evening, outside, hold);
        var scenarios = args.Length > 2 && args[2] == "fight" ? new [] {
            RunCase("night-continuing", 42, false, 100, 100, 100, 0, 0, none, none, rounds: 1530),
            RunCase("dawn", 123, false, 100, 100, 100, 0, 5, none, none, rounds: 210, dawn: 80),
            RunCase("dead", 123, false, 100, 100, 100, 0, 5, none, none, rounds: 210, playerDeath: 80),
            RunCase("far", 123, false, 100, 100, 100, 0, 5, none, none, rounds: 210, farAway: 80),
        } : new [] {
            Case("day", 42, true, 100, 100, 100, 0),
            Case("night-fresh", 42, false, 100, 100, 100, 0),
            Case("night-life-299", 17, false, 299, 400, 30, 10),
            Case("night-defense-9", 1, false, 300, 300, 30, 9),
            Case("night-exact-threshold", 0, false, 300, 300, 1, 10),
            Case("day-to-night", 11, true, 100, 100, 100, 0, evening: true),
            Case("night-pointer-outside", 3, false, 300, 300, 300, 10, outside: true),
            Case("night-already-held", 2, false, 300, 300, 300, 10, hold: true),
            Case("head-slot-zero", 19, false, 100, 100, 100, 0, old: 5),
            Case("left-of-old", 123, false, 400, 400, 400, 11, old: 5, blocked: new[] { 0, 2 }, protect: new[] { 1, 4 }),
        };
        using var stream = new FileStream(args[0], FileMode.CreateNew);
        var slotDefaults = new[] { 1, 22, 35, 36, 37, 46, 74, 297, 303, 358, 359, 361, 362, 363, 46, 316 }
            .Distinct().Select(type => StateForDefaults(type)).ToArray();
        JsonSerializer.Serialize(stream, new { desktopSha256 = args[1], localization, scenarios, slotDefaults });
    }

    static void CaptureMechanic(string path, string hash, string sizesPath)
    {
        var cases = new List<object>();
        var entries = (Array)Get(Type("Terraria.GameContent.TextureAssets"), "Npc");
        var repoType = relogic.GetType("ReLogic.Content.AssetRepository", true);
        var repo = RuntimeHelpers.GetUninitializedObject(repoType);
        var assets = (IDictionary)Activator.CreateInstance(Field(repoType, "_assets").FieldType);
        Set(repo, "_requestLock", new object());
        Set(repo, "_assets", assets);
        Set(main, "Assets", repo);
        var sizes = JsonSerializer.Deserialize<Dictionary<string, int[]>>(File.ReadAllText(sizesPath));
        var pathHelper = relogic.GetType("ReLogic.Content.AssetPathHelper", true);
        foreach (var entry in sizes.Where(kv => kv.Key.StartsWith("Images/TownNPCs/") || kv.Key.StartsWith("Images/NPC_")))
        {
            var clean = (string)Call(pathHelper, null, "CleanPath", entry.Key);
            var asset = New(entries.GetType().GetElementType(), clean);
            asset.GetType().GetProperty("Value", Members).SetValue(asset, FakeTexture(entry.Value[0], entry.Value[1]));
            var state = asset.GetType().GetProperty("State", Members);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            assets[clean] = asset;
        }
        foreach (var (type, width, height) in new[] { (123, 42, 34), (124, 40, 1334) })
        {
            var asset = New(entries.GetType().GetElementType(), "Fixture NPC " + type);
            asset.GetType().GetProperty("Value", Members).SetValue(asset, FakeTexture(width, height));
            var state = asset.GetType().GetProperty("State", Members);
            state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
            entries.SetValue(asset, type);
        }
        var frameCounts = (int[])Get(main, "npcFrameCount");
        var npcType = Type("Terraria.NPC");
        Set(npc, "downedBoss3", true);
        Set(main, "dayTime", true);
        const int slot = 9;
        foreach (var (label, seed, distance, held, hp, speed, beforeFrames) in new[] {
            ("rescue", 0, 38, false, 250, 0f, 3), ("hurt", 41, -34, false, 73, -1.75f, 2),
            ("outside", 19, 800, false, 250, 0f, 1), ("held", 71, 38, true, 250, 0f, 1),
            ("falling", 79, 38, true, 250, 2f, 18), ("rescue-air", 533, 38, false, 111, 0.75f, 2),
            ("retreat", 112, 3700, false, 250, 0f, 85),
            ("another-name", 8192, 41, false, 250, 0f, 2) })
        {
            Fill("npc", npc);
            Fill("dust", Type("Terraria.Dust"));
            Fill("gore", Type("Terraria.Gore"));
            Array.Clear(Protection);
            Set(npc, "savedMech", false);
            Set(player, "dead", false);
            Set(player, "mouseInterface", false);
            Set(player, "tileInteractionHappened", false);
            Set(main, "mouseText", true);
            Set(main, "HoveringOverAnNPC", false);
            Set(main, "npcChatText", "");
            Call(player.GetType(), player, "SetTalkNPC", -1);
            var pos = new Vector2(2192.75f, label is "falling" or "rescue-air" ? 2334.5f : 2416 - 30);
            var playerPos = new Vector2(2192.25f + distance, 2358.5f);
            Set(player, "position", playerPos);
            var rng = New(random, seed);
            Set(main, "rand", rng);
            object bound = null;
            var spawn = Observe(rng, () => {
                var source = New(Type("Terraria.DataStructures.EntitySource_SpawnNPC"));
                Call(npc, null, "NewNPC", source, 2200, 2416, 123, slot, 0f, 0f, 0f, 0f, 255);
                bound = Npc(slot);
            });
            Set(bound, "position", pos);
            Set(bound, "life", hp);
            Set(bound, "velocity", new Vector2(speed, 0));
            Set(bound, "frame", new Rectangle(0, 0, 42, 34));
            if (label == "retreat") Set(bound, "timeLeft", 28);
            var initial = State(slot);
            var frames = new List<object>();
            object Frame() {
                Set(player, "nearbyActiveNPCs", 0f);
                var trace = Observe(rng, () => Call(npcType, bound, "UpdateNPC", slot));
                return new { trace, state = State(slot), homeless = Get(bound, "homeless"),
                    name = Prop(bound, "GivenName"), home = new[] { Get(bound, "homeTileX"), Get(bound, "homeTileY") },
                    nearby = U((float)Get(player, "nearbyActiveNPCs")), saved = Get(npc, "savedMech") };
            }
            // Synthetic tile floor and the real single-player mouse hover, GetChat and NPC update.
            for (int i = 0; i < beforeFrames; ++i) {
                if (!(bool)Get(bound, "active")) break;
                frames.Add(Frame());
            }
            var ui = New(panel);
            var npos = (Vector2)Get(bound, "position");
            var mouse = new Rectangle((int)npos.X + 7, (int)npos.Y + 20, 1, 1);
            Set(main, "mouseRight", true);
            Set(main, "npcChatRelease", !held);
            var baseRng = New(random, seed + 201);
            Set(main, "rand", baseRng);
            var hover = Observe(baseRng, () => Call(main, mainInstance, "HoverOverNPCs", mouse));
            var chat = TalkState();
            var chatButtons = Buttons(ui);
            Set(main, "rand", rng);
            var after = Frame();
            var transformedButtons = Buttons(ui);
            cases.Add(new { label, seed, spawn, initial, frames, mouse = new[] { mouse.X, mouse.Y },
                playerPosition = Vec(playerPos), held, hover, chat, chatButtons, after, transformedButtons,
                talkAfter = TalkState() });
        }
        var lang = Type("Terraria.Localization.LanguageManager");
        var manager = Get(lang, "Instance");
        var nameKeys = ((IDictionary)Get(manager, "_categoryGroupedKeys"))["MechanicNames"] as IEnumerable;
        var names = nameKeys.Cast<string>().Select(key =>
            (string)Prop(Call(lang, manager, "GetText", "MechanicNames." + key), "Value")).ToArray();
        var extraFrames = (int[])Get(Type("Terraria.ID.NPCID+Sets"), "ExtraFramesCount");
        var spawnerType = game.GetType("Terraria.Spawner") ?? game.GetTypes().Single(t => t.Name == "Spawner");
        var selections = new List<object>();
        foreach (var (label, defeated, saved, y, duplicate) in new[] {
            ("eligible", true, false, 180, false), ("saved", true, true, 180, false),
            ("shallow", true, false, 160, false), ("duplicate", true, false, 180, true),
            ("before-boss", false, false, 180, false) })
        {
            for (int seed = 0; seed < 24; ++seed)
            {
                Fill("npc", npc);
                Array.Clear(Protection);
                Set(npc, "downedBoss3", defeated);
                Set(npc, "savedMech", saved);
                if (duplicate) PlaceNpc(19, 123, new Vector2(3100f, 2800f));
                var spawner = New(spawnerType);
                Set(spawner, "ZoneDungeon", true);
                var rng = New(random, seed);
                Set(main, "rand", rng);
                var selected = Observe(rng, () => Call(spawnerType, spawner, "SpawnAnNPC", 137, y, 41, 0, false, 0));
                selections.Add(new { label, defeated, saved, y, duplicate, seed, selected });
            }
        }
        using var file = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(file, new { desktopSha256 = hash, frame123 = frameCounts[123], frame124 = frameCounts[124],
            extra124 = extraFrames[124], names, cases, selections });
    }

    static void CaptureGuardian(string path, string hash)
    {
        const int width = 880, height = 720, floor = 383;
        Set(main, "maxTilesX", width);
        Set(main, "maxTilesY", height);
        Set(main, "rightWorld", (float)(16 * width));
        Set(main, "bottomWorld", (float)(16 * height));
        Set(main, "worldSurface", 230d);
        Set(main, "rockLayer", 410d);
        Set(main, "dayTime", true);
        Set(main, "dungeonX", 440);
        Set(main, "dungeonY", 225);
        Set(main, "screenPosition", new Vector2(6480, 5420));
        Set(main, "screenWidth", 1120);
        Set(main, "screenHeight", 704);
        Set(player, "statLifeMax", 100);
        Set(player, "statLifeMax2", 100);
        Set(player, "statLife", 100);
        Set(player, "position", new Vector2(7030.25f, 5935.5f));
        Set(player, "nearbyActiveNPCs", 0f);
        var tileType = Type("Terraria.Tile");
        var tiles = Array.CreateInstance(tileType, width, height);
        var active = tileType.GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        var brick = New(tileType);
        Set(brick, "type", (ushort)41);
        Set(brick, "wall", (ushort)7);
        active.Invoke(brick, new object[] { true });
        var air = New(tileType);
        Set(air, "wall", (ushort)7);
        for (int x = 0; x < width; ++x)
            for (int y = 0; y < height; ++y) tiles.SetValue(y >= floor ? brick : air, x, y);
        Set(main, "tile", tiles);
        ((bool[])Get(main, "tileSolid"))[41] = true;
        ((bool[])Get(main, "tileDungeon"))[41] = true;
        Fill("npc", npc);
        Fill("dust", Type("Terraria.Dust"));
        Fill("gore", Type("Terraria.Gore"));
        var textures = (Array)Get(Type("Terraria.GameContent.TextureAssets"), "Npc");
        var guardianTexture = New(textures.GetType().GetElementType(), "NPC_68");
        guardianTexture.GetType().GetProperty("Value", Members).SetValue(guardianTexture, FakeTexture(80, 102));
        guardianTexture.GetType().GetProperty("State", Members).SetValue(guardianTexture,
            Enum.Parse(guardianTexture.GetType().GetProperty("State", Members).PropertyType, "Loaded"));
        textures.SetValue(guardianTexture, 68);
        var skeletonType = game.GetTypes().Single(t => t.Name == "Spawner");
        Call(player.GetType(), player, "set_ZoneDungeon", true);
        var cases = new List<object>();
        foreach (var (label, seed, day, downed, maxFrames) in new[] {
            ("day", 0, true, false, 96), ("night", 41, false, false, 96),
            ("defeated", 41, false, true, 268) })
        {
            Fill("npc", npc);
            Array.Clear(Protection, 0, Protection.Length);
            Set(main, "dayTime", day);
            Set(npc, "downedBoss3", downed);
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var phases = new List<object>();
            for (int frame = 0; frame < maxFrames; ++frame)
            {
                phases.Add(Observe(rng, () => Call(skeletonType, New(skeletonType), "SpawnNPC")));
                if (Npcs.Cast<object>().Any(n => (bool)Get(n, "active"))) break;
            }
            cases.Add(new { label, seed, day, downed, phases });
        }
        var updateCases = new List<object>();
        foreach (var (label, day, transition, numFrames) in new[] {
            ("day", true, "none", 120), ("night", false, "none", 120),
            ("far", false, "far", 140), ("dead", true, "dead", 140) })
        {
            Fill("npc", npc);
            Set(player, "dead", false);
            Set(npc, "downedBoss3", false);
            Set(main, "dayTime", day);
            const int slot = 10;
            var guard = PlaceNpc(slot, 68, new Vector2(6320.5f, 6142.25f));
            var defaults = State(slot);
            var slots = U((float)Get(guard, "npcSlots"));
            var rng = New(random, 70);
            Set(main, "rand", rng);
            var steps = new List<object>();
            for (int frame = 0; frame < numFrames; ++frame)
            {
                var pt = new Vector2(7030.25f + frame * 0.75f, 5935.5f - (frame % 70) * 0.25f);
                if (transition == "far" && frame > 25) pt.X += 3400;
                bool dead = transition == "dead" && frame > 26;
                Set(player, "position", pt);
                Set(player, "dead", dead);
                Set(player, "nearbyActiveNPCs", 0f);
                var update = Observe(rng, () => {
                    if ((bool)Get(guard, "active")) Call(npc, guard, "UpdateNPC", slot);
                });
                steps.Add(new { position = Vec(pt), dead, update, state = State(slot),
                    nearby = U((float)Get(player, "nearbyActiveNPCs")) });
            }
            updateCases.Add(new { label, day, defaults, slots, steps });
        }
        var rules = "Terraria.GameContent.ItemDropRules.";
        var database = New(Type(rules + "ItemDropDatabase"));
        Set(main, "ItemDropsDB", database);
        Set(main, "ItemDropSolver", New(Type(rules + "ItemDropResolver"), database));
        Call(database.GetType(), database, "Populate");
        Set(main, "bloodMoon", false);
        Set(player, "dead", false);
        Set(player, "position", new Vector2(7030.25f, 5935.5f));
        Set(player, "statManaMax2", 20);
        Set(player, "statMana", 20);
        var loot = new List<object>();
        for (int seed = 0; seed < 28; ++seed)
        {
            Fill("item", Type("Terraria.WorldItem"));
            var guard = PlaceNpc(10, 68, new Vector2(6320.5f, 6142.25f));
            var value = (float)Get(guard, "value");
            Set(guard, "life", 0);
            bool needsLife = seed % 3 == 1;
            bool needsMana = seed % 3 == 2;
            Set(player, "statLife", needsLife ? 80 : 100);
            Set(player, "statMana", needsMana ? 10 : 20);
            Set(npc, "downedBoss3", false);
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var trace = Observe(rng, () => Call(npc, guard, "NPCLoot"));
            var drops = ((Array)Get(main, "item")).Cast<object>().Where(item => (bool)Prop(item, "active"))
                .Select(item => new { type = (int)Prop(item, "type"), count = (int)Prop(item, "stack"),
                    prefix = Convert.ToInt32(Prop(item, "prefix")), position = Vec(Get(item, "position")),
                    velocity = Vec(Get(item, "velocity")) }).ToArray();
            loot.Add(new { seed, value, needsLife, needsMana, trace, drops,
                downed = (bool)Get(npc, "downedBoss3") });
        }
        using var file = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(file, new { desktopSha256 = hash, cases, updateCases, loot });
    }

    static Texture2D fakeBar;
    static List<object> barSprites, barText;

    static Texture2D FakeTexture(int width, int height)
    {
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, width);
        Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, height);
        return texture;
    }

    public static Texture2D BarTexture() => fakeBar;

    public static void RecordBarScaled(object batch, Texture2D texture, Vector2 position,
        Rectangle? source, Color color, float rotation, Vector2 origin, Vector2 scale,
        SpriteEffects effect, float depth)
    {
        barSprites.Add(new {
            texture = ReferenceEquals(texture, fakeBar) ? "bar" : "head", position = Vec(position),
            source = new[] { source.Value.X, source.Value.Y, source.Value.Width, source.Value.Height },
            color = color.PackedValue, rotation = U(rotation), origin = Vec(origin), scale = Vec(scale),
            effect = (int)effect, depth = U(depth)
        });
    }

    public static void RecordBarSprite(object batch, Texture2D texture, Vector2 position,
        Rectangle? source, Color color, float rotation, Vector2 origin, float scale, SpriteEffects effect,
        float depth) => RecordBarScaled(batch, texture, position, source, color, rotation, origin, new Vector2(scale), effect, depth);

    public static void RecordBarText(object batch, object font, string text, Vector2 position, Color color,
        float rotation, Vector2 origin, float scale, SpriteEffects effect, float depth,
        Vector2[] offsets, Color[] colors) =>
        barText.Add(new { text, position = Vec(position), origin = Vec(origin),
            color = color.PackedValue, scale = U(scale) });

    public static void ReportMusicError(Exception error) => Console.Error.WriteLine(error);

    public class RecordingTrack : DispatchProxy
    {
        public bool Playing;
        public float Gain;
        public int Starts, Stops;
        protected override object Invoke(MethodInfo method, object[] args)
        {
            switch (method.Name)
            {
                case "get_IsPlaying": return Playing;
                case "get_IsStopped": return !Playing;
                case "get_IsPaused": return false;
                case "Play": Playing = true; Starts++; break;
                case "Stop": Playing = false; Stops++; break;
                case "SetVariable":
                    if ((string)args[0] != "Volume") throw new Exception("Unexpected track variable");
                    Gain = (float)args[1];
                    break;
                case "Resume": case "Reuse": case "Update": break;
                default: throw new Exception("Unexpected track method " + method.Name);
            }
            return null;
        }
    }

    static void CaptureDungeonMusic(string path, string hash)
    {
        Fill("npc", npc);
        Set(main, "maxTilesY", 420);
        Set(main, "showSplash", false);
        Set(main, "dayTime", false);
        Set(main, "musicVolume", 1f);
        Set(mainInstance, "_musicLoaded", true);
        Set(Type("Terraria.Audio.SoundEngine"), "<IsAudioSupported>k__BackingField", true);
        var metrics = Call(main, null, "get_SceneMetrics");
        Set(metrics, "<ActiveMusicBox>k__BackingField", -1);
        var legacy = Type("Terraria.Audio.LegacyAudioSystem");
        var backend = RuntimeHelpers.GetUninitializedObject(legacy);
        var trackType = Type("Terraria.Audio.IAudioTrack");
        var count = (int)Get(main, "maxMusic");
        var tracks = Array.CreateInstance(trackType, count);
        var dungeon = (RecordingTrack)DispatchProxy.Create(trackType, typeof(RecordingTrack));
        var boss = (RecordingTrack)DispatchProxy.Create(trackType, typeof(RecordingTrack));
        tracks.SetValue(dungeon, 23);
        tracks.SetValue(boss, 104);
        Set(backend, "AudioTracks", tracks);
        Set(backend, "TrackLoopCounts", new int[count]);
        Set(backend, "PlayCallbacks", Array.CreateInstance(Type("Terraria.Audio.AudioTrackPlayCallback"), count));
        Set(main, "audioSystem", backend);
        var fade = (float[])Get(main, "musicFade");
        var choice = new List<object>();
        foreach (var depth in new [] { 65, 94, 95, 96, 152, 219, 220, 221, 245 })
        foreach (var z in new [] { false, true })
        foreach (var defeated in new [] { false, true })
        foreach (var (type, x, active) in new [] { (68, 2190f, true), (35, 2190f, false), (35, 2190f, true),
            (36, 2190f, true), (35, 7915f, true) })
        {
            var center = new Vector2(2200, depth * 16f);
            Set(metrics, "<Center>k__BackingField", center);
            Set(metrics, "ZoneDungeon", z);
            Set(npc, "downedBoss3", defeated);
            Set(main, "screenPosition", center - new Vector2(560, 352));
            Set(PlaceNpc(10, type, new Vector2(x, center.Y)), "active", active);
            Call(main, mainInstance, "UpdateAudio_DecideOnNewMusic");
            choice.Add(new { depth, z, defeated, width = 360, height = 420, surface = 151,
                type, x = U(x), active, music = (int)Get(main, "newMusic") });
        }

        Set(metrics, "ZoneDungeon", true);
        Set(metrics, "<Center>k__BackingField", new Vector2(2200, 2600));
        Set(main, "screenPosition", new Vector2(1640, 2248));
        var head = PlaceNpc(10, 35, new Vector2(2200, 2600));
        var frames = new List<object>();
        object Read(int cue, RecordingTrack track) =>
            new { fade = U(fade[cue]), gain = U(track.Gain), track.Playing, track.Starts, track.Stops };
        foreach (var (active, ticks) in new [] { (false, 230), (true, 18), (false, 42),
            (true, 280), (false, 30), (true, 70), (false, 300), (true, 300) })
        {
            Set(head, "active", active);
            for (int i = 0; i < ticks; ++i)
            {
                Call(main, mainInstance, "UpdateAudio");
                if ((int)Get(main, "musicError") != 0)
                    throw new Exception(File.Exists("musicerror.log") ? File.ReadAllText("musicerror.log") : "native audio error");
                frames.Add(new { music = (int)Get(main, "curMusic"), dungeon = Read(23, dungeon), boss = Read(104, boss) });
            }
        }
        using var output = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = hash, choice, frames });
    }

    static void CaptureBossUi(string path, string hash)
    {
        var namespaceName = "Terraria.GameContent.UI.BigProgressBar.";
        var system = Type(namespaceName + "BigProgressBarSystem");
        fakeBar = FakeTexture(516, 348);
        Fill("npc", npc);
        var head = PlaceNpc(10, 35, new Vector2(2254.75f, 2257.25f));
        var headIndex = (int)Call(npc, head, "GetBossHeadTextureIndex");
        var tex = Type("Terraria.GameContent.TextureAssets");
        var entries = (Array)Get(tex, "NpcHeadBoss");
        var asset = New(entries.GetType().GetElementType(), "NPC_Head_Boss_" + headIndex);
        var headSize = headIndex switch { 19 => new Point(26, 30),
            _ => throw new Exception($"Check original NPC_Head_Boss_{headIndex}.xnb dimensions") };
        asset.GetType().GetProperty("Value", Members).SetValue(asset, FakeTexture(headSize.X, headSize.Y));
        asset.GetType().GetProperty("State", Members).SetValue(asset,
            Enum.Parse(asset.GetType().GetProperty("State", Members).PropertyType, "Loaded"));
        entries.SetValue(asset, headIndex);
        var styles = new List<object>();
        foreach (var (width, height) in new [] { (1120, 704), (800, 600), (1365, 767), (1920, 1080) })
        foreach (var life in new [] { 0, 1, 19, 20, 22, 159, 2025, 2199, 2200, 2201, 4399, 4400 })
        foreach (var showText in new [] { false, true })
        {
            Set(main, "screenWidth", width);
            Set(main, "screenHeight", height);
            Set(system, "ShowText", showText);
            Set(head, "life", life);
            Set(player, "position", new Vector2(2200, 2300));
            var bar = New(system);
            Call(system, bar, "Update");
            barSprites = new List<object>();
            barText = new List<object>();
            Call(system, bar, "Draw", new object[] { null });
            styles.Add(new { width, height, life, showText, sprites = barSprites, text = barText });
        }
        var tracking = new List<object>();
        void Case(string label, params (int slot, int type, float x, bool active)[][] stages)
        {
            var bar = New(system);
            var steps = new List<object>();
            foreach (var stage in stages)
            {
                for (int slot = 0; slot < 200; ++slot) Set(Npc(slot), "active", false);
                foreach (var (slot, type, x, active) in stage)
                    Set(PlaceNpc(slot, type, new Vector2(x, 2250)), "active", active);
                Call(system, bar, "Update");
                var current = Get(bar, "_currentBar");
                var track = current == null ? -1 : (int)Get(Get(bar, "_info"), "npcIndexToAimAt");
                steps.Add(new { parts = stage.Select(p => new { p.slot, p.type, x = U(p.x), p.active }), track });
            }
            tracking.Add(new { label, steps });
        }
        Set(main, "screenWidth", 1120);
        Set(main, "screenHeight", 704);
        Case("hands-only", new[] { (10, 36, 2200f, true) });
        Case("closer-wins", new[] { (1, 35, 2500f, true), (4, 35, 2220f, true), (8, 36, 2210f, true) });
        Case("sticky-then-drop", new[] { (9, 35, 2400f, true) },
            new[] { (9, 35, 12000f, true), (2, 35, 2220f, true) },
            new[] { (2, 35, 2220f, true) }, new[] { (2, 35, 2220f, true) });
        Case("left-edge", new[] { (1, 35, -3330f, true) }, new[] { (1, 35, -3329f, true) });
        Case("right-edge", new[] { (1, 35, 7870f, true) }, new[] { (1, 35, 7869f, true) });
        var music = new List<object>();
        Set(main, "musicVolume", 1f);
        Set(main, "showSplash", false);
        Set(main, "dayTime", false);
        foreach (var type in new [] { 1, 35, 36 })
        foreach (var x in new [] { -3300.75f, -3290f, -3289.5f, -3276f, -3275.5f, 2200f, 7818.75f, 7829.5f, 7830f, 7840f, 7843.5f, 7844f })
        foreach (var active in new [] { false, true })
        {
            for (int slot = 0; slot < 200; ++slot) Set(Npc(slot), "active", false);
            Set(PlaceNpc(10, type, new Vector2(x, 2250)), "active", active);
            Call(main, mainInstance, "UpdateAudio_DecideOnNewMusic");
            music.Add(new { type, x = U(x), active, music = (int)Get(main, "newMusic") });
        }
        using var output = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = hash, headIndex,
            headSize = new [] { headSize.X, headSize.Y }, styles, tracking, music });
    }

    static void CaptureLoot(string path, string hash)
    {
        var rules = "Terraria.GameContent.ItemDropRules.";
        var database = New(Type(rules + "ItemDropDatabase"));
        Set(main, "ItemDropsDB", database);
        Set(main, "ItemDropSolver", New(Type(rules + "ItemDropResolver"), database));
        Call(database.GetType(), database, "Populate");
        Set(main, "dayTime", false);
        Set(player, "position", new Vector2(2188f, 2285f));
        Set(player, "statLifeMax2", 100);
        Set(player, "statManaMax2", 20);
        var itemSamples = (System.Collections.IDictionary)Get(Type("Terraria.ID.ContentSamples"), "ItemsByType");
        var nativeBook = itemSamples[1313];
        var prefixPool = (int[])Call(Type("Terraria.Item"), nativeBook, "GetRollablePrefixes");
        var rejectedPrefixes = prefixPool.Where(id => {
            var item = Call(Type("Terraria.Item"), nativeBook, "Clone");
            Call(Type("Terraria.Item"), item, "Prefix", id);
            return Convert.ToInt32(Get(item, "prefix")) == 0;
        }).ToArray();
        var loot = new List<object>();
        for (int seed = 0; seed < 256; ++seed)
        {
            bool hand = seed % 8 == 7, lowLife = seed % 3 == 1, lowMana = seed % 3 == 2;
            bool bloodMoon = seed % 4 == 3;
            Set(main, "bloodMoon", bloodMoon);
            Set(player, "statLife", lowLife ? 80 : 100);
            Set(player, "statMana", lowMana ? 10 : 20);
            Set(npc, "downedBoss3", false);
            var n = PlaceNpc(5, hand ? 36 : 35, new Vector2(2254.75f, 2257.25f));
            var value = (float)Get(n, "value");
            Set(n, "life", 0);
            Fill("item", Type("Terraria.WorldItem"));
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var rngTrace = Observe(rng, () => Call(npc, n, "NPCLoot"));
            var drops = ((Array)Get(main, "item")).Cast<object>().Where(item => (bool)Prop(item, "active"))
                .Select(item => new { type = (int)Prop(item, "type"), count = (int)Prop(item, "stack"),
                    prefix = Convert.ToInt32(Prop(item, "prefix")), position = Vec(Get(item, "position")),
                    velocity = Vec(Get(item, "velocity")),
                    width = (int)Get(item, "width"), height = (int)Get(item, "height") }).ToArray();
            loot.Add(new { seed, hand, lowLife, lowMana, bloodMoon, value, drops, rngTrace,
                defeated = (bool)Get(npc, "downedBoss3") });
        }
        var strikes = new List<object>();
        for (int seed = 0; seed < 32; ++seed)
        {
            bool hand = seed % 2 == 1, lethal = seed % 4 < 2, visible = seed % 8 >= 2;
            int direction = seed % 3 == 1 ? -1 : 1;
            const int baseDamage = 31;
            int rolled = 0;
            bool crit = false;
            Set(main, "bloodMoon", false);
            Set(main, "screenPosition", visible ? new Vector2(1750, 1820) : new Vector2(20, 100));
            Set(player, "statLife", 80);
            Set(player, "statMana", 20);
            Set(npc, "downedBoss3", false);
            Fill("npc", npc);
            var n = PlaceNpc(5, hand ? 36 : 35, new Vector2(2254.75f, 2257.25f));
            Set(n, "life", lethal ? 1 : (int)Get(n, "lifeMax"));
            Set(n, "velocity", new Vector2(1.5f, -3.25f));
            Fill("dust", Type("Terraria.Dust"));
            Fill("gore", Type("Terraria.Gore"));
            Fill("item", Type("Terraria.WorldItem"));
            Fill("combatText", Type("Terraria.CombatText"));
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var rngTrace = Observe(rng, () => {
                crit = (int)Call(random, rng, "Next", 1, 101) <= 4;
                rolled = (int)Call(main, null, "DamageVar", (float)baseDamage, 0f);
                Call(random, rng, "Next", 2254, 2254 + (int)Get(n, "width"));
                Call(random, rng, "Next", 2257, 2257 + (int)Get(n, "height"));
                Call(npc, n, "StrikeNPC_Inner", rolled, 4f, direction, crit, false, 0);
            });
            var drops = ((Array)Get(main, "item")).Cast<object>().Where(item => (bool)Prop(item, "active"))
                .Select(item => new { type = (int)Prop(item, "type"), count = (int)Prop(item, "stack"),
                    prefix = Convert.ToInt32(Prop(item, "prefix")), position = Vec(Get(item, "position")),
                    velocity = Vec(Get(item, "velocity")) }).ToArray();
            var particles = ((Array)Get(main, "dust")).Cast<object>().Where(d => (bool)Get(d, "active"))
                .Select(d => new { type = (int)Get(d, "type"), position = Vec(Get(d, "position")),
                    velocity = Vec(Get(d, "velocity")), scale = U((float)Get(d, "scale")) }).ToArray();
            strikes.Add(new { seed, hand, lethal, crit, visible, direction, rolled, life = (int)Get(n, "life"),
                drops, particles, rngTrace, defeated = (bool)Get(npc, "downedBoss3") });
        }
        using var output = new FileStream(path, FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = hash, prefixPool, rejectedPrefixes, loot, strikes });
    }

    static object StateForDefaults(int type)
    {
        var n = PlaceNpc(199, type, new Vector2(2800, 2300));
        return new { type, npcSlots = U((float)Get(n, "npcSlots")), replaceable = (bool)Get(n, "CanBeReplacedByOtherNPCs") };
    }
}
