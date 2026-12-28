using System;using System.IO;using System.Linq;using System.Reflection;using System.Runtime.Loader;
static class UndergroundProbe{static void Main(string[] a){var root=AppContext.BaseDirectory;AssemblyLoadContext.Default.Resolving+=(c,n)=>{var p=Path.Combine(root,n.Name+".dll");return File.Exists(p)?c.LoadFromAssemblyPath(p):null;};
 var game=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"Terraria.exe"));const BindingFlags F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
 var o=new StringWriter();
 var relogic=AppDomain.CurrentDomain.GetAssemblies().FirstOrDefault(x=>x.GetName().Name=="ReLogic")??AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"ReLogic.dll"));
 var fna=AssemblyLoadContext.Default.LoadFromAssemblyPath(Path.Combine(root,"FNA.dll"));
 var at=relogic.GetType("ReLogic.Content.Asset`1");o.WriteLine("Asset fields: "+string.Join(", ",at.GetFields(F).Select(f=>f.FieldType.Name+" "+f.Name)));o.WriteLine("Asset props: "+string.Join(", ",at.GetProperties(F).Select(f=>f.Name)));
 var tt=fna.GetType("Microsoft.Xna.Framework.Graphics.Texture2D");for(var t=tt;t!=null;t=t.BaseType)o.WriteLine(t.Name+" fields: "+string.Join(", ",t.GetFields(F|BindingFlags.DeclaredOnly).Select(f=>f.FieldType.Name+" "+f.Name)));
 var u=game.GetType("Terraria.Utils");foreach(var m in u.GetMethods(F).Where(m=>m.Name=="Height"||m.Name=="Width"))o.WriteLine("Utils."+m.Name+"("+string.Join(",",m.GetParameters().Select(p=>p.ParameterType.Name))+")");
 File.WriteAllText(a[0],o.ToString());Console.WriteLine("ok");}}
