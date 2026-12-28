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

public static class CombatProbe
{
    const BindingFlags Members = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static readonly int[] NetIds = { 123 };
    static Assembly game, relogic;
    static Type main, npc, random, banner;
    static object mainInstance, player, database, watchedRandom;
    static List<int> samples;
    static List<string> sites;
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

    static object Observe(object rng, Action action)
    {
        watchedRandom = rng;
        samples = new List<int>();
        sites = new List<string>();
        dropRules = new List<object>();
        var before = Rng(rng);
        action();
        watchedRandom = null;
        return new { before, after = Rng(rng), samples, sites, dropRules };
    }

    static List<object> dropRules;

    public static void RecordDropRule(object rule)
    {
        if (watchedRandom != null)
            dropRules.Add(new { sample = samples.Count, item = (int)Get(rule, "itemId"),
                denominator = (int)Get(rule, "chanceDenominator") });
    }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string[] args)
    {
        Directory.CreateDirectory(Path.Combine(AppContext.BaseDirectory, "save"));
        Set(Type("Terraria.Program"), "SavePath", Path.Combine(AppContext.BaseDirectory, "save"));
        main = Type("Terraria.Main");
        npc = Type("Terraria.NPC");
        random = Type("Terraria.Utilities.UnifiedRandom");
        banner = Type("Terraria.GameContent.BannerSystem");
        mainInstance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(mainInstance);
        Set(main, "instance", mainInstance);
        Set(main, "rand", New(random, 1212));
        Call(main, null, "Initialize_TileAndNPCData1");
        World();
        var result = args[2] switch {
            "hurt" => CaptureHurt(),
            "edges" => CaptureEdges(),
            "town" => CaptureTown(),
            "prefix" => CapturePrefix(),
            _ => throw new ArgumentException(args[2])
        };
        using var output = new FileStream(args[0], FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = args[1], result });
    }

    // Keep this ordinary dungeon above the global Cascade drop cutoff.
    const int Width = 360, Height = 600, Floor = 151;
    const ushort PinkDungeonBrick = 44;
    static void World()
    {
        Set(main, "maxTilesX", Width);
        Set(main, "maxTilesY", Height);
        Set(main, "rightWorld", (float)(Width * 16));
        Set(main, "bottomWorld", (float)(Height * 16));
        Set(main, "worldSurface", 115d);
        Set(main, "rockLayer", 170d);
        Set(main, "dungeonX", 137);
        Set(main, "dungeonY", Floor - 1);
        Set(main, "time", 12500d);
        Set(main, "dayTime", true);
        Set(main, "netMode", 0);
        Set(main, "dedServ", false);
        Set(main, "gameMenu", false);
        Set(main, "ignoreErrors", false);
        Set(main, "myPlayer", 0);
        Set(main, "screenPosition", new Vector2(1750, 1980));
        Set(main, "screenWidth", 1120);
        Set(main, "screenHeight", 704);
        Set(main, "hardMode", false);
        Set(main, "halloween", false);
        Set(main, "xMas", false);
        Set(npc, "downedBoss3", true);
        // This is the only active tile type in the synthetic dungeon. The
        // headless initialization leaves its loaded-world solidity unset.
        ((bool[])Get(main, "tileSolid"))[PinkDungeonBrick] = true;
        var tileType = Type("Terraria.Tile");
        var tiles = Array.CreateInstance(tileType, Width, Height);
        var active = tileType.GetMethod("active", Members, null, new[] { typeof(bool) }, null);
        for (int x = 0; x < Width; ++x)
        for (int y = 0; y < Height; ++y)
        {
            var t = New(tileType);
            if (y >= Floor)
            {
                active.Invoke(t, new object[] { true });
                Set(t, "type", PinkDungeonBrick);
            }
            Set(t, "wall", (ushort)96);
            tiles.SetValue(t, x, y);
        }
        Set(main, "tile", tiles);
        Fill("player", Type("Terraria.Player"));
        Fill("projectile", Type("Terraria.Projectile"));
        player = ((Array)Get(main, "player")).GetValue(0);
        Set(player, "whoAmI", 0);
        Set(player, "active", true);
        Set(player, "name", "Bound Mechanic fixture");
        Set(player, "position", new Vector2(2188f, Floor * 16 - 42));
        Set(player, "statLifeMax", 100);
        Set(player, "statLifeMax2", 100);
        Set(player, "statManaMax", 20);
        Set(player, "statManaMax2", 20);
        Set(main, "BestiaryTracker", New(Type("Terraria.GameContent.Bestiary.BestiaryUnlocksTracker")));
        Set(main, "ShopHelper", New(Type("Terraria.GameContent.ShopHelper")));
        Call(Type("Terraria.ID.ContentSamples"), null, "Initialize");
        var lang = Type("Terraria.Localization.LanguageManager");
        Call(lang, Get(lang, "Instance"), "SetLanguage", 1);
        Call(Type("Terraria.Lang"), null, "InitializeLegacyLocalization");
        MouseFont();
        TextureMetadata();
        const string rules = "Terraria.GameContent.ItemDropRules.";
        database = New(Type(rules + "ItemDropDatabase"));
        Set(main, "ItemDropsDB", database);
        Set(main, "ItemDropSolver", New(Type(rules + "ItemDropResolver"), database));
        Call(database.GetType(), database, "Populate");
    }

    static void TextureMetadata()
    {
        var assets = Type("Terraria.GameContent.TextureAssets");
        // NPC_71 and Item_327 sizes are read from the local XNB files (texture-metadata.json).
        foreach (var category in new[] { "Npc", "Gore", "Item" })
        {
            var entries = (Array)Get(assets, category);
            var ids = category == "Npc" ? NetIds : category == "Item" ? new[] { 327 } : Enumerable.Range(0, entries.Length);
            foreach (var id in ids)
            {
                var tex = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
                GC.SuppressFinalize(tex);
                // NPC_123 is 42 x 34 (texture-metadata.json).
                Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(tex, category == "Npc" ? 42 : category == "Item" ? 14 : 40);
                int height = category == "Npc" ? 34 : category == "Item" ? 24 : 44;
                Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(tex, height);
                var asset = New(entries.GetType().GetElementType(), "Fixture/" + category + "_" + id);
                asset.GetType().GetProperty("Value", Members).SetValue(asset, tex);
                var state = asset.GetType().GetProperty("State", Members);
                state.SetValue(asset, Enum.Parse(state.PropertyType, "Loaded"));
                entries.SetValue(asset, id);
            }
        }
    }

    static object Spawn(int netId)
    {
        Fill("npc", npc);
        Array.Clear((int[])Get(npc, "spawnSlotProtected"));
        return AddNpc(netId, 2199, Floor * 16, 5);
    }

    static object AddNpc(int netId, int x, int y, int start) =>
        Npc((int)Call(npc, null, "NewNPC", null, x, y, netId, start, 0f, 0f, 0f, 0f, 255));

    static void Pools()
    {
        Fill("dust", Type("Terraria.Dust"));
        Fill("gore", Type("Terraria.Gore"));
        Fill("item", Type("Terraria.WorldItem"));
        Fill("combatText", Type("Terraria.CombatText"));
    }

    static object ShapeOf(object value, int depth = 0)
    {
        if (value == null || depth >= 8) return null;
        var t = value.GetType();
        if (t.IsPrimitive || value is decimal || value is string) return value;
        if (value is IEnumerable elements)
            return elements.Cast<object>().Select(o => ShapeOf(o, depth + 1)).ToArray();
        return new
        {
            name = t.Name,
            fields = t.GetFields(Members).Where(f => !f.IsStatic).ToDictionary(f => f.Name,
                f => ShapeOf(f.GetValue(value), depth + 1)),
            chains = (value.GetType().GetProperty("ChainedRules", Members)?.GetValue(value) is IEnumerable chain)
                ? chain.Cast<object>().Select(o => ShapeOf(o, depth + 1)).ToArray() : null
        };
    }

    static int BannerOf(object n)
    {
        int npcId = (int)Call(npc, n, "BannerID");
        return (int)Call(banner, null, "NPCtoBanner", npcId);
    }

    static object BannerState(int id)
    {
        var claims = (Array)Get(banner, "claimableBanners");
        return new { id, kills = ((int[])Get(banner, "killCount"))[id],
            claimable = Convert.ToInt32(claims.GetValue(id)), fresh = (bool)Call(banner, null, "IsNewBanner", id) };
    }

    static object[] Items() =>
        ((Array)Get(main, "item")).Cast<object>().Where(o => (bool)Prop(o, "active"))
        .Select(o => (object)new { type = (int)Prop(o, "type"), count = (int)Prop(o, "stack"),
            prefix = Convert.ToInt32(Prop(o, "prefix")), position = Vec(Get(o, "position")),
            velocity = Vec(Get(o, "velocity")), width = (int)Get(o, "width"), height = (int)Get(o, "height") }).ToArray();

    static object State(object n)
    {
        var f = new Dictionary<string, object>();
        foreach (var field in new[] { "whoAmI", "type", "netID", "width", "height", "life", "lifeMax",
            "damage", "defense", "direction", "directionY", "oldDirection", "oldDirectionY",
            "spriteDirection", "target", "oldTarget", "timeLeft", "soundDelay", "aiAction", "lastInteraction",
            "active", "netUpdate", "justHit", "wet", "noGravity", "noTileCollide", "collideX",
            "collideY", "despawnEncouraged", "stairFall", "dontTakeDamage", "chaseable" })
            f.Add(field, Get(n, field));
        f.Add("color", Rgba((Color)Get(n, "color")));
        foreach (var field in new[] { "alpha", "rarity", "defDamage", "defDefense", "aiStyle", "lastInteraction" })
            f[field] = Get(n, field);
        f.Add("spawnedFromStatue", Get(n, "SpawnedFromStatue"));
        foreach (var field in new[] { "gfxOffY", "stepSpeed", "rotation", "knockBackResist", "value", "scale", "npcSlots" })
            f.Add(field, U((float)Get(n, field)));
        foreach (var field in new[] { "position", "velocity", "oldPosition", "oldVelocity" })
            f.Add(field, Vec(Get(n, field)));
        f.Add("ai", ((float[])Get(n, "ai")).Select(U).ToArray());
        f.Add("localAI", ((float[])Get(n, "localAI")).Select(U).ToArray());
        var rect = (Rectangle)Get(n, "targetRect");
        var frame = (Rectangle)Get(n, "frame");
        f.Add("targetRect", new[] { rect.X, rect.Y, rect.Width, rect.Height });
        f.Add("frame", new[] { frame.X, frame.Y, frame.Width, frame.Height });
        f.Add("frameCounter", U((float)(double)Get(n, "frameCounter")));
        f.Add("playerInteraction", ((bool[])Get(n, "playerInteraction"))[0]);
        f.Add("immune", ((int[])Get(n, "immune"))[0]);
        f.Add("immune255", ((int[])Get(n, "immune"))[255]);
        f.Add("friendlyRegen", Get(n, "friendlyRegen"));
        f.Add("friendly", Get(n, "friendly"));
        f.Add("townNPC", Get(n, "townNPC"));
        f.Add("homeless", Get(n, "homeless"));
        f.Add("homeTile", new[] { (int)Get(n, "homeTileX"), (int)Get(n, "homeTileY") });
        f.Add("givenName", (string)Prop(n, "GivenName"));
        f.Add("frameY", ((Rectangle)Get(n, "frame")).Y);
        return f;
    }

    static int[] Rgba(Color c) => new[] { (int)c.R, c.G, c.B, c.A };
    static List<object> lights, spriteDraws;
    static Color fixtureLight = new Color(96, 128, 192, 255);
    public static void RecordLight(int x, int y, float r, float g, float b) =>
        lights?.Add(new { x, y, rgb = new[] { U(r), U(g), U(b) } });
    public static Color FixtureLight(int x, int y) => fixtureLight;
    public static void CaptureSprite(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth) { }

    static object SoundDefaults(object style)
    {
        if (style == null) return null;
        var styleType = style.GetType();
        return Type("Terraria.ID.SoundID").GetFields(BindingFlags.Public | BindingFlags.Static)
            .Where(field => field.FieldType == styleType && ReferenceEquals(field.GetValue(null), style))
            .Select(field => field.Name).OrderBy(name => name).ToArray();
    }

    static object Dust()
    {
        return ((Array)Get(main, "dust")).Cast<object>().Select((o, slot) => (o, slot)).Where(p => (bool)Get(p.o, "active"))
            .Select(p => (object)new { slot = p.slot, type = (int)Get(p.o, "type"), position = Vec(Get(p.o, "position")),
                velocity = Vec(Get(p.o, "velocity")), scale = U((float)Get(p.o, "scale")), alpha = (int)Get(p.o, "alpha"),
                color = Rgba((Color)Get(p.o, "color")), frame = new[] { ((Rectangle)Get(p.o, "frame")).X, ((Rectangle)Get(p.o, "frame")).Y } }).ToArray();
    }

    static object Other(object n) => new {
        slot = (int)Get(n, "whoAmI"), netID = (int)Get(n, "netID"), active = (bool)Get(n, "active"),
        friendly = (bool)Get(n, "friendly"), damage = (int)Get(n, "damage"), position = Vec(Get(n, "position")),
        width = (int)Get(n, "width"), height = (int)Get(n, "height") };

    // One bound Mechanic in slot 5 on the probe floor; attackers are placed with NewNPC and not updated.
    // Each case runs the Mechanic's real UpdateNPC once (AI, immune countdown, gravity, CheckLifeRegen,
    // GetHurtByOtherNPCs, UpdateCollision, FindFrame, CheckActive).

    static object[] Gores() =>
        ((Array)Get(main, "gore")).Cast<object>().Select((o, slot) => (o, slot)).Where(p => (bool)Get(p.o, "active"))
        .Select(p => (object)new { slot = p.slot, type = (int)Get(p.o, "type"), position = Vec(Get(p.o, "position")),
            velocity = Vec(Get(p.o, "velocity")) }).ToArray();

    // Death by another NPC and rescue ticks of a hurt bound Mechanic (real UpdateNPC each time).
    static Texture2D FakeTexture(int width, int height)
    {
        var texture = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
        GC.SuppressFinalize(texture);
        Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(texture, width);
        Field(typeof(Texture2D), "<Height>k__BackingField").SetValue(texture, height);
        return texture;
    }

    // Town NPC profiles (used by Transform -> GiveTownUniqueData) request textures from Main.Assets.
    // As in the Old Man/Mechanic probe, a repository of loaded metadata-only textures sized from the
    // local XNB files (tex_sizes.json) stands in; NPC_124 is 40 x 1334.
    static void TownTextures()
    {
        var entries = (Array)Get(Type("Terraria.GameContent.TextureAssets"), "Npc");
        var repoType = relogic.GetType("ReLogic.Content.AssetRepository", true);
        var repo = RuntimeHelpers.GetUninitializedObject(repoType);
        var assets = (IDictionary)Activator.CreateInstance(Field(repoType, "_assets").FieldType);
        Set(repo, "_requestLock", new object());
        Set(repo, "_assets", assets);
        Set(main, "Assets", repo);
        var sizes = JsonSerializer.Deserialize<Dictionary<string, int[]>>(File.ReadAllText(Path.Combine(AppContext.BaseDirectory, "tex_sizes.json")));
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
        foreach (int type in new[] { 22, 31, 32, 33, 34, 71, 123, 124, 294, 295, 296 })
        {
            var size = sizes["Images/NPC_" + type];
            var fixture = New(entries.GetType().GetElementType(), "Fixture NPC " + type);
            fixture.GetType().GetProperty("Value", Members).SetValue(fixture, FakeTexture(size[0], size[1]));
            var loaded = fixture.GetType().GetProperty("State", Members);
            loaded.SetValue(fixture, Enum.Parse(loaded.PropertyType, "Loaded"));
            entries.SetValue(fixture, type);
        }
    }

    static object CaptureEdges()
    {
        TownTextures();
        var cases = new List<object>();
        int id = 0;
        void Case(string kind, string name, int[] types, Func<int, Vector2> place, Action<object, object[]> setup,
            bool visible = true, bool rescue = false, int playerLife = 100, int playerMana = 20)
        {
            var mech = Spawn(123);
            var others = new List<object>();
            for (int i = 0; i < types.Length; i++)
            {
                var o = AddNpc(types[i], 2199, Floor * 16, 6 + i);
                Set(o, "position", place(i) - new Vector2((int)Get(o, "width") / 2f, (int)Get(o, "height")));
                others.Add(o);
            }
            setup(mech, others.ToArray());
            Set(player, "position", new Vector2(2060f, Floor * 16 - 42));
            Set(player, "statLife", playerLife);
            Set(player, "statMana", playerMana);
            Call(player.GetType(), player, "SetTalkNPC", rescue ? (int)Get(mech, "whoAmI") : -1);
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            Pools();
            var rng = New(random, 900 + id);
            Set(main, "rand", rng);
            var before = State(mech);
            var otherStates = others.Select(Other).ToArray();
            var trace = Observe(rng, () => Call(npc, mech, "UpdateNPC", (int)Get(mech, "whoAmI")));
            cases.Add(new { id, kind, name, visible, seed = 900 + id, mechanicSlot = (int)Get(mech, "whoAmI"),
                playerLife, playerMana, before, others = otherStates, after = State(mech), trace,
                dust = Dust(), gores = Gores(), drops = Items(),
                talkNPC = (int)Prop(player, "talkNPC") });
            id++;
        }
        var bottom = new Vector2(2199, Floor * 16);
        foreach (int type in new[] { 31, 294, 32, 33, 34, 71 })
        foreach (int side in new[] { -1, 1 })
            Case("death", $"type {type} side {side}", new[] { type }, i => bottom + new Vector2(side * 10, 0),
                (m, o) => Set(m, "life", 4 + id % 5), playerLife: id % 2 == 0 ? 60 : 100, playerMana: id % 3 == 0 ? 5 : 20);
        Case("death", "off screen", new[] { 31 }, i => bottom + new Vector2(6, 0), (m, o) => Set(m, "life", 6), visible: false);
        Case("death", "off screen moving", new[] { 294 }, i => bottom + new Vector2(-6, 0),
            (m, o) => { Set(m, "life", 6); Set(m, "velocity", new Vector2(-2.2f, -4f)); }, visible: false);
        Case("death", "moving on screen", new[] { 71 }, i => bottom + new Vector2(-6, 0),
            (m, o) => { Set(m, "life", 9); Set(m, "velocity", new Vector2(1.7f, 2.5f)); });
        Case("death", "regen tick then death", new[] { 31 }, i => bottom,
            (m, o) => { Set(m, "life", 5); Set(m, "friendlyRegen", 180); });
        Case("death", "exactly zero", new[] { 32 }, i => bottom, (m, o) => Set(m, "life", 1), playerLife: 60);
        // Rescue (player talks to the Mechanic this tick).
        Vector2 far = bottom + new Vector2(300, 0);
        Case("rescue", "hurt, immune 20, no attacker", new[] { 31 }, i => far,
            (m, o) => { Set(m, "life", 230); Set(m, "friendlyRegen", 55); ((int[])Get(m, "immune"))[255] = 20; }, rescue: true);
        Case("rescue", "hurt, immune 0, attacker touching", new[] { 31 }, i => bottom + new Vector2(5, 0),
            (m, o) => { Set(m, "life", 230); Set(m, "friendlyRegen", 55); }, rescue: true);
        Case("rescue", "hurt, immune 30, attacker touching", new[] { 31 }, i => bottom + new Vector2(5, 0),
            (m, o) => { Set(m, "life", 230); Set(m, "friendlyRegen", 55); ((int[])Get(m, "immune"))[255] = 30; }, rescue: true);
        Case("rescue", "hurt, immune 1, attacker touching", new[] { 294 }, i => bottom + new Vector2(-5, 0),
            (m, o) => { Set(m, "life", 215); Set(m, "friendlyRegen", 7); ((int[])Get(m, "immune"))[255] = 1; }, rescue: true);
        Case("rescue", "hurt, regen 180, no attacker", new[] { 31 }, i => far,
            (m, o) => { Set(m, "life", 230); Set(m, "friendlyRegen", 180); }, rescue: true);
        Case("rescue", "full life, regen 180, attacker touching", new[] { 32 }, i => bottom + new Vector2(4, 0),
            (m, o) => Set(m, "friendlyRegen", 180), rescue: true);
        Case("rescue", "hurt, immune 0, no attacker", new[] { 31 }, i => far,
            (m, o) => { Set(m, "life", 200); Set(m, "friendlyRegen", 90); }, rescue: true);
        return cases;
    }


    static object ContactState() => new { position = Vec(Get(player, "position")), life = (int)Get(player, "statLife") };

    static object watchedNpc, regenEntry, collisionEntry;

    static object[] Slots() => Npcs.Cast<object>().Where(n => (bool)Get(n, "active")).Select(Other).ToArray();

    public static void RecordStage(object n, int stage)
    {
        if (!ReferenceEquals(n, watchedNpc)) return;
        var snap = new { state = State(n), rng = Rng(Get(main, "rand")), others = Slots() };
        if (stage == 1) regenEntry = snap; else collisionEntry = snap;
    }

    static object[] Projectiles() =>
        ((Array)Get(main, "projectile")).Cast<object>().Select((o, slot) => (o, slot)).Where(p => (bool)Get(p.o, "active"))
        .Select(p => (object)new { slot = p.slot, type = (int)Get(p.o, "type"), position = Vec(Get(p.o, "position")),
            width = (int)Get(p.o, "width"), height = (int)Get(p.o, "height"),
            velocity = Vec(Get(p.o, "velocity")), damage = (int)Get(p.o, "damage"), knockBack = U((float)Get(p.o, "knockBack")),
            owner = (int)Get(p.o, "owner"), ai = ((float[])Get(p.o, "ai")).Select(U).ToArray(),
            text = (string)Get(p.o, "miscText") }).ToArray();

    // Continuous runs: a bound Mechanic rescued on tick 1 (or a Guide), dungeon enemies placed
    // around it, and every active NPC updated in slot order each tick with the real UpdateNPC.
    // Each tick starts with empty dust, gore, item and projectile pools (their own updates are
    // not part of this comparison); everything spawned during the tick is recorded.
    static object CaptureTown()
    {
        TownTextures();
        var scenarios = new List<object>();
        int sid = 0;
        void Scenario(string name, int resident, int life, (int type, float dx)[] enemies, int ticks,
            bool hardcore = false, float playerDx = -150, int playerLife = 100, int playerMana = 20)
        {
            Fill("npc", npc);
            Array.Clear((int[])Get(npc, "spawnSlotProtected"));
            var watched = AddNpc(resident, 2199, Floor * 16, 5);
            var others = new List<object>();
            for (int i = 0; i < enemies.Length; i++)
                others.Add(AddNpc(enemies[i].type, (int)(2199 + enemies[i].dx), Floor * 16, 6 + i));
            Set(watched, "life", life);
            Set(player, "position", new Vector2(2199 + playerDx - 10, Floor * 16 - 42));
            Set(player, "difficulty", (byte)(hardcore ? 2 : 0));
            Set(player, "statLife", playerLife);
            Set(player, "statMana", playerMana);
            Set(player, "dead", false);
            Set(main, "screenPosition", new Vector2(1750, 1980));
            var rng = New(random, 1300 + sid);
            Set(main, "rand", rng);
            watchedNpc = watched;
            var start = new { state = State(watched), others = Slots() };
            var frames = new List<object>();
            for (int tick = 1; tick <= ticks; tick++)
            {
                Pools();
                Fill("projectile", Type("Terraria.Projectile"));
                Call(player.GetType(), player, "SetTalkNPC", tick == 1 && resident == 123 ? (int)Get(watched, "whoAmI") : -1);
                regenEntry = collisionEntry = null;
                var before = State(watched);
                var trace = Observe(rng, () =>
                {
                    for (int slot = 0; slot < 200; slot++)
                    {
                        var n = Npc(slot);
                        if ((bool)Get(n, "active")) Call(npc, n, "UpdateNPC", slot);
                    }
                });
                frames.Add(new { tick, before, regenEntry, collisionEntry, after = State(watched), dust = Dust(),
                    gores = Gores(), drops = Items(), projectiles = Projectiles(), player = ContactState(),
                    dropRules = trace.GetType().GetProperty("dropRules").GetValue(trace),
                    samples = ((List<int>)trace.GetType().GetProperty("samples").GetValue(trace)).Count,
                    sites = trace.GetType().GetProperty("sites").GetValue(trace) });
                if (!(bool)Get(watched, "active")) break;
            }
            watchedNpc = null;
            scenarios.Add(new { id = sid, name, resident, hardcore, playerLife, playerMana, seed = 1300 + sid, start, frames });
            sid++;
        }
        Scenario("31 walks through", 123, 250, new[] { (31, 70f) }, 360);
        Scenario("294 walks through", 123, 160, new[] { (294, 70f) }, 360);
        Scenario("32 touching until death", 123, 90, new[] { (32, 4f) }, 400);
        Scenario("33 sphere through", 123, 200, new[] { (33, 60f) }, 200);
        Scenario("71 jumps through", 123, 140, new[] { (71, 60f) }, 360);
        Scenario("34 skull through", 123, 120, new[] { (34, 70f) }, 360);
        Scenario("-14 and 296 crowd until death", 123, 40, new[] { (-14, 40f), (296, -30f) }, 600);
        Scenario("31 and 294 crowd until death", 123, 35, new[] { (31, 30f), (294, -24f) }, 600, playerLife: 60, playerMana: 5);
        Scenario("regen only", 123, 200, new (int, float)[0], 400);
        Scenario("rescue-tick death", 123, 5, new[] { (31, 5f) }, 3, playerLife: 60);
        Scenario("rescue-tick death, hardcore", 123, 5, new[] { (31, 5f) }, 3, hardcore: true, playerMana: 5);
        Scenario("crowd later death, hardcore", 123, 40, new[] { (-14, 40f), (296, -30f) }, 600, hardcore: true);
        Scenario("Guide hit and regen", 22, 250, new[] { (31, 70f) }, 400);
        Scenario("Guide death", 22, 5, new[] { (31, 5f) }, 3);
        Scenario("32 overlapping", 123, 250, new[] { (32, 0f) }, 240);
        Scenario("34 overlapping", 123, 250, new[] { (34, 0f) }, 240);
        Scenario("295 and -13 crowd", 123, 250, new[] { (295, 20f), (-13, -20f) }, 300);
        return new { rules124 = ShapeOf(Call(database.GetType(), database, "GetRulesForNPCID", 124, false)),
                     rules124Full = ShapeOf(Call(database.GetType(), database, "GetRulesForNPCID", 124, true)),
                     scenarios };
    }

    // Item.Prefix(-1) (the NPCLoot natural prefix roll) for items dropped by town NPCs: each seed
    // rolls a fresh item and then draws one Next() so the replay can check the draw count; every
    // explicit prefix is tried once to list the ones the item rejects.
    static object CapturePrefix()
    {
        var itemType = Type("Terraria.Item");
        var setDefaults = itemType.GetMethods(Members).Where(m => m.Name == "SetDefaults" && m.GetParameters().Length >= 1 &&
            m.GetParameters()[0].ParameterType == typeof(int) && m.GetParameters().Skip(1).All(q => q.IsOptional))
            .OrderBy(m => m.GetParameters().Length).First();
        object Fresh(int id)
        {
            var item = New(itemType);
            setDefaults.Invoke(item, new object[] { id }.Concat(setDefaults.GetParameters().Skip(1).Select(q => q.DefaultValue)).ToArray());
            return item;
        }
        var items = new List<object>();
        foreach (int id in new[] { 4818, 55 })
        {
            var rolls = new List<int[]>();
            var states = new List<object>();
            var pool = (int[])Call(itemType, Fresh(id), "GetRollablePrefixes");
            for (int seed = 0; seed < 4000; seed++)
            {
                var rng = New(random, 70000 + seed);
                Set(main, "rand", rng);
                var item = Fresh(id);
                if (seed < 128) states.Add(new { seed, observation = Observe(rng, () => Call(itemType, item, "Prefix", -1)) });
                else Call(itemType, item, "Prefix", -1);
                rolls.Add(new[] { seed, (int)(byte)Get(item, "prefix"), (int)Call(random, rng, "Next") });
            }
            var accepted = new List<int>();
            for (int prefix = 1; prefix < 100; prefix++)
            {
                Set(main, "rand", New(random, 1));
                var item = Fresh(id);
                try { if ((bool)Call(itemType, item, "Prefix", prefix) && (byte)Get(item, "prefix") == prefix) accepted.Add(prefix); }
                catch (Exception) { }
            }
            object category = null;
            try { category = Call(itemType, Fresh(id), "GetPrefixCategory")?.ToString(); } catch (Exception) { }
            var stats = Fresh(id);
            var fields = new Dictionary<string, object>();
            foreach (var name in new[] { "damage", "useAnimation", "useTime", "knockBack", "melee", "noUseGraphic", "noMelee", "shoot", "maxStack", "accessory" })
            {
                try { var v = Get(stats, name); fields[name] = v is float f ? U(f) : v; } catch (Exception) { fields[name] = null; }
            }
            items.Add(new { id, category, pool, accepted, rolls, states, fields });
        }
        return new { seeds = "70000 + i", items };
    }

    static object CaptureHurt()
    {
        var cases = new List<object>();
        var attackers = new[] { 31, 294, 295, 296, -13, -14, 32, 33, 34, 71 };
        int id = 0;
        void Case(string name, int[] types, Func<int, Vector2> place, Action<object, object[]> setup, bool visible = true)
        {
            var mech = Spawn(123);
            var others = new List<object>();
            for (int i = 0; i < types.Length; i++)
            {
                var o = AddNpc(types[i], 2199, Floor * 16, 6 + i);
                Set(o, "position", place(i) - new Vector2((int)Get(o, "width") / 2f, (int)Get(o, "height")));
                others.Add(o);
            }
            setup(mech, others.ToArray());
            Set(player, "position", new Vector2(2060f, Floor * 16 - 42));
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            Pools();
            var rng = New(random, 600 + id);
            Set(main, "rand", rng);
            var before = State(mech);
            var otherStates = others.Select(Other).ToArray();
            var trace = Observe(rng, () => Call(npc, mech, "UpdateNPC", (int)Get(mech, "whoAmI")));
            cases.Add(new { id, name, visible, seed = 600 + id, mechanicSlot = (int)Get(mech, "whoAmI"), before,
                others = otherStates, after = State(mech), trace, dust = Dust(), gores = ((Array)Get(main, "gore")).Cast<object>().Count(g => (bool)Get(g, "active")) });
            id++;
        }
        Vector2 mechBottom = new Vector2(2199, Floor * 16);
        foreach (int type in attackers)
        foreach (int side in new[] { -1, 1, 0 })
            Case($"type {type} side {side}", new[] { type }, i => mechBottom + new Vector2(side * 10, 0), (m, o) => { }, visible: side != 0 || type % 2 == 0);
        // Boundaries.
        Case("immune255 1 expires this update", new[] { 31 }, i => mechBottom, (m, o) => ((int[])Get(m, "immune"))[255] = 1);
        Case("immune255 2 still immune", new[] { 31 }, i => mechBottom, (m, o) => ((int[])Get(m, "immune"))[255] = 2);
        Case("one pixel apart", new[] { 31 }, i => mechBottom + new Vector2(8 + 9 + 0.5f, 0), (m, o) => { });
        Case("touching edge", new[] { 31 }, i => mechBottom + new Vector2(8 + 9 - 1.5f, 0), (m, o) => { });
        Case("friendly attacker", new[] { 31 }, i => mechBottom, (m, o) => Set(o[0], "friendly", true));
        Case("zero damage attacker", new[] { 31 }, i => mechBottom, (m, o) => Set(o[0], "damage", 0));
        Case("inactive attacker", new[] { 31 }, i => mechBottom, (m, o) => Set(o[0], "active", false));
        Case("heavy knockback", new[] { 31 }, i => mechBottom + new Vector2(6, 0), (m, o) => Set(o[0], "damage", 70));
        Case("moving mechanic", new[] { 294 }, i => mechBottom + new Vector2(-6, 0), (m, o) => Set(m, "velocity", new Vector2(2.4f, -3f)));
        Case("regen tick 180 to 181", new[] { 31 }, i => mechBottom + new Vector2(200, 0), (m, o) => { Set(m, "life", 200); Set(m, "friendlyRegen", 180); });
        Case("regen tick 179", new[] { 31 }, i => mechBottom + new Vector2(200, 0), (m, o) => { Set(m, "life", 200); Set(m, "friendlyRegen", 179); });
        Case("regen then hit", new[] { 31 }, i => mechBottom, (m, o) => { Set(m, "life", 200); Set(m, "friendlyRegen", 180); });
        Case("full life no regen", new[] { 31 }, i => mechBottom + new Vector2(200, 0), (m, o) => Set(m, "friendlyRegen", 180));
        Case("two attackers slot order", new[] { 32, 31 }, i => mechBottom + new Vector2(i == 0 ? 5 : -5, 0), (m, o) => { });
        Case("lethal (out of scope)", new[] { 31 }, i => mechBottom, (m, o) => Set(m, "life", 3));
        return new { hitSound = SoundDefaults(Get(Spawn(123), "HitSound")), deathSound = SoundDefaults(Get(Spawn(123), "DeathSound")), cases };
    }
}
