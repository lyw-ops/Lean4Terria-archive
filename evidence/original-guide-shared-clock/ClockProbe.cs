using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;

static class ClockProbe
{
    const BindingFlags Flags = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Instance | BindingFlags.Static;
    static Assembly game;
    static Type main, item, itemSlot;
    static Array inventory;
    static object player, triggers;
    static Type Type(string name) => game.GetType(name, true);
    static FieldInfo Field(Type type, string name) => type.GetField(name, Flags) ?? throw new MissingFieldException(name);
    static object Get(Type type, string name) => Field(type, name).GetValue(null);
    static object Get(object value, string name) => Field(value.GetType(), name).GetValue(value);
    static void Set(Type type, string name, object value) => Field(type, name).SetValue(null, value);
    static void Set(object target, string name, object value) => Field(target.GetType(), name).SetValue(target, value);
    static object New(Type type) => Activator.CreateInstance(type, true);
    static object Call(Type type, object target, string name, params object[] args) =>
        type.InvokeMember(name, Flags | BindingFlags.InvokeMethod | BindingFlags.OptionalParamBinding, null, target, args);
    static object Invoke(object target, string name, params object[] args) => Call(target.GetType(), target, name, args);

    static object MakeItem(int type, int count)
    {
        var result = New(item);
        if (type != 0)
        {
            Invoke(result, "SetDefaults", type);
            Set(result, "stack", count);
        }
        return result;
    }

    static object Stack(object value) => new {
        type = (int)Get(value, "type"), count = (int)Get(value, "stack"),
        prefix = Convert.ToInt32(Get(value, "prefix")), favorite = (bool)Get(value, "favorited") };

    static object Clock() => new {
        cooldown = (int)Get(main, "stackSplit"), delay = (int)Get(main, "stackDelay"),
        draws = (int)Get(main, "stackCounter"), accelerations = (int)Get(main, "timesTriedToFastStack"),
        extra = (int)Get(main, "superFastStack") };

    static object Snapshot() => new {
        clock = Clock(), guide = Stack(Get(main, "guideItem")), mouse = Stack(Get(main, "mouseItem")),
        bag = Stack(inventory.GetValue(0)) };

    static void Reset()
    {
        foreach (string field in new[] { "stackSplit", "stackCounter", "timesTriedToFastStack", "superFastStack" })
            Set(main, field, 0);
        Set(main, "quickCraftStackSplit", false);
        Set(main, "stackDelay", 7);
        Set(main, "guideItem", MakeItem(9, 9000));
        Set(main, "mouseItem", MakeItem(0, 0));
        inventory.SetValue(MakeItem(9, 9000), 0);
        Set(main, "InGuideCraftMenu", true);
        Set(main, "playerInventory", true);
    }

    static void Mouse(bool left, bool right)
    {
        Set(main, "mouseLeft", left);
        Set(main, "mouseRight", right);
        Set(main, "mouseLeftRelease", true);
        Set(main, "mouseRightRelease", true);
        Invoke(triggers, "set_MouseLeft", left);
        Invoke(triggers, "set_MouseRight", right);
        Invoke(triggers, "set_Grapple", false);
    }

    static object Step(int tick, string action, bool left, bool right)
    {
        Mouse(left, right);
        if (action == "recipe")
        {
            Set(main, "focusRecipe", 1);
            Set(main, "numAvailableRecipes", 2);
            ((int[])Get(main, "availableRecipe"))[0] = 0;
            ((int[])Get(main, "availableRecipe"))[1] = 1;
        }
        var before = Snapshot();
        Call(main, null, "ProbeBeginDrawClock");
        var beforeUi = Snapshot();
        switch (action)
        {
            case "guide":
                var slots = Array.CreateInstance(item, 1);
                slots.SetValue(Get(main, "guideItem"), 0);
                Call(itemSlot, null, "RightClick", slots, 7, 0);
                Set(main, "guideItem", slots.GetValue(0));
                break;
            case "bag":
                Call(itemSlot, null, "RightClick", inventory, 0, 0);
                break;
            case "recipe":
                Call(main, null, "HoverOverCraftingItemButton", 0);
                break;
        }
        var afterUi = Snapshot();
        Call(main, null, "ProbeEndDrawClock");
        return new { tick, action, left, right, before, beforeUi, afterUi, after = Snapshot() };
    }

    static object Trace(string name, int frames)
    {
        Reset();
        var initial = Snapshot();
        var rows = new List<object>();
        bool paused = false;
        for (int tick = 0; tick < frames; ++tick)
        {
            string action = name == "switch" && tick >= 200 && tick < 360 ? "bag" : "guide";
            bool left = false, right = true;
            if (name == "release" && (tick == 220 || tick == 221 || tick == 260))
            {
                action = "away";
                right = false;
            }
            if (name == "pause" && !paused && (int)Get(main, "stackSplit") == 1 && (int)Get(main, "superFastStack") >= 3)
            {
                action = "away";
                paused = true;
            }
            if (name == "recipe" && tick == 35)
            {
                action = "recipe";
                left = true;
                right = false;
            }
            rows.Add(Step(tick, action, left, right));
        }
        return new { name, initial, rows };
    }

    static void Main(string[] args)
    {
        string root = AppContext.BaseDirectory;
        AssemblyLoadContext.Default.Resolving += (context, assembly) => {
            string file = Path.Combine(root, assembly.Name + ".dll");
            return File.Exists(file) ? context.LoadFromAssemblyPath(file) : null;
        };
        game = AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root, "Terraria.exe"));
        Set(Type("Terraria.Program"), "SavePath", Path.Combine(root, "save"));
        main = Type("Terraria.Main");
        item = Type("Terraria.Item");
        itemSlot = Type("Terraria.UI.ItemSlot");
        var instance = RuntimeHelpers.GetUninitializedObject(main);
        GC.SuppressFinalize(instance);
        Set(main, "instance", instance);
        Set(main, "rand", Activator.CreateInstance(Type("Terraria.Utilities.UnifiedRandom"), 732));
        Call(main, null, "Initialize_TileAndNPCData1");
        Set(main, "myPlayer", 0);
        Set(main, "netMode", 0);
        Set(main, "dedServ", false);
        player = New(Type("Terraria.Player"));
        ((Array)Get(main, "player")).SetValue(player, 0);
        Set(player, "whoAmI", 0);
        inventory = (Array)Get(player, "inventory");
        triggers = Get(Get(Type("Terraria.GameInput.PlayerInput"), "Triggers"), "Current");
        var recipes = (Array)Get(main, "recipe");
        var recipe = New(Type("Terraria.Recipe"));
        Set(recipe, "createItem", MakeItem(9, 1));
        recipes.SetValue(recipe, 0);
        var secondRecipe = New(Type("Terraria.Recipe"));
        Set(secondRecipe, "createItem", MakeItem(8, 3));
        recipes.SetValue(secondRecipe, 1);
        ((int[])Get(main, "availableRecipe"))[0] = 0;
        ((int[])Get(main, "availableRecipe"))[1] = 1;
        Set(main, "numAvailableRecipes", 2);
        Set(main, "focusRecipe", 0);
        var traces = new[] { Trace("switch", 500), Trace("release", 360), Trace("pause", 400), Trace("recipe", 110) };
        using var output = new FileStream(args[0], FileMode.CreateNew);
        JsonSerializer.Serialize(output, new { desktopSha256 = args[1], traces });
    }
}
