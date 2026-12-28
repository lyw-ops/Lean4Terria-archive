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
    static readonly int[] NetIds = { 71 };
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
            "rules" => Rules(),
            "loot" => CaptureLoot(),
            "strike" => CaptureStrikes(),
            "contact" => CaptureContact(),
            "banner" => CaptureBanners(),
            "draw" => CaptureNpcDraw(),
            "animate" => CaptureAnimation(),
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
        Set(player, "name", "Dungeon Slime fixture");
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
                Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(tex, category == "Npc" ? 44 : category == "Item" ? 14 : 40);
                int height = category == "Npc" ? 68 : category == "Item" ? 24 : 44;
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
        var entries = (Array)Get(Type("Terraria.GameContent.TextureAssets"), "Npc");
        var asset = entries.GetValue((int)Get(n, "type"));
        var texture = (Texture2D)Prop(asset, "Value");
        int frameHeight = texture.Height / ((int[])Get(main, "npcFrameCount"))[(int)Get(n, "type")];
        f.Add("frameRow", frame.Y / frameHeight);
        f.Add("frame", new[] { frame.X, frame.Y, frame.Width, frame.Height });
        f.Add("frameCounter", U((float)(double)Get(n, "frameCounter")));
        f.Add("playerInteraction", ((bool[])Get(n, "playerInteraction"))[0]);
        f.Add("immune", ((int[])Get(n, "immune"))[0]);
        return f;
    }


    static int[] Rgba(Color c) => new[] { (int)c.R, c.G, c.B, c.A };
    static List<object> lights, spriteDraws;
    static Color fixtureLight = new Color(96, 128, 192, 255);
    public static void RecordLight(int x, int y, float r, float g, float b) =>
        lights?.Add(new { x, y, rgb = new[] { U(r), U(g), U(b) } });
    public static Color FixtureLight(int x, int y) => fixtureLight;
    public static void CaptureSprite(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth)
    {
        var r = source.GetValueOrDefault(new Rectangle(0, 0, texture.Width, texture.Height));
        spriteDraws?.Add(new { texture = new[] { texture.Width, texture.Height }, position = Vec(position),
            source = new[] { r.X, r.Y, r.Width, r.Height }, rgba = Rgba(color), rotation = U(rotation),
            origin = Vec(origin), scale = U(scale), effects = (int)effects, depth = U(depth) });
    }

    static bool SetFlag(Type owner, string set, int id) => ((bool[])Get(owner, set))[id];

    static object SoundDefaults(object style)
    {
        if (style == null) return null;
        var styleType = style.GetType();
        var names = Type("Terraria.ID.SoundID").GetFields(BindingFlags.Public | BindingFlags.Static)
            .Where(field => field.FieldType == styleType && ReferenceEquals(field.GetValue(null), style))
            .Select(field => field.Name).OrderBy(name => name).ToArray();
        var fields = styleType.GetFields(Members).Where(field => !field.IsStatic)
            .ToDictionary(field => field.Name, field => field.GetValue(style)?.ToString());
        return new { names, fields };
    }

    static object Rules()
    {
        return NetIds.Select(netId => {
            var n = Spawn(netId);
            var specificRules = Call(database.GetType(), database, "GetRulesForNPCID", netId, false);
            var fullRules = Call(database.GetType(), database, "GetRulesForNPCID", netId, true);
            int id = BannerOf(n);
            int item = (int)Call(banner, null, "BannerToItem", id);
            var itemSets = Type("Terraria.ID.ItemID+Sets");
            var npcSets = Type("Terraria.ID.NPCID+Sets");
            return new { netId, item, id,
                threshold = ((int[])Get(itemSets, "KillsToBanner"))[item],
                maxStack = (int)Get(Type("Terraria.Item"), "CommonMaxStack"),
                frameCount = ((int[])Get(main, "npcFrameCount"))[netId],
                slimeCanContainItems = SetFlag(npcSets, "SlimeCanContainItems", netId),
                noEarlymodeLootWhenSpawnedFromStatue = SetFlag(npcSets, "NoEarlymodeLootWhenSpawnedFromStatue", netId),
                statueSpawnedDropRarity = U(((float[])Get(npcSets, "StatueSpawnedDropRarity"))[netId]),
                projectileNPC = SetFlag(npcSets, "ProjectileNPC", netId),
                excludedFromDeathTally = (bool)Call(npc, n, "ExcludedFromDeathTally"),
                hitSound = SoundDefaults(Get(n, "HitSound")), deathSound = SoundDefaults(Get(n, "DeathSound")),
                defaults = State(n),
                specific = ShapeOf(specificRules), full = ShapeOf(fullRules) };
        }).ToArray();
    }

    // Preconditions around NPCLoot. Each variant resets the statics it touches.
    static readonly string[] LootVariants = { "normal", "kill", "unattributed", "statue", "hardmode",
        "preSkeletron", "worthyPreSkeletron", "worthyPostSkeletron", "lowSurfacePreSkeletron", "client" };

    static object CaptureLoot()
    {
        var cases = new List<object>();
        foreach (string variant in LootVariants)
        foreach (int seed in variant == "normal" ? Enumerable.Range(0, 240) : Enumerable.Range(0, 24))
        {
            int netId = 71;
            bool lowLife = seed % 3 == 1, lowMana = seed % 3 == 2;
            int kills = seed % 7 == 0 ? 49 : seed % 7 == 1 ? 99 : seed % 7;
            var n = Spawn(netId);
            Set(n, "position", new Vector2(2190.75f + seed % 5, Floor*16 - (int)Get(n,"height") + 0.25f));
            Set(n, "life", 0);
            Pools();
            Set(player, "statLife", lowLife ? 60 : 100);
            Set(player, "statMana", lowMana ? 10 : 20);
            Call(banner, null, "Clear");
            int bannerId = BannerOf(n);
            ((int[])Get(banner, "killCount"))[bannerId] = kills;
            Set(npc, "downedBoss3", !(variant == "preSkeletron" || variant.EndsWith("PreSkeletron")));
            Set(main, "hardMode", variant == "hardmode");
            Set(main, "getGoodWorld", variant.StartsWith("worthy"));
            Set(main, "worldSurface", variant == "lowSurfacePreSkeletron" ? 40d : 115d);
            Set(main, "netMode", variant == "client" ? 1 : 0);
            Set(n, "SpawnedFromStatue", variant == "statue");
            bool fullDeath = variant == "kill" || variant == "unattributed";
            if (variant == "kill") Call(npc, n, "PlayerInteraction", 0);
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var before = State(n);
            var beforeBanner = BannerState(bannerId);
            var trace = Observe(rng, () => Call(npc, n, fullDeath ? "checkDead" : "NPCLoot"));
            var drops = Items();
            var afterBanner = BannerState(bannerId);
            Set(npc, "downedBoss3", true);
            Set(main, "hardMode", false);
            Set(main, "getGoodWorld", false);
            Set(main, "worldSurface", 115d);
            Set(main, "netMode", 0);
            cases.Add(new { variant, seed, netId, fullDeath, lowLife, lowMana, before, beforeBanner,
                after = State(n), afterBanner, drops, trace });
        }
        return cases;
    }

    static object Dust()
    {
        return ((Array)Get(main, "dust")).Cast<object>().Select((o, slot) => (o, slot)).Where(p => (bool)Get(p.o, "active"))
            .Select(p => (object)new { slot = p.slot, type = (int)Get(p.o, "type"), position = Vec(Get(p.o, "position")),
                velocity = Vec(Get(p.o, "velocity")), scale = U((float)Get(p.o, "scale")), alpha = (int)Get(p.o, "alpha"),
                color = Rgba((Color)Get(p.o, "color")), noGravity = (bool)Get(p.o, "noGravity"),
                rotation = U((float)Get(p.o, "rotation")), frame = new[] { ((Rectangle)Get(p.o, "frame")).X, ((Rectangle)Get(p.o, "frame")).Y } }).ToArray();
    }

    static object CaptureStrikes()
    {
        var cases = new List<object>();
        for (int id = 0; id < 48; ++id)
        {
            int netId = 71;
            bool lethal = id % 6 == 5;
            bool crit = id % 4 == 3;
            bool visible = id % 7 != 0;
            int direction = id % 3 - 1;
            int damage = id < 12 ? 8 : id < 24 ? 17 : id < 36 ? 31 : 95;
            float force = id % 4 == 0 ? 0 : id % 4 == 1 ? 3.75f : id % 4 == 2 ? 6.5f : 11f;
            var n = Spawn(netId);
            Set(n, "life", lethal ? 4 : id % 5 == 0 ? 37 : (int)Get(n, "lifeMax"));
            Set(n, "velocity", new Vector2(id % 3 - 1.5f, id % 3 == 0 ? 0 : id % 3 == 1 ? -4f : 3.2f));
            Set(n, "direction", id % 2 == 0 ? -1 : 1);
            Set(n, "directionY", -1);
            Set(n, "target", 0);
            Set(n, "oldPosition", (Vector2)Get(n,"position") + new Vector2(0.25f, 3f));
            var ai = (float[])Get(n, "ai");
            ai[0] = id % 2 == 0 ? -100 : -1015; ai[1] = -1; ai[2] = 1; ai[3] = 0;
            ((int[])Get(n, "immune"))[0] = 3;
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            Set(player, "statLife", 80);
            Set(player, "statMana", 10);
            Pools();
            Call(banner, null, "Clear");
            int bannerId = BannerOf(n);
            int seed = 377 + id * 13;
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var before = State(n);
            double dealt = 0;
            var strike = Observe(rng, () => dealt = Convert.ToDouble(Call(npc, n, "StrikeNPC_Inner", damage, force, direction, crit, false, 0)));
            var after = State(n);
            var dust = Dust();
            var drops = Items();
            object update = null, afterUpdate = null;
            if ((bool)Get(n, "active"))
            {
                update = Observe(rng, () => Call(npc, n, "UpdateNPC", (int)Get(n, "whoAmI")));
                afterUpdate = State(n);
            }
            cases.Add(new { seed, netId, lethal, crit, visible, direction, damage, force = U(force), before, after,
                strike, dealt, dust, drops, update, afterUpdate, banner = BannerState(bannerId) });
        }
        return cases;
    }

    static object ContactState() => new
    {
        position = Vec(Get(player, "position")), velocity = Vec(Get(player, "velocity")),
        life = (int)Get(player, "statLife"), defense = (int)Get(player, "statDefense"),
        immune = (bool)Get(player, "immune"), time = (int)Get(player, "immuneTime"),
        fallStart = (int)Get(player, "fallStart"), lifeRegenTime = U((float)Get(player, "lifeRegenTime"))
    };

    static object CaptureContact()
    {
        var cases = new List<object>();
        for (int id = 0; id < 24; ++id)
        {
            var n = Spawn(71);
            Set(n, "target", 0);
            Set(player, "velocity", Vector2.Zero);
            Set(player, "statLife", id % 8 == 7 ? 45 : 100);
            Set(player, "statLifeMax2", 100);
            Set(player, "statMana", 20);
            Set(player, "statDefense", new[] { 0, 7, 14, 28, 60, 3 }[id % 6]);
            Set(player, "immune", id % 12 == 11);
            Set(player, "immuneTime", id % 12 == 11 ? 9 : 0);
            Set(player, "dead", false);
            Set(player, "lifeRegenTime", 55f);
            bool visible = id % 3 != 2;
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            int seed = 91 + id;
            var rng = New(random, seed);
            Set(main, "rand", rng);
            Pools();
            var pos = (Vector2)Get(n, "position");
            Set(player, "position", pos + new Vector2(id % 2 == 0 ? 9 : -14, -6));
            var before = ContactState();
            var beforeNpc = State(n);
            var trace = Observe(rng, () => Call(player.GetType(), player, "Update_NPCCollision"));
            cases.Add(new { seed, netId = 71, visible, before, beforeNpc, after = ContactState(), afterNpc = State(n),
                trace, dust = Dust(), dead = (bool)Get(player, "dead") });
        }
        return cases;
    }

    static object CaptureNpcDraw()
    {
        var cases = new List<object>();
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        foreach (int direction in new[] { -1, 1 })
        foreach (var velocity in new[] { new Vector2(0, 0), new Vector2(2.5f, -6f), new Vector2(-1.25f, 3.4f) })
        foreach (int row in new[] { 0, 1 })
        foreach (float scale in new[] { 1.25f, 1f })
        foreach (int alpha in new[] { 60, 255 })
        {
            var n = Spawn(71);
            Set(n, "position", new Vector2(2190.75f, Floor * 16 - (int)Get(n, "height") + 0.25f));
            Set(n, "direction", direction);
            Set(n, "spriteDirection", direction);
            Set(n, "velocity", velocity);
            Set(n, "gfxOffY", velocity.Y == 0 ? 3.5f : -2.25f);
            Set(n, "rotation", 0.17f);
            Set(n, "scale", scale);
            Set(n, "alpha", alpha);
            var frame = (Rectangle)Get(n, "frame");
            frame.Y = row * 34;
            Set(n, "frame", frame);
            var screen = new Vector2(1750.25f, 1980.5f);
            spriteDraws = new List<object>();
            var before = State(n);
            Call(main, mainInstance, "DrawNPCDirect", batch, n, false, screen);
            cases.Add(new { direction, velocity = Vec(velocity), row, scale = U(scale), alpha, before,
                screen = Vec(screen), light = Rgba(fixtureLight), draws = spriteDraws });
        }
        return cases;
    }

    // Real desktop FindFrame (NPC_71 is 44 x 68, two 34-pixel frames) feeding the real draw.
    static object CaptureAnimation()
    {
        var frames = new List<object>();
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        var n = Spawn(71);
        Set(player, "position", new Vector2(2120f, Floor * 16 - 42));
        Set(main, "screenPosition", new Vector2(1750, 1980));
        var screen = new Vector2(1750.25f, 1980.5f);
        var rng = New(random, 4242);
        Set(main, "rand", rng);
        var start = State(n);
        for (int tick = 1; tick <= 160; tick++)
        {
            var update = Observe(rng, () => Call(npc, n, "UpdateNPC", (int)Get(n, "whoAmI")));
            spriteDraws = new List<object>();
            Call(main, mainInstance, "DrawNPCDirect", batch, n, false, screen);
            frames.Add(new { tick, after = State(n), draws = spriteDraws, samples = update.GetType().GetProperty("samples").GetValue(update) });
        }
        return new[] { new { start, screen = Vec(screen), light = Rgba(fixtureLight), frames } };
    }

    static object CaptureBanners()
    {
        var cases = new List<object>();
        foreach (int kills in new[] { 0, 48, 49, 50, 99, 149 })
        foreach (int claimable in new[] { 0, 1, 9998, 9999 })
        foreach (bool fresh in new[] { false, true })
        foreach (bool credited in new[] { true, false })
        {
            var n = Spawn(71);
            int id = BannerOf(n);
            Call(banner, null, "Clear");
            ((int[])Get(banner, "killCount"))[id] = kills;
            var claims = (Array)Get(banner, "claimableBanners");
            claims.SetValue(Convert.ChangeType(claimable, claims.GetType().GetElementType()), id);
            ((bool[])Get(banner, "newBanner"))[id] = fresh;
            var before = BannerState(id);
            if (credited) Call(npc, n, "PlayerInteraction", 0);
            var rng = New(random, 15);
            Set(main, "rand", rng);
            var trace = Observe(rng, () => Call(npc, n, "CountKillForBannersAndDropThem"));
            cases.Add(new { netId = 71, credited, before, after = BannerState(id), trace });
        }
        return cases;
    }
}
