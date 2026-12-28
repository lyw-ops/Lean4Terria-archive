using System;
using System.IO;
using System.Reflection;
using System.Runtime.CompilerServices;
using Microsoft.Xna.Framework;
using Terraria;
using Terraria.Utilities;
using G = Terraria.Main;

static class Oracle
{
    static int Bits(float n) => BitConverter.ToInt32(BitConverter.GetBytes(n), 0);
    static long Bits(double n) => BitConverter.DoubleToInt64Bits(n);
    static int Bit(bool b) => b ? 1 : 0;

    static string State(NPC e) => string.Join(",", new long[] {
        e.type, Bits(e.position.X), Bits(e.position.Y), Bits(e.velocity.X), Bits(e.velocity.Y),
        Bits(e.oldPosition.X), Bits(e.oldVelocity.X), Bits(e.oldVelocity.Y), e.life,
        e.direction, e.directionY, e.spriteDirection, Bit(e.collideX), Bit(e.collideY),
        (int)e.ai[0], (int)e.ai[1], (int)e.ai[2], (int)e.ai[3], e.frame.Y,
        Bits(e.frameCounter), Bits(e.rotation), e.timeLeft, Bit(e.wet),
        Bits(e.gfxOffY), Bits(e.stepSpeed), Bit(e.justHit), Bit(e.active)
    });

    static void Main(string[] args) { Program.SavePath = args[1]; Run(args[0]); }

    [MethodImpl(MethodImplOptions.NoInlining)]
    static void Run(string path)
    {
        const int W=180, H=320, floor=94;
        G.rand=new UnifiedRandom(120509);
        G.dedServ=true; G.netMode=0; G.myPlayer=0;
        for (int i=0;i<G.dust.Length;i++) G.dust[i]=new Dust();
        for (int i=0;i<G.gore.Length;i++) G.gore[i]=new Gore();
        for (int i=0;i<G.player.Length;i++) G.player[i]=new Player();
        for (int i=0;i<G.npc.Length;i++) G.npc[i]=new NPC();
        for (int i=0;i<G.projectile.Length;i++) G.projectile[i]=new Projectile();
        foreach (int n in new[] {1,2})
            typeof(G).GetMethod("Initialize_TileAndNPCData"+n,
                BindingFlags.NonPublic|BindingFlags.Static).Invoke(null,null);
        G.maxTilesX=W; G.maxTilesY=H; G.worldSurface=44; G.rockLayer=58;
        G.tile=new Tile[W,H];
        for(int x=0;x<W;x++) for(int y=0;y<H;y++)
            G.tile[x,y]=new Tile();
        G.dayTime=false;
        var p=G.player[0]; p.active=true; p.width=11; p.height=22; p.ZoneLihzhardTemple=true;
        using(var rows=File.CreateText(path)) {
          rows.WriteLine("# frames "+G.npcFrameCount[198]+" "+G.npcFrameCount[199]+" "+G.npcFrameCount[226]);
          for(int mode=0;mode<4;mode++) {
            for(int x=0;x<W;x++) for(int y=0;y<H;y++){
              bool wall=mode!=0 && ((x==81 && y>=82 && y<94)||(x>=95 && x<=99 && (y==91||y==92||y==93)));
              bool ledge=mode>=2 && y==93 && x>=71 && x<=75;
              bool platform=mode==3 && y==89 && x>=60 && x<=69;
              var tile=G.tile[x,y]; tile.active(y>=floor||wall||ledge||platform); tile.type=(ushort)(platform?19:226);
              tile.frameX=tile.frameY=0;
            }
            for(int run=0;run<9;run++){
              int type=run%3==0?198:run%3==1?199:226;
              var e=new NPC(); e.SetDefaults(type); e.active=true; e.target=0; e.direction=1; e.directionY=-1;
              e.position=new Vector2((run>=6?94:76)*16+1, floor*16-e.height-(run%3==2?64:0));
              e.oldPosition=e.position;
              G.npc[1]=e;
              for(int s=0;s<260 && e.active;s++){
                p.position=new Vector2((run>=6?86:89)*16 + (s/39%2==0?12:-230), floor*16-p.height-((s/77)%2==0?0:76));
                p.dead = run>=6 && s>=225;
                if(e.type==198 && s==60 && run>=3) {e.life=221; e.justHit=true;}
                if(e.type==198 && s==77 && run>=3) {e.life=220; e.justHit=true; e.velocity.Y=-2.5f;}
                if(e.type==226 && s==144) {e.ai[1]=200; e.ai[2]=151;}
                rows.Write($"{mode},{run},{s},{Bits(p.position.X)},{Bits(p.position.Y)},{Bit(p.dead)},"+State(e));
                e.UpdateNPC(1);
                rows.WriteLine(","+State(e));
              }
            }
          }
        }
    }
}
