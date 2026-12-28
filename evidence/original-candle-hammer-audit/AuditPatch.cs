using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

static class AuditPatch {
 static void Main(string[] args) {
  using var resolver=new DefaultAssemblyResolver();
  resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(args[0]));
  using var module=ModuleDefinition.ReadModule(args[0],new ReaderParameters { AssemblyResolver=resolver });
  var main=module.GetType("Terraria.Main");
  var random=module.GetType("Terraria.Utilities.UnifiedRandom");
  var guc=main.Fields.Single(f=>f.Name=="_gameUpdateCount");
  var cursor=random.Fields.Single(f=>f.Name=="inext");
  var rand=main.Fields.Single(f=>f.Name=="rand");
  var refs=module.GetMemberReferences().OfType<MethodReference>().ToArray();
  var stack=refs.First(m=>m.DeclaringType.FullName=="System.Diagnostics.StackTrace" && m.Name==".ctor" && m.Parameters.Count==2);
  var write=refs.First(m=>m.DeclaringType.FullName=="System.Console" && m.Name=="WriteLine" && m.Parameters.Count==1 && m.Parameters[0].ParameterType.FullName=="System.Object");
  var sample=random.Methods.Single(m=>m.Name=="InternalSample");
  var il=sample.Body.GetILProcessor();var first=sample.Body.Instructions[0];
  var code=new[]{
   Instruction.Create(OpCodes.Ldsfld,guc),Instruction.Create(OpCodes.Conv_U8),Instruction.Create(OpCodes.Ldc_I8,65790L),Instruction.Create(OpCodes.Bne_Un,first),
   Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldsfld,rand),Instruction.Create(OpCodes.Bne_Un,first),
   Instruction.Create(OpCodes.Ldstr,"HAMMER_AUDIT_SAMPLE tick=254 entryCursor"),Instruction.Create(OpCodes.Call,write),
   Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,cursor),Instruction.Create(OpCodes.Box,module.TypeSystem.Int32),Instruction.Create(OpCodes.Call,write),
   Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Ldc_I4_1),Instruction.Create(OpCodes.Newobj,stack),Instruction.Create(OpCodes.Call,write)
  };
  foreach(var ins in code)il.InsertBefore(first,ins);
  sample.Body.MaxStackSize=Math.Max(3,sample.Body.MaxStackSize);
  var player=module.GetType("Terraria.Player");
  var regen=player.Methods.Single(m=>m.Name=="UpdateManaRegen");
  var regenIl=regen.Body.GetILProcessor();var regenFirst=regen.Body.Instructions[0];
  void Add(params Instruction[] group){foreach(var ins in group)regenIl.InsertBefore(regenFirst,ins);}
  Add(Instruction.Create(OpCodes.Ldsfld,guc),Instruction.Create(OpCodes.Conv_U8),Instruction.Create(OpCodes.Ldc_I8,65790L),Instruction.Create(OpCodes.Bne_Un,regenFirst));
  var entity=module.GetType("Terraria.Entity");
  foreach(var name in new[]{"whoAmI","itemAnimation","reuseDelay","statMana","statManaMax2","manaRegenCount"}){
   var field=player.Fields.FirstOrDefault(f=>f.Name==name)??entity.Fields.Single(f=>f.Name==name);
   Add(Instruction.Create(OpCodes.Ldstr,"HAMMER_AUDIT_MANA "+name),Instruction.Create(OpCodes.Call,write),Instruction.Create(OpCodes.Ldarg_0),Instruction.Create(OpCodes.Ldfld,field),Instruction.Create(OpCodes.Box,field.FieldType),Instruction.Create(OpCodes.Call,write));
  }
  foreach(var field in new[]{main.Fields.Single(f=>f.Name=="myPlayer"),main.Fields.Single(f=>f.Name=="gameMenu"),module.GetType("Terraria.Testing.DebugOptions").Fields.Single(f=>f.Name=="ManaV2")})
   Add(Instruction.Create(OpCodes.Ldstr,"HAMMER_AUDIT_MANA "+field.Name),Instruction.Create(OpCodes.Call,write),Instruction.Create(OpCodes.Ldsfld,field),Instruction.Create(OpCodes.Box,field.FieldType),Instruction.Create(OpCodes.Call,write));
  regen.Body.MaxStackSize=Math.Max(3,regen.Body.MaxStackSize);
  module.Write(args[1]);
  Console.WriteLine("PASS read-only InternalSample stack observer at game count 65790");
 }
}
