using System;
using System.Linq;
using Mono.Cecil;
public static class Dump {
    public static void Main(string[] args) {
        using var module = ModuleDefinition.ReadModule(args[0]);
        var field = module.GetType("<PrivateImplementationDetails>").Fields.Single(f => f.Name == args[1]);
        var values = Enumerable.Range(0, field.InitialValue.Length / 4).Select(i => BitConverter.ToInt32(field.InitialValue, 4*i));
        Console.WriteLine(string.Join(", ", values));
    }
}
