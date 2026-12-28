using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using Terraria;
using Terraria.GameContent.ItemDropRules;
using G = Terraria.Main;

static class LootOracle {
    static void Main(string[] args) { Program.SavePath = args[1]; Run(args[0]); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string output) {
        G.dedServ=true;
        G.rand=new Terraria.Utilities.UnifiedRandom(42);
        for(int i=0;i<G.dust.Length;i++) G.dust[i]=new Dust();
        for(int i=0;i<G.gore.Length;i++) G.gore[i]=new Gore();
        for(int i=0;i<G.player.Length;i++) G.player[i]=new Player();
        for(int i=0;i<G.npc.Length;i++) G.npc[i]=new NPC();
        foreach(int n in new[]{1,2})
            typeof(G).GetMethod("Initialize_TileAndNPCData"+n,BindingFlags.Static|BindingFlags.NonPublic)
                .Invoke(null,null);
        var db=new ItemDropDatabase(); db.Populate();
        using(var f=File.CreateText(output)) foreach(int type in new[]{198,199,226}) {
            f.WriteLine(type);
            foreach (var rule in db.GetRulesForNPCID(type,false)) {
                f.Write(rule.GetType().Name);
                foreach(var field in rule.GetType().GetFields()) {
                    var val=field.GetValue(rule);
                    if (val is int || val is string) f.Write($" {field.Name}={val}");
                }
                f.WriteLine();
            }
        }
    }
}
