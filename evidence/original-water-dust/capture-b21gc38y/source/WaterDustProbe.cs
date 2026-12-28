using System;using System.IO;using System.Linq;using System.Collections.Generic;using System.Reflection;using System.Runtime.CompilerServices;using System.Runtime.Loader;using System.Text.Json;using Microsoft.Xna.Framework;using Microsoft.Xna.Framework.Graphics;
static class WaterDustProbe {
 public static List<object> lightCalls=new();public static void LightEntry(int x,int y,float r,float g,float b){lightCalls.Add(new{x,y});}
 static void Main(string[] args){File.WriteAllText(args[0],"{}");Console.WriteLine("meta");}
}
