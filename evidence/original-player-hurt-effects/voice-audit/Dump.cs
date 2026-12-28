using System;using System.IO;using System.Linq;using Mono.Cecil;using Mono.Cecil.Cil;
class Dump{
 static string[] names={"voiceVariant","voiceOverride","voicePitchOffset","skinVariant","_skinVariant","DefaultPlayerHurt"};
 static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);var dir=a[1];using var refs=new StreamWriter(Path.Combine(dir,"voice-field-refs.txt"));
 foreach(var t in m.GetTypes())foreach(var method in t.Methods.Where(x=>x.HasBody)){
 var ins=method.Body.Instructions;bool selected=(t.FullName=="Terraria.Player"&&(new[]{".ctor","get_Male","set_Male","get_skinVariant","set_skinVariant"}.Contains(method.Name)))||t.FullName=="Terraria.Audio.LegacySoundStyle"||t.FullName=="Terraria.Audio.SoundStyle"||(t.FullName=="Terraria.Audio.SoundEngine"&&method.Name=="PlaySound")||(t.FullName=="Terraria.Utils"&&method.Name=="NextFloat")||(t.FullName=="Terraria.ID.SoundID"&&new[]{"CreateTrackable",".cctor"}.Contains(method.Name));
 for(int k=0;k<ins.Count;k++){if(ins[k].Operand is FieldReference f&&names.Contains(f.Name)){
 refs.WriteLine("\n"+method.FullName);for(int j=Math.Max(0,k-8);j<Math.Min(ins.Count,k+4);j++)refs.WriteLine(ins[j]);if(ins[k].OpCode.Code==Code.Stfld&&new[]{"voiceVariant","skinVariant","_skinVariant"}.Contains(f.Name))selected=true;
 }}
 if(selected){using var w=new StreamWriter(Path.Combine(dir,t.Name+"."+method.Name+"-"+method.MetadataToken.ToInt32()+".il"));w.WriteLine(method.FullName);foreach(var v in method.Body.Variables)w.WriteLine("LOCAL "+v.Index+" "+v.VariableType);foreach(var i in ins)w.WriteLine(i);}
 }
 }
}
