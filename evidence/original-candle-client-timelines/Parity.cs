using System;
using System.Linq;
using System.IO;
using System.Globalization;
using System.Security.Cryptography;
using System.Text;
using System.Text.Json;
using Mono.Cecil;
using Mono.Cecil.Cil;
class Parity {
 static string Hash(string s)=>Convert.ToHexString(SHA256.HashData(Encoding.UTF8.GetBytes(s))).ToLowerInvariant();
 static string Canon(MethodDefinition m){
  var ins=m.Body.Instructions;int Id(Instruction i)=>i==null?-1:ins.IndexOf(i);
  string Op(object x)=>x switch{
   null=>"",Instruction i=>"@"+Id(i),Instruction[] a=>string.Join(",",a.Select(Id)),
   MethodReference v=>v.FullName+"|"+v.HasThis+"|"+v.ExplicitThis+"|"+v.CallingConvention,
   FieldReference v=>v.FullName,TypeReference v=>v.FullName,VariableDefinition v=>"var"+v.Index,
   ParameterDefinition v=>"arg"+v.Index,CallSite v=>v.FullName,float v=>"f32:"+BitConverter.SingleToUInt32Bits(v),double v=>"f64:"+BitConverter.DoubleToUInt64Bits(v),
   _=>Convert.ToString(x,CultureInfo.InvariantCulture)};
  return string.Join("\n",new[]{m.ReturnType.FullName+"|"+m.HasThis+"|"+m.CallingConvention,"locals:"+m.Body.InitLocals+":"+string.Join(",",m.Body.Variables.Select(v=>v.VariableType.FullName))}
   .Concat(ins.Select(i=>i.OpCode.Code+":"+Op(i.Operand)))
   .Concat(m.Body.ExceptionHandlers.Select(e=>e.HandlerType+":"+e.CatchType?.FullName+":"+Id(e.TryStart)+":"+Id(e.TryEnd)+":"+Id(e.HandlerStart)+":"+Id(e.HandlerEnd)+":"+Id(e.FilterStart))));
 }
 static void Main(string[] args){using var desktop=ModuleDefinition.ReadModule(args[0]);using var server=ModuleDefinition.ReadModule(args[1]);
  File.WriteAllText(Path.Combine(Path.GetDirectoryName(args[2]),"FocusHelper.cil"),string.Join("\n\n",desktop.GetType("Terraria.FocusHelper").Methods.Where(m=>m.HasBody).Select(m=>m.FullName+"\n"+Canon(m))));
  var d=desktop.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToDictionary(m=>m.FullName);
  var s=server.GetTypes().SelectMany(t=>t.Methods).Where(m=>m.HasBody).ToDictionary(m=>m.FullName);
  var rows=d.Keys.Intersect(s.Keys).OrderBy(x=>x).Select(key=>new{method=key,desktop=Hash(Canon(d[key])),server=Hash(Canon(s[key]))}).ToArray();
  var diff=rows.Where(r=>r.desktop!=r.server).ToArray();
  string FieldCanon(FieldDefinition f)=>f.FieldType.FullName+":"+f.Attributes+":"+(f.HasConstant?JsonSerializer.Serialize(f.Constant):"")+":"+(f.InitialValue==null?"":Convert.ToHexString(f.InitialValue));
  var df=desktop.GetTypes().SelectMany(t=>t.Fields).ToDictionary(f=>f.FullName);var sf=server.GetTypes().SelectMany(t=>t.Fields).ToDictionary(f=>f.FullName);
  var fieldDiff=df.Keys.Intersect(sf.Keys).Where(k=>FieldCanon(df[k])!=FieldCanon(sf[k])).ToArray();
  File.WriteAllText(args[2],JsonSerializer.Serialize(new{desktopMethods=d.Count,serverMethods=s.Count,common=rows.Length,identical=rows.Length-diff.Length,differences=diff,desktopOnly=d.Keys.Except(s.Keys).ToArray(),serverOnly=s.Keys.Except(d.Keys).ToArray(),fieldDifferences=fieldDiff,methods=rows},new JsonSerializerOptions{WriteIndented=true}));
  Console.WriteLine(JsonSerializer.Serialize(new{desktop=d.Count,server=s.Count,common=rows.Length,identical=rows.Length-diff.Length,differing=diff.Length,fieldDifferences=fieldDiff.Length}));
 }
}
