using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

// Recording-only hooks. Every original method body keeps running unchanged
// except AchievementsHelper.HandleSpecialEvent, whose body is replaced by the
// recorder call and ret (it only reports an achievement event).
static class PotionPatch {
 static MethodReference Hook(ModuleDefinition module, ModuleDefinition probe, string name)
  => module.ImportReference(probe.GetType("PotionProbe").Methods.Single(m => m.Name == name));
 static void Entry(MethodDefinition method, MethodReference hook, int args, bool ret) {
  var il = method.Body.GetILProcessor(); var first = method.Body.Instructions[0];
  for (int i = 0; i < args; i++) il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg, method.Parameters[i + (method.IsStatic ? 0 : 0)]));
  il.InsertBefore(first, Instruction.Create(OpCodes.Call, hook));
  if (ret) il.InsertBefore(first, Instruction.Create(OpCodes.Ret));
 }
 static void Main(string[] args) {
  using var module = ModuleDefinition.ReadModule(args[0], new ReaderParameters { InMemory = true });
  using var probe = ModuleDefinition.ReadModule(args[2]);
  static MethodDefinition One(TypeDefinition t, string name, Func<MethodDefinition,bool> p) { var l = t.Methods.Where(m => m.Name == name && p(m)).ToList(); if (l.Count != 1) throw new Exception(t.FullName + "::" + name + " matches " + l.Count + ": " + string.Join(" | ", t.Methods.Where(m => m.Name == name).Select(m => m.FullName))); return l[0]; }
  var sound = One(module.GetType("Terraria.Audio.SoundEngine"), "PlaySound", m => m.Parameters.Count == 4 && m.Parameters[0].ParameterType.Name == "LegacySoundStyle");
  // instance-free static: (LegacySoundStyle, Vector2, float, float)
  Entry(sound, Hook(module, probe, "CaptureSound"), 4, false);
  var text = One(module.GetType("Terraria.CombatText"), "NewText", m => m.Parameters.Count == 5 && m.Parameters[0].ParameterType.Name == "Rectangle" && m.Parameters[2].ParameterType.Name == "Int32");
  Entry(text, Hook(module, probe, "CaptureText"), 5, false);
  var buff = One(module.GetType("Terraria.Player"), "AddBuff", m => m.Parameters.Count == 3);
  {
   var il = buff.Body.GetILProcessor(); var first = buff.Body.Instructions[0];
   il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg_1)); il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg_2));
   il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg_3)); il.InsertBefore(first, Instruction.Create(OpCodes.Call, Hook(module, probe, "CaptureBuff")));
  }
  var ach = One(module.GetType("Terraria.GameContent.Achievements.AchievementsHelper"), "HandleSpecialEvent", m => true);
  {
   var il = ach.Body.GetILProcessor(); var first = ach.Body.Instructions[0];
   il.InsertBefore(first, Instruction.Create(OpCodes.Ldarg_1)); il.InsertBefore(first, Instruction.Create(OpCodes.Call, Hook(module, probe, "CaptureAchievement")));
   il.InsertBefore(first, Instruction.Create(OpCodes.Ret));
  }
  foreach (var type in module.GetTypes()) foreach (var m in type.Methods.Where(m => m.HasBody && type.FullName == "Terraria.Player" &&
   new[] { "QuickHeal", "QuickHeal_GetItemToUse", "QuickHeal_GetItemToUse_TryChoosingItem", "QuickMana", "QuickMana_GetItemToUse", "ApplyPotionDelay", "ApplyManaPotionManaHeat", "ApplyLifeAndOrMana", "TryApplyManaHeat" }.Contains(m.Name))) {
   using var w = new StreamWriter(Path.Combine(Path.GetDirectoryName(args[1]), type.Name + "." + m.Name + "-" + m.MetadataToken.ToInt32() + ".il"));
   w.WriteLine(m.FullName); foreach (var i in m.Body.Instructions) w.WriteLine(i);
  }
  using var output = new FileStream(args[1], FileMode.CreateNew); module.Write(output);
 }
}
