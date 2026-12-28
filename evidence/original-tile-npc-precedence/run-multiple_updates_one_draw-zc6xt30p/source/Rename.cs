using Mono.Cecil;
class Rename {static void Main(string[] a){using var resolver=new DefaultAssemblyResolver();resolver.AddSearchDirectory(System.IO.Path.GetDirectoryName(a[0]));using var m=ModuleDefinition.ReadModule(a[0],new ReaderParameters{AssemblyResolver=resolver});m.Assembly.Name.Name="TerrariaServer";m.Name="TerrariaServer.exe";m.Write(a[1]);}}
