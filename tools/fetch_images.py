"""data/*.json 의 상품 이미지를 받아 900px 정사각 JPEG 로 저장합니다. 이미 있는 파일은 건너뜁니다."""
import glob, io, json, os, sys, urllib.request
from PIL import Image
bad = 0
for f in glob.glob('data/*.json'):
    d = json.load(open(f))
    for c in (c for p in d['products'] for c in p['colours']):
        if os.path.exists(c['image']): continue
        try:
            r = urllib.request.Request(d['imageBase'] + c['src'], headers={'User-Agent': 'Mozilla/5.0'})
            im = Image.open(io.BytesIO(urllib.request.urlopen(r, timeout=60).read())).convert('RGBA')
            im.thumbnail((900, 900), Image.LANCZOS)
            o = Image.new('RGB', (900, 900), 'white')
            o.paste(im, ((900 - im.width) // 2, (900 - im.height) // 2), im)
            os.makedirs(os.path.dirname(c['image']), exist_ok=True)
            o.save(c['image'], quality=84, progressive=True)
            print('ok  ', c['image'])
        except Exception as e:
            bad += 1; print('FAIL', c['id'], c['src'], e)
sys.exit(bool(bad) and not glob.glob('images/*/*.jpg'))
