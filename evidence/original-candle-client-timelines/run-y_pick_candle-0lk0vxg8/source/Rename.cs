using Mono.Cecil;
class Rename {static void Main(string[] a){using var m=ModuleDefinition.ReadModule(a[0]);m.Assembly.Name.Name="TerrariaServer";m.Name="TerrariaServer.exe";m.Write(a[1]);}}
