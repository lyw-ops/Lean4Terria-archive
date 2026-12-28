"""Read installed XNB metrics without loading textures or writing to the installation."""
import sys,json,hashlib
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent/'original-forest-chat-layout/1.4.5.8/probe/tools'))
import xnb
content=Path(xnb.CONTENT)
fonts={name:xnb.read_font(str(content/'Fonts'/(name+'.xnb'))) for name in ['Mouse_Text','Item_Stack']}
buffs={int(p.stem.split('_')[1]):xnb.read_texture(str(p)) for p in (content/'Images').glob('Buff_*.xnb')}
(root/'assets.json').write_text(json.dumps({'fonts':fonts,'buffs':buffs},separators=(',',':')))
(root/'asset-hashes.json').write_text(json.dumps({str(p):hashlib.sha256(p.read_bytes()).hexdigest() for p in [content/'Fonts/Mouse_Text.xnb',content/'Fonts/Item_Stack.xnb',*[content/'Images'/f'Buff_{i}.xnb' for i in [2,23,24,48,86,157,350,396]]]},indent=2)+'\n')
(root/'fonts').mkdir(exist_ok=True)
for name,font in fonts.items():
    lines=[f"F {font['spacing_bits']} {font['line_spacing']} {ord(font['default'])}",'P '+' '.join(f"{p['texture']['width']},{p['texture']['height']}" for p in font['pages'])]
    for index,page in enumerate(font['pages']):
        for char,glyph,padding,kern in zip(page['chars'],page['glyphs'],page['padding'],page['kerning']):
            lines.append('G '+' '.join(map(str,[ord(char),index,*glyph,*padding,*kern])))
    (root/'fonts'/(name+'.txt')).write_text('\n'.join(lines)+'\n')
print('read',len(buffs),'buff icons and both complete native fonts')
