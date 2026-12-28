using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using System.Runtime.Loader;
using System.Text.Json;

static class MaskProbe
{
    const BindingFlags F = BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.Static | BindingFlags.Instance;
    static Assembly Game = null!;
    static Type Tile = null!, Main = null!, Scanner = null!;

    static FieldInfo Field(Type t, string n) {
        for (var c=t; c!=null; c=c.BaseType) {
            var f=c.GetField(n,F|BindingFlags.DeclaredOnly);
            if (f!=null) return f;
        }
        throw new MissingFieldException(t.FullName,n);
    }
    static object? Get(object o,string n) => Field(o.GetType(),n).GetValue(o);
    static object? Get(Type t,string n) => Field(t,n).GetValue(null);
    static void Set(object o,string n,object v) => Field(o.GetType(),n).SetValue(o,v);
    static void Set(Type t,string n,object v) => Field(t,n).SetValue(null,v);
    static MethodInfo Method(Type t,string n,int count) =>
        t.GetMethods(F).First(m=>m.Name.Equals(n,StringComparison.OrdinalIgnoreCase)&&m.GetParameters().Length==count);
    static object? Call(object o,string n,params object?[] a) {
        try { return Method(o.GetType(),n,a.Length).Invoke(o,a); }
        catch (TargetInvocationException e) { throw e.InnerException ?? e; }
    }
    static object New(Type t) => Activator.CreateInstance(t,true)!;
    static string Error(Exception e) => (e is TargetInvocationException q && q.InnerException!=null ? q.InnerException : e).GetType().Name;
    static bool Bool(object o,string n) => Convert.ToBoolean(Call(o,n));
    static int Number(object o,string n) => Convert.ToInt32(Call(o,n));

    static object TileRow(int type, bool active, bool invisible, bool inactive, int slope,
                          int liquid, bool lava, bool honey, object scanner) {
        try {
            var t=New(Tile);
            Set(t,"type",Convert.ChangeType(type,Field(Tile,"type").FieldType));
            Call(t,"active",active); Call(t,"invisibleBlock",invisible);
            Call(t,"inActive",inactive); Call(t,"slope",Convert.ChangeType(slope,typeof(byte)));
            Call(t,"liquidType",Convert.ChangeType(liquid,typeof(byte)));
            Call(t,"lava",lava); Call(t,"honey",honey);
            var actual=new Dictionary<string,object?> {
                ["type"]=(int)Convert.ToUInt16(Get(t,"type")!),
                ["active"] = Bool(t,"active"), ["invisibleBlock"] = Bool(t,"invisibleBlock"),
                ["inActive"] = Bool(t,"inActive"), ["slope"] = Number(t,"slope"),
                ["liquidType"] = Number(t,"liquidType"), ["lava"] = Bool(t,"lava"),
                ["honey"] = Bool(t,"honey")
            };
            object? blocked=null, mask=null; string? be=null, me=null;
            try { blocked=Call(scanner,"LightIsBlocked",t); }
            catch(Exception e) { be=Error(e); }
            try { mask=Call(scanner,"GetTileMask",t); }
            catch(Exception e) { me=Error(e); }
            return new Dictionary<string,object?> {
                ["requested"] = new { type, active, invisible, inactive, slope, liquid, lava, honey },
                ["actual"] = actual, ["lightIsBlocked"] = blocked, ["lightIsBlockedException"] = be,
                ["getTileMask"] = mask?.ToString(), ["getTileMaskException"] = me
            };
        } catch(Exception e) {
            return new Dictionary<string,object?> {
                ["requested"] = new { type, active, invisible, inactive, slope, liquid, lava, honey },
                ["setupException"] = Error(e)
            };
        }
    }

    static void Start(string root) {
        Game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));
        Tile=Game.GetType("Terraria.Tile",true)!; Main=Game.GetType("Terraria.Main",true)!;
        Scanner=Game.GetType("Terraria.Graphics.Light.TileLightScanner",true)!;
        var program=Game.GetType("Terraria.Program",true)!;
        Set(program,"SavePath",Path.Combine(root,"save"));
        // This is the supplied startup seam: it initializes the original static tile data,
        // without replacing Main, Tile, TileID.Sets, or any lighting implementation.
        foreach(var n in new[]{"Initialize_TileAndNPCData1","Initialize_TileAndNPCData2"})
            program.GetMethod(n,F)?.Invoke(null,null);
    }

    public static void Main(string[] args) {
        try {
            var root=AppContext.BaseDirectory; Start(root);
            var block=(bool[])Get(Main,"tileBlockLight")!;
            var sets=Game.GetType("Terraria.ID.TileID+Sets",true)!;
            var cracked=(bool[])Get(sets,"CrackedBricks")!;
            var scanner=New(Scanner);
            var draw=Field(Scanner,"_drawInvisibleWalls");
            var rows=new List<object>();
            var ids=Enumerable.Range(0,block.Length).Where(i=>block[i]).ToList();
            ids.AddRange(new[]{131,65535});
            foreach(var i in ids.Distinct()) {
                rows.Add(TileRow(i,true,false,false,0,0,false,false,scanner));
            }
            foreach(var i in new[]{0,1,4,131,65535}) {
                foreach(var s in new[]{0,1,4})
                    rows.Add(TileRow(i,true,false,false,s,0,false,false,scanner));
                rows.Add(TileRow(i,false,false,false,0,0,false,false,scanner));
                rows.Add(TileRow(i,true,true,false,0,0,false,false,scanner));
                rows.Add(TileRow(i,true,false,true,0,0,false,false,scanner));
                foreach(var q in new[]{0,128,129,255}) {
                    rows.Add(TileRow(i,false,false,false,0,q,false,false,scanner));
                    rows.Add(TileRow(i,false,false,false,0,q,true,false,scanner));
                    rows.Add(TileRow(i,false,false,false,0,q,false,true,scanner));
                }
            }
            Set(scanner,"_drawInvisibleWalls",false);
            rows.Add(TileRow(1,true,true,false,0,0,false,false,scanner));
            Set(scanner,"_drawInvisibleWalls",true);
            rows.Add(TileRow(1,true,true,false,0,0,false,false,scanner));
            var output=new Dictionary<string,object?> {
                ["schema"]="tile-light-mask-probe-v1",
                ["tables"] = new { tileBlockLight=block, crackedBricks=cracked },
                ["rows"] = rows
            };
            Console.Out.Write(JsonSerializer.Serialize(output));
        } catch(Exception e) {
            Console.Error.WriteLine(e.ToString()); Environment.ExitCode=1;
        }
    }
}
