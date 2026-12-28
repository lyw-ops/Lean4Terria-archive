using System;using System.IO;using System.Linq;using System.Reflection;
// Reads width/height of Texture2D XNB files (LZX via the game's own FNA LzxDecoder). args: FNA.dll out.json file.xnb...
static class XnbSize{
 static int Read7(Stream s){int r=0,sh=0;while(true){int b=s.ReadByte();r|=(b&127)<<sh;sh+=7;if((b&128)==0)return r;}}
 static void Main(string[] a){var fna=Assembly.LoadFrom(a[0]);var dt=fna.GetType("Microsoft.Xna.Framework.Content.LzxDecoder",true);
  var F=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance;var rows=new System.Collections.Generic.List<string>();
  foreach(var path in a.Skip(2)){var f=File.OpenRead(path);var br=new BinaryReader(f);br.ReadBytes(5);int flags=br.ReadByte();int fileSize=br.ReadInt32();Stream body=f;
   if((flags&0x80)!=0){int outSize=br.ReadInt32();var o=new MemoryStream();var dec=Activator.CreateInstance(dt,F,null,new object[]{16},null);var m=dt.GetMethod("Decompress",F);
    long start=f.Position,pos=start;while(pos-start<fileSize-14){int hi=f.ReadByte(),lo=f.ReadByte();int block=(hi<<8)|lo,frame=0x8000;if(hi==0xFF){hi=lo;lo=f.ReadByte();frame=(hi<<8)|lo;hi=f.ReadByte();lo=f.ReadByte();block=(hi<<8)|lo;pos+=5;}else pos+=2;if(block==0||frame==0)break;m.Invoke(dec,new object[]{f,block,o,frame});pos+=block;f.Seek(pos,SeekOrigin.Begin);}
    o.Position=0;body=o;}
   var b=new BinaryReader(body);int readers=Read7(body);for(int i=0;i<readers;i++){int len=Read7(body);b.ReadBytes(len);b.ReadInt32();}Read7(body);Read7(body);b.ReadInt32();int w=b.ReadInt32(),h=b.ReadInt32();
   var sha=BitConverter.ToString(System.Security.Cryptography.SHA256.HashData(File.ReadAllBytes(path))).Replace("-","").ToLowerInvariant();
   rows.Add($"\"{Path.GetFileNameWithoutExtension(path)}\":{{\"width\":{w},\"height\":{h},\"sha256\":\"{sha}\"}}");}
  File.WriteAllText(a[1],"{\n"+string.Join(",\n",rows)+"\n}\n");}}
