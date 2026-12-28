using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
// IlFlat <Terraria.exe> <Full.Type.Name> <Method> <out.txt>: one line per instruction
// "offset|opcode|operand|npop|npush" where npop/npush are exact for calls (params + this) and -1 for fixed-arity ops.
static class IlFlat
{
    static void Main(string[] a)
    {
        using var m = ModuleDefinition.ReadModule(a[0]);
        var t = m.GetTypes().FirstOrDefault(x => x.FullName == a[1]) ?? m.GetTypes().FirstOrDefault(x => x.Name == a[1]) ?? throw new Exception("no type " + a[1]);
        using var w = new StreamWriter(a[3]);
        foreach (var md in t.Methods.Where(x => x.Name == a[2]))
        {
            w.WriteLine("# " + md.FullName + " static=" + md.IsStatic);
            if (!md.HasBody) continue;
            foreach (var p in md.Parameters) w.WriteLine("#param " + p.Index + " " + p.Name + " : " + p.ParameterType.Name);
            foreach (var v in md.Body.Variables) w.WriteLine("#local " + v.Index + " " + v.VariableType.Name);
            foreach (var i in md.Body.Instructions)
            {
                string operand; int pop = -1, push = -1;
                switch (i.Operand)
                {
                    case MethodReference mr:
                        operand = (mr.HasThis ? "!" : "") + mr.DeclaringType.Name + "::" + mr.Name + "(" + string.Join(",", mr.Parameters.Select(p => p.ParameterType.Name)) + ")";
                        pop = mr.Parameters.Count + (mr.HasThis && i.OpCode.Code != Code.Newobj ? 1 : 0);
                        push = (mr.ReturnType.FullName == "System.Void" && i.OpCode.Code != Code.Newobj) ? 0 : 1;
                        if (i.OpCode.Code == Code.Ldftn || i.OpCode.Code == Code.Ldvirtftn) { pop = i.OpCode.Code == Code.Ldvirtftn ? 1 : 0; push = 1; }
                        break;
                    case FieldReference fr: operand = fr.DeclaringType.Name + "::" + fr.Name; break;
                    case TypeReference tr: operand = tr.Name; break;
                    case Instruction ti: operand = "IL_" + ti.Offset.ToString("x4"); break;
                    case Instruction[] ts: operand = string.Join(",", ts.Select(x => "IL_" + x.Offset.ToString("x4"))); break;
                    case VariableDefinition vd: operand = "V_" + vd.Index; break;
                    case ParameterDefinition pd: operand = "A_" + (pd.Index + (md.IsStatic ? 0 : 1)); break;
                    case string s: operand = "\"" + s.Replace("|", "/") + "\""; break;
                    case float f: operand = f.ToString("R") + "f"; break;
                    case double d: operand = d.ToString("R") + "d"; break;
                    case null: operand = ""; break;
                    default: operand = i.Operand.ToString(); break;
                }
                w.WriteLine("IL_" + i.Offset.ToString("x4") + "|" + i.OpCode.Name + "|" + operand + "|" + pop + "|" + push);
            }
        }
    }
}
