#!/usr/bin/env python3
"""Render a .excalidraw scene to SVG for a quick visual check: python3 excalidraw_to_svg.py IN.excalidraw OUT.svg
On macOS, `qlmanage -t -s 1800 -o <dir> OUT.svg` turns it into a PNG you can view."""
import json,sys,html
d=json.load(open(sys.argv[1])); els=d['elements']
W=max(e['x']+e['width'] for e in els)+40; H=max(e['y']+e['height'] for e in els)+40
o=['<svg xmlns="http://www.w3.org/2000/svg" width="1800" height="1800" viewBox="0 0 %d %d" style="background:#fff;font-family:sans-serif"><rect width="100%%" height="100%%" fill="#fff"/>'%(max(W,H),max(W,H)),
 '<defs><marker id="m" markerWidth="8" markerHeight="8" refX="7" refY="4" orient="auto"><path d="M0,0 L8,4 L0,8 z" fill="#5c6773"/></marker></defs>']
for e in els:
  if e['type']=='rectangle':
    o.append('<rect x="%s" y="%s" width="%s" height="%s" rx="8" fill="%s" stroke="%s"/>'%(e['x'],e['y'],e['width'],e['height'],e['backgroundColor'],e['strokeColor']))
  elif e['type']=='arrow':
    pts=' '.join('%s,%s'%(e['x']+px,e['y']+py) for px,py in e['points'])
    o.append('<polyline points="%s" fill="none" stroke="#5c6773" %s marker-end="url(#m)"/>'%(pts,'stroke-dasharray="5,4"' if e['strokeStyle']=='dashed' else ''))
for e in els:
  if e['type']=='text':
    lines=e['text'].split('\n'); fs=e['fontSize']
    anchor='middle' if e['textAlign']=='center' else 'start'
    x=e['x']+e['width']/2 if anchor=='middle' else e['x']
    for i,l in enumerate(lines):
      o.append('<text x="%s" y="%s" font-size="%s" text-anchor="%s" fill="%s">%s</text>'%(x,e['y']+fs*(i+1),fs,anchor,e['strokeColor'],html.escape(l)))
o.append('</svg>'); open(sys.argv[2],'w').write('\n'.join(o))
