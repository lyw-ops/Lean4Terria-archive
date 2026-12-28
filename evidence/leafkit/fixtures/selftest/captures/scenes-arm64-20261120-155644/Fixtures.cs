using System;
using System.Collections.Generic;
using System.Linq;

// leafkit shared fixtures (C# side). Compiled into every probe together with ProbeHost.cs (partial class Probe).
// A fixture is built from a descriptor {"scene": name, "w", "h", "surface", "rock", "seed"} that the probe copies into
// the case's "in"; LeafkitFixtures/World.lean builds the same tiles from the same descriptor, and both sides compute
// TilesChecksum (FNV-1a 64 over the semantic tile fields, row-major), so a replay can assert it rebuilt the
// original's world exactly. Tiles are unframed (frameX = frameY = 0) unless a leaf frames them itself.
//
// Scenes: flat (dirt below a grass surface row, stone below `rock`), pool (flat + water pool 10 wide 4 deep at
// x = w/2 - 30), house (flat + 10x6 wooden room with wood walls and a 3-high door gap on both sides at x = w/2 + 10),
// cave (flat + 12x6 air pocket at y = rock + 5, x = w/2 - 6).
static partial class Probe
{
    public const ushort Dirt = 0, Stone = 1, Grass = 2, Wood = 30;
    public const ushort WoodWall = 4;

    public static Dictionary<string, object> Scene(string name, int w = 200, int h = 150, int surface = 60, int rock = 90, int seed = 42)
    {
        var d = new Dictionary<string, object> { ["scene"] = name, ["w"] = (long)w, ["h"] = (long)h, ["surface"] = (long)surface,
                                                 ["rock"] = (long)rock, ["seed"] = (long)seed };
        BuildScene(d);
        d["tilesChecksum"] = TilesChecksum().ToString();
        return d;
    }

    public static void BuildScene(Dictionary<string, object> d)
    {
        int w = I(d["w"]), h = I(d["h"]), surface = I(d["surface"]), rock = I(d["rock"]), seed = I(d["seed"]);
        var main = T("Terraria.Main"); var tileT = T("Terraria.Tile");
        SF("Terraria.Main", "maxTilesX", w); SF("Terraria.Main", "maxTilesY", h);
        var tiles = Array.CreateInstance(tileT, w, h);
        for (int x = 0; x < w; x++) for (int y = 0; y < h; y++) tiles.SetValue(Activator.CreateInstance(tileT), x, y);
        Field(main, "tile").SetValue(null, tiles);
        SF("Terraria.Main", "worldSurface", (double)surface); SF("Terraria.Main", "rockLayer", (double)rock);
        SF("Terraria.Main", "spawnTileX", w / 2); SF("Terraria.Main", "spawnTileY", surface);
        SF("Terraria.Main", "leftWorld", 0f); SF("Terraria.Main", "rightWorld", w * 16f);
        SF("Terraria.Main", "topWorld", 0f); SF("Terraria.Main", "bottomWorld", h * 16f);
        SF("Terraria.Main", "rand", New(T("Terraria.Utilities.UnifiedRandom"), seed));
        for (int x = 0; x < w; x++)
            for (int y = surface; y < h; y++)
                Put(x, y, y == surface ? Grass : y >= rock ? Stone : Dirt);
        var scene = (string)d["scene"];
        if (scene == "pool")
            for (int x = w / 2 - 30; x < w / 2 - 20; x++)
                for (int y = surface; y < surface + 4; y++) { Clear(x, y); Liquid(x, y, 255, 0); }
        else if (scene == "house")
        {
            int x0 = w / 2 + 10, y0 = surface - 6;
            for (int x = x0; x < x0 + 10; x++)
                for (int y = y0; y < surface; y++)
                {
                    bool edge = x == x0 || x == x0 + 9 || y == y0;
                    bool door = (x == x0 || x == x0 + 9) && y >= surface - 3;
                    if (edge && !door) Put(x, y, Wood);
                    if (!edge) Wall(x, y, WoodWall);
                }
        }
        else if (scene == "cave")
            for (int x = w / 2 - 6; x < w / 2 + 6; x++)
                for (int y = rock + 5; y < rock + 11; y++) Clear(x, y);
        else if (scene != "flat") throw new ArgumentException("unknown fixture scene " + scene);
    }

    public static object TileAt(int x, int y) => ((Array)SF("Terraria.Main", "tile")).GetValue(x, y);
    static void Call(object t, string m, params object[] a) =>
        t.GetType().GetMethod(m, a.Select(v => v.GetType()).ToArray()).Invoke(t, a);
    static void Put(int x, int y, ushort type) { var t = TileAt(x, y); Call(t, "active", true); S(t, "type", type); }
    static void Clear(int x, int y) { var t = TileAt(x, y); Call(t, "ClearEverything"); }
    static void Wall(int x, int y, ushort wall) { S(TileAt(x, y), "wall", wall); }
    static void Liquid(int x, int y, byte amount, int kind) { var t = TileAt(x, y); S(t, "liquid", amount); Call(t, "liquidType", kind); }

    /// FNV-1a 64 over, per tile (x-major then y): active, type, wall, liquid, liquidType, slope, halfBrick,
    /// frameX, frameY, actuator, inActive, wire bits — each as little-endian bytes (bool = 1 byte).
    public static ulong TilesChecksum()
    {
        var tiles = (Array)SF("Terraria.Main", "tile");
        int w = tiles.GetLength(0), h = tiles.GetLength(1);
        ulong hsh = 14695981039346656037UL;
        void B(int b) { hsh ^= (byte)b; hsh *= 1099511628211UL; }
        void U16(int v) { B(v & 0xff); B((v >> 8) & 0xff); }
        for (int x = 0; x < w; x++)
            for (int y = 0; y < h; y++)
            {
                var t = tiles.GetValue(x, y);
                bool M(string n) => (bool)t.GetType().GetMethod(n, Type.EmptyTypes).Invoke(t, null);
                byte MB(string n) => (byte)t.GetType().GetMethod(n, Type.EmptyTypes).Invoke(t, null);
                B(M("active") ? 1 : 0); U16(Convert.ToInt32(G(t, "type"))); U16(Convert.ToInt32(G(t, "wall")));
                B(Convert.ToInt32(G(t, "liquid"))); B(MB("liquidType")); B(MB("slope")); B(M("halfBrick") ? 1 : 0);
                U16(Convert.ToInt32(G(t, "frameX")) & 0xffff); U16(Convert.ToInt32(G(t, "frameY")) & 0xffff);
                B(M("actuator") ? 1 : 0); B(M("inActive") ? 1 : 0);
                B((M("wire") ? 1 : 0) | (M("wire2") ? 2 : 0) | (M("wire3") ? 4 : 0) | (M("wire4") ? 8 : 0));
            }
        return hsh;
    }

    /// The standard character: a default-constructed Player in slot Main.myPlayer, standing on the surface at the
    /// spawn tile (feet on top of the surface row), facing right, full 100 life / 20 mana, default inventory.
    public static Dictionary<string, object> StandardPlayer()
    {
        var p = New(T("Terraria.Player"));
        int my = I(SF("Terraria.Main", "myPlayer"));
        ((Array)SF("Terraria.Main", "player")).SetValue(p, my);
        S(p, "whoAmI", my); S(p, "active", true);
        int sx = I(SF("Terraria.Main", "spawnTileX")), sy = I(SF("Terraria.Main", "spawnTileY"));
        int width = I(G(p, "width")), height = I(G(p, "height"));
        var vec = Field(T("Terraria.Entity"), "position").FieldType;     // FNA Vector2
        var pos = Activator.CreateInstance(vec, sx * 16f + 8f - width / 2f, sy * 16f - (float)height);
        S(p, "position", pos); S(p, "direction", 1);
        S(p, "statLifeMax", 100); S(p, "statLife", 100); S(p, "statManaMax", 20); S(p, "statMana", 20);
        var v = G(p, "position");
        return new Dictionary<string, object> { ["player"] = "standard", ["slot"] = (long)my,
            ["x"] = (long)Bits((float)G(v, "X")), ["y"] = (long)Bits((float)G(v, "Y")), ["width"] = (long)width, ["height"] = (long)height,
            ["statLifeMax"] = 100L, ["statManaMax"] = 20L, ["direction"] = 1L };
    }
}
