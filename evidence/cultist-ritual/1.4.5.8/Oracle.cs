using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Utilities;
using Terraria.GameContent.Events;
using G = Terraria.Main;

static class Oracle {
    static int B(bool b) => b ? 1 : 0;
    static void Main(string[] args) { Program.SavePath=args[1]; Run(args[0]); }
    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string path) {
        const int W=180,H=300,x=64,y=80;
        G.rand=new UnifiedRandom(17); G.dedServ=true; G.netMode=0; G.myPlayer=0;
        for(int i=0;i<G.dust.Length;i++) G.dust[i]=new Dust();
        for(int i=0;i<G.gore.Length;i++) G.gore[i]=new Gore();
        for(int i=0;i<G.npc.Length;i++) G.npc[i]=new NPC();
        for(int i=0;i<G.player.Length;i++) G.player[i]=new Player();
        for(int i=0;i<G.projectile.Length;i++) G.projectile[i]=new Projectile();
        foreach(int n in new[]{1,2})
            typeof(G).GetMethod("Initialize_TileAndNPCData"+n,BindingFlags.Static|BindingFlags.NonPublic).Invoke(null,null);
        G.maxTilesX=W; G.maxTilesY=H; G.tile=new Tile[W,H]; G.worldSurface=60; G.rockLayer=120;
        for(int col=0;col<W;col++) for(int row=0;row<H;row++) G.tile[col,row]=new Tile();
        G.dungeonX=x; G.dungeonY=y;
        var p = G.player[0]; p.width=20; p.height=42;
        void put(int col,int row,int type) {
            var t=G.tile[col,row]; t.active(type!=0); t.type=(ushort)type; t.frameX=t.frameY=0;
        }
        void reset() {
            for(int col=x-12;col<=x+12;col++) for(int row=y-17;row<=y+8;row++) put(col,row,0);
        }
        int[] offsets={-10,-6,6,10};
        using(var f=File.CreateText(path)) {
            for(int n=0;n<256;n++){
                reset();
                for(int j=0;j<offsets.Length;j++) {
                    int col=x+offsets[j], floor=y-12+(n/(j+1)+7*j)%17;
                    if((n+j*13)%19==0) continue;
                    put(col,floor, (n+j)%3==0?19:1);
                    if((n+j)%3==1) put(col-1,floor-1,1);
                    if((n+j)%7==0) put(col+1,floor-2,1);
                    if((n+j)%8==0 && floor+4<=y+4) put(col,floor+4,1);
                }
                bool ok=CultistRitual.CheckFloor(new Vector2(x*16+8,y*16-99),out var floors);
                f.Write($"F,{n},{B(ok)}");
                if(ok) foreach(var pos in floors) f.Write($",{pos.X},{pos.Y}");
                f.WriteLine();
            }
            for(int n=0;n<512;n++) {
                reset(); foreach(var e in G.npc) e.active=false;
                for(int j=0;j<offsets.Length;j++) if(j!=3 || (n&128)==0) put(x+offsets[j],y,j==1?19:1);
                if((n&64)!=0) put(x,y-7,1);
                G.hardMode=(n&1)!=0; NPC.downedGolemBoss=(n&2)!=0; NPC.downedBoss3=(n&4)!=0;
                CultistRitual.delay=(n&8)!=0?10:0; G.npc[0].active=(n&16)!=0; G.npc[0].type=437;
                p.active=(n&256)!=0; p.position=new Vector2(x*16,y*16);
                bool force=(n&32)!=0;
                bool ok=CultistRitual.TrySpawning(x,y,force);
                f.Write($"S,{n},{B(ok)}");
                if(ok) {
                    var tablet=G.npc[G.npc[0].active && (n&16)!=0?1:0];
                    f.Write($",{(int)tablet.Center.X},{(int)tablet.Bottom.Y}");
                }
                f.WriteLine();
            }
            p.active=true;
            for(int n=0;n<288;n++){
                p.position=new Vector2(x*16+8+(n%72-36)*32 + (n%3)*.25f,y*16+(n/72-2)*720 + ((n%5)-2)*.25f);
                bool visible=WorldGen.PlayerLOS(x-6,y)||WorldGen.PlayerLOS(x+6,y);
                f.WriteLine($"P,{n},{B(visible)}");
            }
            G.dungeonX=-1; p.active=false;
            foreach(var e in G.npc)e.active=false;
            foreach(int delay in new[]{-3700,0,1,600,86400})
            foreach(int recheck in new[]{-1,0,1,600,3600})
            foreach(int rate in new[]{0,1,60,1800,86401})
            for(int d=0;d<2;d++) {
                G.invasionType=d;
                G.dayRate=rate; CultistRitual.delay=delay; CultistRitual.recheck=recheck;
                CultistRitual.UpdateTime();
                f.WriteLine($"C,{delay},{recheck},{rate},{d},{CultistRitual.delay},{CultistRitual.recheck}");
            }
        }
    }
}
