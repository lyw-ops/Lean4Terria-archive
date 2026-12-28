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
    static readonly int[] NetIds = { 32, 33 };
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
            "weapons" => CaptureWeapons(),
            "survival" => CaptureSurvival(),
            "particles" => CaptureParticles(),
            "draw" => CaptureNpcDraw(),
            "sounds" => CaptureSounds(),
            _ => throw new ArgumentException(args[2])
        };
        using var output = new FileStream(args[0], FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = args[1], result });
    }

    static object SoundDefaults(object style)
    {
        if (style == null) return null;
        var styleType = style.GetType();
        var names = Type("Terraria.ID.SoundID").GetFields(BindingFlags.Public | BindingFlags.Static)
            .Where(field => field.FieldType == styleType && ReferenceEquals(field.GetValue(null), style))
            .Select(field => field.Name).OrderBy(name => name).ToArray();
        var fields = styleType.GetFields(Members).Where(field => !field.IsStatic)
            .ToDictionary(field => field.Name, field => field.GetValue(style)?.ToString());
        var properties = styleType.GetProperties(Members)
            .Where(property => property.GetIndexParameters().Length == 0 && property.GetMethod != null &&
                !property.GetMethod.IsStatic)
            .ToDictionary(property => property.Name, property => property.GetValue(style)?.ToString());
        return new { names, fields, properties };
    }

    static object CaptureSounds() => NetIds.Select(type =>
    {
        var enemy = PlaceNpc(12, type, new Vector2(2190, 2376));
        return new { type, hitSound = SoundDefaults(Get(enemy, "HitSound")),
            deathSound = SoundDefaults(Get(enemy, "DeathSound")) };
    }).ToArray();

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
        Set(player, "name", "Dark Caster fixture");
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
        foreach (var category in new[] { "Npc", "Gore" })
        {
            var entries = (Array)Get(assets, category);
            var ids = category == "Npc" ? NetIds : Enumerable.Range(0, entries.Length);
            foreach (var id in ids)
            {
                var tex = (Texture2D)RuntimeHelpers.GetUninitializedObject(typeof(Texture2D));
                GC.SuppressFinalize(tex);
                Field(typeof(Texture2D), "<Width>k__BackingField").SetValue(tex, category == "Npc" && id == 33 ? 16 : 40);
                int height = category == "Npc" ? (id == 32 ? 336 : 16) : 44;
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

    static object Rules()
    {
        return NetIds.Select(netId => {
            var n = Spawn(netId);
            var specificRules = Call(database.GetType(), database, "GetRulesForNPCID", netId, false);
            var fullRules = Call(database.GetType(), database, "GetRulesForNPCID", netId, true);
            int id = BannerOf(n);
            int item = (int)Call(banner, null, "BannerToItem", id);
            var itemSets = Type("Terraria.ID.ItemID+Sets");
            return new { netId, item, id,
                threshold = ((int[])Get(itemSets, "KillsToBanner"))[item],
                maxStack = (int)Get(Type("Terraria.Item"), "CommonMaxStack"),
                specific = ShapeOf(specificRules), full = ShapeOf(fullRules) };
        }).ToArray();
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

    static object[] Dust()
    {
        return ((Array)Get(main, "dust")).Cast<object>().Where(o => (bool)Get(o, "active"))
            .Select(o => (object)new { type = (int)Get(o, "type"), position = Vec(Get(o, "position")),
                velocity = Vec(Get(o, "velocity")), scale = U((float)Get(o, "scale")), alpha = (int)Get(o, "alpha") }).ToArray();
    }

    static object CaptureLoot()
    {
        var cases = new List<object>();
        foreach (int netId in NetIds)
        foreach (int seed in Enumerable.Range(0, 160).Concat(new[] { 461, 580, 592, 657, 747, 914, 956, 971, 1081 }))
        {
            bool fullDeath = seed % 4 == 0;
            bool lowLife = seed % 3 == 1, lowMana = seed % 3 == 2;
            int kills = seed % 7 == 0 ? 49 : seed % 7 == 1 ? 99 : seed % 7;
            var n = Spawn(netId);
            Set(n, "position", new Vector2(2190.75f, Floor*16 - (int)Get(n,"height") + 0.25f));
            Set(n, "life", 0);
            Pools();
            Set(player, "statLife", lowLife ? 60 : 100);
            Set(player, "statMana", lowMana ? 10 : 20);
            Call(banner, null, "Clear");
            int bannerId = BannerOf(n);
            ((int[])Get(banner, "killCount"))[bannerId] = kills;
            if (fullDeath) Call(npc, n, "PlayerInteraction", 0);
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var before = State(n);
            var beforeBanner = BannerState(bannerId);
            var trace = Observe(rng, () => Call(npc, n, fullDeath ? "checkDead" : "NPCLoot"));
            cases.Add(new { seed, netId, fullDeath, lowLife, lowMana, before, beforeBanner,
                after = State(n), afterBanner = BannerState(bannerId), drops = Items(), trace });
        }
        return cases;
    }

    static object CaptureStrikes()
    {
        var cases = new List<object>();
        foreach (int netId in NetIds)
        for (int id = 0; id < 20; ++id)
        {
            bool lethal = id % 5 == 4;
            bool crit = id % 4 == 3;
            bool visible = id % 6 != 0 && id != 19;
            int direction = id % 3 - 1;
            int damage = id < 8 ? 6 : id < 14 ? 13 : 48;
            float force = id % 4 == 0 ? 0 : id % 4 == 1 ? 3.75f : id % 4 == 2 ? 11f : 30f;
            var n = Spawn(netId);
            Set(n, "life", lethal ? 1 : (int)Get(n, "lifeMax"));
            Set(n, "velocity", new Vector2(id % 3 - 1.5f, id % 3 == 0 ? 0 : id % 3 == 1 ? -4f : 3.2f));
            Set(n, "direction", -1);
            Set(n, "directionY", -1);
            Set(n, "target", 0);
            Set(n, "oldPosition", (Vector2)Get(n,"position") + new Vector2(0.25f, 3f));
            ((float[])Get(n, "ai"))[0] = 1;
            ((float[])Get(n, "ai"))[3] = id % 2 == 0 ? 90 : 18;
            ((int[])Get(n, "immune"))[0] = 3;
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            Set(player, "statLife", 80);
            Set(player, "statMana", 10);
            Pools();
            Call(banner, null, "Clear");
            int bannerId = BannerOf(n);
            int seed = 214 + id * 11;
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

    static object CaptureContact()
    {
        var cases = new List<object>();
        foreach (int netId in NetIds)
        for (int id = 0; id < 12; ++id)
        {
            var n = Spawn(netId);
            var second = netId == 33 ? AddNpc(33, 2315, Floor * 16 - 12, 6) : null;
            if (netId == 33)
            {
                Set(n, "target", 0);
                Set(n, "velocity", new Vector2(id % 2 == 0 ? 6f : -6f, 0f));
                Set(second, "target", 0);
                Set(second, "velocity", new Vector2(-6f, 0f));
            }
            Set(player, "velocity", Vector2.Zero);
            Set(player, "statLife", 100);
            Set(player, "statMana", 20);
            Set(player, "statDefense", new[] { 0, 14, 28, 60 }[id % 4]);
            Set(player, "immune", false);
            Set(player, "immuneTime", 0);
            Set(player, "dead", false);
            Set(player, "lifeRegenTime", 55f);
            bool visible = id % 3 != 2;
            Set(main, "screenPosition", visible ? new Vector2(1750, 1980) : new Vector2(10, 40));
            int seed = 81 + id;
            var rng = New(random, seed);
            Set(main, "rand", rng);
            var impacts = new List<object>();
            void Impact(string phase, object actor)
            {
                Pools();
                var pos = (Vector2)Get(actor, "position");
                Set(player, "position", pos + new Vector2(id % 2 == 0 ? 6 : -11, 1));
                var before = ContactState();
                var beforeNpc = State(actor);
                var trace = Observe(rng, () => Call(player.GetType(), player, "Update_NPCCollision"));
                impacts.Add(new { phase, before, beforeNpc, after = ContactState(), afterNpc = State(actor), trace, dust = Dust() });
            }
            Impact("first", n);
            if (netId == 33)
            {
                Call(npc, n, "UpdateNPC", (int)Get(n, "whoAmI"));
                Impact("same-immune", n);
                Impact("other-immune", second);
                int time = (int)Get(player, "immuneTime");
                for (int tick = 1; tick < time; tick++) Call(player.GetType(), player, "UpdateImmunity");
                Impact("one-left", n);
                Call(player.GetType(), player, "UpdateImmunity");
                Impact(id % 2 == 0 ? "same-expired" : "other-expired", id % 2 == 0 ? n : second);
            }
            cases.Add(new { seed, netId, visible, impacts });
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

    static object CaptureWeapons()
    {
        var cases = new List<object>();
        var projectile = Type("Terraria.Projectile");
        var items = (IDictionary)Get(Type("Terraria.ID.ContentSamples"), "ItemsByType");
        foreach (string weapon in new[] { "sword", "arrow" })
        foreach (string gate in new[] { "normal", "miss", "target-immune", "target-immune-multi",
            "untargetable", "not-chaseable", "wall" })
        {
            if (weapon == "sword" && gate == "target-immune-multi") continue;
            var n = Spawn(33);
            var np = (Vector2)Get(n, "position");
            Set(n, "target", 0);
            Set(n, "velocity", new Vector2(-6, 0));
            if (gate == "not-chaseable") Set(n, "chaseable", false);
            if (gate == "untargetable") Set(n, "dontTakeDamage", true);
            if (gate.StartsWith("target-immune")) ((int[])Get(n, "immune"))[0] = 12;
            Set(player, "position", np + new Vector2(-36, -14));
            Set(player, "statLife", 70);
            Set(player, "statMana", 10);
            Set(player, "attackCD", 0);
            Set(player, "itemAnimation", 18);
            Set(player, "direction", 1);
            Array.Clear((int[])Get(player, "meleeNPCHitCooldown"));
            var grid = (Array)Get(main, "tile");
            var tileType = Type("Terraria.Tile");
            for (int y = Floor - 6; y < Floor; y++)
            {
                var t = grid.GetValue(136, y);
                Call(tileType, t, "active", gate == "wall");
                Set(t, "type", PinkDungeonBrick);
            }
            Pools();
            Call(banner, null, "Clear");
            int bannerId = BannerOf(n);
            ((int[])Get(banner, "killCount"))[bannerId] = 49;
            var rng = New(random, 17);
            Set(main, "rand", rng);
            var hurtbox = (Rectangle)Prop(n, "Hitbox");
            if (gate == "miss") hurtbox.Offset(100, 0);
            var before = State(n);
            object shot = null;
            var trace = Observe(rng, () =>
            {
                if (weapon == "sword")
                {
                    var sword = Call(Type("Terraria.Item"), items[24], "Clone");
                    ((Array)Get(player, "inventory")).SetValue(sword, 0);
                    Call(player.GetType(), player, "ItemCheck_MeleeHitNPCs", sword, hurtbox,
                         (int)Get(sword, "damage"), (float)Get(sword, "knockBack"));
                }
                else
                {
                    shot = New(projectile);
                    Call(projectile, shot, "SetDefaults", 1);
                    Set(shot, "owner", 0);
                    Set(shot, "whoAmI", 15);
                    Set(shot, "active", true);
                    Set(shot, "damage", 5);
                    if (gate == "target-immune-multi")
                    {
                        Set(shot, "maxPenetrate", 2);
                        Set(shot, "penetrate", 2);
                    }
                    Set(shot, "velocity", new Vector2(7, 0));
                    Set(shot, "position", new Vector2(hurtbox.Center.X - 2, hurtbox.Center.Y - 2));
                    ((Array)Get(main, "projectile")).SetValue(shot, 15);
                    Call(projectile, shot, "Damage");
                }
            });
            bool canSee = (bool)Call(player.GetType(), player, "CanHit", n);
            cases.Add(new { weapon, gate, canSee, before, after = State(n), trace, dust = Dust(), drops = Items(),
                banner = BannerState(bannerId), projectileActive = shot == null ? (bool?)null : (bool)Get(shot, "active") });
        }
        return cases;
    }

    static object CaptureSurvival()
    {
        var cases = new List<object>();
        foreach (bool kill in new[] { false, true })
        {
            var caster = Spawn(32);
            Set(player, "position", new Vector2(2140, Floor * 16 - 42));
            Set(player, "statLife", 60);
            Set(player, "statMana", 10);
            Pools();
            Call(banner, null, "Clear");
            var rng = New(random, 251);
            Set(main, "rand", rng);
            var ai = (float[])Get(caster, "ai");
            var spheres = new List<object>();
            for (int i = 0; i < 2; ++i)
            {
                ai[0] = 103;
                ai[1] = 26;
                Call(npc, caster, "UpdateNPC", (int)Get(caster, "whoAmI"));
                var children = Npcs.Cast<object>().Where(n => (int)Get(n, "type") == 33 &&
                    (bool)Get(n, "active") && !spheres.Contains(n)).ToArray();
                if (children.Length != 1) throw new InvalidOperationException("Expected one actual water sphere");
                var child = children[0];
                spheres.Add(child);
                Call(npc, child, "UpdateNPC", (int)Get(child, "whoAmI"));
            }
            var before = spheres.Select(State).ToArray();
            var death = Observe(rng, () =>
            {
                if (kill) Call(npc, caster, "StrikeNPC_Inner", 100, 0f, 1, false, false, 0);
            });
            var afterDeath = spheres.Select(State).ToArray();
            var casterAfter = State(caster);
            var drops = Items();
            rng = New(random, 837);
            Set(main, "rand", rng);
            var frames = new List<object>();
            for (int tick = 0; tick < 8; tick++)
            {
                var trace = Observe(rng, () =>
                {
                    foreach (var child in spheres) Call(npc, child, "UpdateNPC", (int)Get(child, "whoAmI"));
                });
                frames.Add(new { trace, nodes = spheres.Select(State).ToArray() });
            }
            cases.Add(new { kill, before, afterDeath, casterAfter, death, drops, frames });
        }
        return cases;
    }

    static List<object> lights, spriteDraws;
    static Color fixtureLight = new Color(96, 128, 192, 255);

    public static void RecordLight(int x, int y, float r, float g, float b)
    {
        lights?.Add(new { x, y, rgb = new[] { U(r), U(g), U(b) } });
    }

    public static Color FixtureLight(int x, int y) => fixtureLight;

    static int[] Rgba(Color c) => new[] { (int)c.R, c.G, c.B, c.A };

    public static void CaptureSprite(SpriteBatch batch, Texture2D texture, Vector2 position, Rectangle? source,
        Color color, float rotation, Vector2 origin, float scale, SpriteEffects effects, float depth)
    {
        var r = source.GetValueOrDefault(new Rectangle(0, 0, texture.Width, texture.Height));
        spriteDraws?.Add(new { position = Vec(position), source = new[] { r.X, r.Y, r.Width, r.Height },
            rgba = Rgba(color), rotation = U(rotation), origin = Vec(origin), scale = U(scale),
            effects = (int)effects, depth = U(depth) });
    }

    static object Particle(object d, int slot)
    {
        var frame = (Rectangle)Get(d, "frame");
        var colors = new[] { Color.White, new Color(32, 64, 128, 255), new Color(3, 7, 11, 25) };
        return new { slot, type = (int)Get(d, "type"), active = (bool)Get(d, "active"),
            position = Vec(Get(d, "position")), velocity = Vec(Get(d, "velocity")),
            scale = U((float)Get(d, "scale")), rotation = U((float)Get(d, "rotation")),
            fadeIn = U((float)Get(d, "fadeIn")), alpha = (int)Get(d, "alpha"),
            noGravity = (bool)Get(d, "noGravity"), noLight = (bool)Get(d, "noLight"),
            noLightEmittance = (bool)Get(d, "noLightEmittance"), firstFrame = (bool)Get(d, "firstFrame"),
            frame = new[] { frame.X, frame.Y, frame.Width, frame.Height },
            color = Rgba((Color)Get(d, "color")),
            rgba = colors.Select(c => Rgba((Color)Call(d.GetType(), d, "GetAlpha", c))).ToArray() };
    }

    static object CaptureParticles()
    {
        var cases = new List<object>();
        var dust = Type("Terraria.Dust");
        foreach (string source in new[] { "ambient", "teleport", "trail", "impact", "fire6" })
        {
            var n = Spawn(source == "trail" || source == "impact" ? 33 : 32);
            Pools();
            Set(main, "gamePaused", false);
            Set(main, "maxDustToDraw", 6000);
            Set(dust, "dCount", 0f);
            var rng = New(random, 732);
            Set(main, "rand", rng);
            if (source == "teleport")
            {
                ((float[])Get(n, "ai"))[2] = 143;
                ((float[])Get(n, "ai"))[3] = Floor;
            }
            if (source == "trail" || source == "impact")
            {
                Set(n, "target", 0);
                Set(n, "velocity", new Vector2(5.9f, -1.1f));
            }
            if (source == "impact") Set(n, "life", 0);
            var enemyBefore = State(n);
            var birth = Observe(rng, () =>
            {
                if (source == "impact")
                {
                    Call(npc, n, "HitEffect", 1, 6d);
                }
                else if (source == "fire6")
                {
                    for (int i = 0; i < 16; ++i)
                    {
                        int slot = (int)Call(dust, null, "NewDust", (Vector2)Get(n, "position"), 18, 40, 6,
                            0f, 0f, 100, default(Color), 2.5f);
                        var d = ((Array)Get(main, "dust")).GetValue(slot);
                        Set(d, "noGravity", true);
                        Set(d, "velocity", (Vector2)Get(d, "velocity") * 3f);
                    }
                }
                else
                {
                    Call(npc, n, "AI");
                    if (source == "ambient" && !((Array)Get(main, "dust")).Cast<object>().Any(d => (bool)Get(d, "active")))
                        Call(npc, n, "AI");
                }
            });
            var all = (Array)Get(main, "dust");
            var selected = Enumerable.Range(0, all.Length).Where(i => (bool)Get(all.GetValue(i), "active")).ToArray();
            var initial = selected.Select(i => Particle(all.GetValue(i), i)).ToArray();
            var frames = new List<object>();
            for (int tick = 1; tick <= 180; tick++)
            {
                lights = new List<object>();
                var trace = Observe(rng, () => Call(dust, null, "UpdateDust"));
                frames.Add(new { tick, nodes = selected.Select(i => Particle(all.GetValue(i), i)).ToArray(),
                    lights, trace, density = U((float)Get(dust, "dCount")) });
                if (selected.All(i => !(bool)Get(all.GetValue(i), "active"))) break;
            }
            cases.Add(new { source, enemyBefore, birth, initial, frames });
        }
        return cases;
    }

    static object CaptureNpcDraw()
    {
        var cases = new List<object>();
        var batch = (SpriteBatch)RuntimeHelpers.GetUninitializedObject(typeof(SpriteBatch));
        GC.SuppressFinalize(batch);
        foreach (int id in NetIds)
        foreach (int direction in new[] { -1, 1 })
        foreach (float vertical in new[] { 0f, -1.25f, 2.5f })
        foreach (float charge in new[] { 0f, 25f })
        foreach (float scale in new[] { 0.75f, 1f, 1.3f })
        {
            var n = Spawn(id);
            Set(n, "position", new Vector2(2190.75f, Floor * 16 - (int)Get(n, "height") + 0.25f));
            Set(n, "direction", direction);
            Set(n, "spriteDirection", direction);
            Set(n, "velocity", new Vector2(0f, vertical));
            Set(n, "gfxOffY", vertical == 0 ? 3.5f : -2.25f);
            Set(n, "rotation", 0.17f);
            Set(n, "scale", scale);
            ((float[])Get(n, "ai"))[1] = charge;
            Call(npc, n, "FindFrame");
            var screen = new Vector2(1750.25f, 1980.5f);
            spriteDraws = new List<object>();
            var before = State(n);
            Call(main, mainInstance, "DrawNPCDirect", batch, n, false, screen);
            cases.Add(new { id, direction, vertical = U(vertical), charge = U(charge), before,
                screen = Vec(screen), texture = id == 32 ? new[] { 40, 336 } : new[] { 16, 16 },
                light = Rgba(fixtureLight), draws = spriteDraws });
        }
        return cases;
    }

    static object CaptureBanners()
    {
        var cases = new List<object>();
        foreach (int netId in NetIds)
        foreach (int kills in new[] { 0, 48, 49, 50, 99, 149 })
        foreach (int claimable in new[] { 0, 1, 9998, 9999 })
        foreach (bool fresh in new[] { false, true })
        {
            var n = Spawn(netId);
            int id = BannerOf(n);
            Call(banner, null, "Clear");
            ((int[])Get(banner, "killCount"))[id] = kills;
            var claims = (Array)Get(banner, "claimableBanners");
            claims.SetValue(Convert.ChangeType(claimable, claims.GetType().GetElementType()), id);
            ((bool[])Get(banner, "newBanner"))[id] = fresh;
            var before = BannerState(id);
            Call(npc, n, "PlayerInteraction", 0);
            var rng = New(random, 15);
            Set(main, "rand", rng);
            var trace = Observe(rng, () => Call(npc, n, "CountKillForBannersAndDropThem"));
            cases.Add(new { netId, before, after = BannerState(id), trace });
        }
        return cases;
    }
}
