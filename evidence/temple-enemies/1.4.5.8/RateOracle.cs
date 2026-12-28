using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Utilities;
using G = Terraria.Main;

static class RateOracle {
    static void Main(string[] args) { Program.SavePath = args[1]; Run(args[0]); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string output) {
        G.dedServ=true;
        G.rand=new UnifiedRandom(42);
        for(int i=0;i<G.dust.Length;i++) G.dust[i]=new Dust();
        for(int i=0;i<G.player.Length;i++) G.player[i]=new Player();
        for(int i=0;i<G.npc.Length;i++) G.npc[i]=new NPC();
        G.worldSurface=44; G.maxTilesX=64; G.maxTilesY=1000;
        G.tile=new Tile[64,1000];
        for (int x=0;x<64;x++) for(int y=0;y<1000;y++) G.tile[x,y]=new Tile();
        var p=G.player[0]; p.active=true;
        var fn=typeof(NPC.Spawner).GetMethod("GetSpawnRate",BindingFlags.Instance|BindingFlags.NonPublic);
        using(var f=File.CreateText(output))
        for(int hard=0;hard<2;hard++) for(int layer=0;layer<3;layer++) for(int jungle=0;jungle<2;jungle++)
        for(int pop=0;pop<32;pop++){
            G.hardMode=hard!=0;
            G.rockLayer=layer==0?235:95;
            p.position=new Vector2(480,layer==2?3900:2016);
            p.nearbyActiveNPCs=pop/2f;
            var s=new NPC.Spawner{pX=30,pY=140,ZoneLihzhardTemple=true,ZoneJungle=jungle!=0};
            object[] arguments={p,0,0};
            fn.Invoke(s,arguments);
            f.WriteLine($"{hard},{(layer==2?1:0)},{(layer!=0?1:0)},{jungle},{pop},{arguments[1]},{(int)arguments[2]*2}");
        }
    }
}
