from render import *
if Path('labels.py').exists():import labels
else:end()
add('</svg>')
svg='\n'.join(out)
ET.fromstring(svg)
Path('../厦门大学思明校区.svg').write_text(svg,encoding='utf8')
if Path('page.html').exists():Path('../校园测距.html').write_text(Path('page.html').read_text(encoding='utf8').replace('<!--MAP-->',svg),encoding='utf8')
