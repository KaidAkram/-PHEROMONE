from pathlib import Path
import json
import fitz
from PIL import Image, ImageOps, ImageDraw
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[2]
WORK=Path(__file__).resolve().parent
OUT=WORK/'qa'
OUT.mkdir(exist_ok=True)
pdf=ROOT/'output/pdf/PHEROMONE_Project_Report.pdf'
doc=fitz.open(pdf)
assert len(doc)==10
pages=[]
thumbs=[]
for i,page in enumerate(doc):
    text=page.get_text()
    assert len(text)>1000
    assert '\ufffd' not in text
    pix=page.get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
    path=OUT/f'page-{i+1:02}.png'
    pix.save(path)
    im=Image.open(path).convert('RGB')
    im.thumbnail((306,396))
    thumb=Image.new('RGB',(326,426),'#cad0d5')
    thumb.paste(im,((326-im.width)//2,8))
    ImageDraw.Draw(thumb).text((12,407),f'Page {i+1}',fill='black')
    thumbs.append(thumb)
    pages.append({'page':i+1,'characters':len(text),'images':len(page.get_images()),'path':str(path)})
sheet=Image.new('RGB',(326*5,426*2),'#cad0d5')
for i,thumb in enumerate(thumbs):sheet.paste(thumb,((i%5)*326,(i//5)*426))
sheet.save(OUT/'contact-sheet.png')
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    page=browser.new_page(viewport={'width':1000,'height':1200},device_scale_factor=1)
    errors=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.goto((ROOT/'output/pdf/PHEROMONE_Project_Report.html').as_uri())
    page.evaluate('document.fonts.ready')
    page.locator('.page').first.screenshot(path=str(OUT/'html-page-01.png'))
    overflow=page.evaluate('''() => [...document.querySelectorAll('.block')].map((el,i)=>({i,overflow:el.scrollHeight-el.clientHeight})).filter(x=>x.overflow>3)''')
    collisions=page.evaluate('''() => [...document.querySelectorAll('.page')].flatMap((section,p)=>{
      const blocks=[...section.querySelectorAll('.block')];
      return blocks.slice(0,-1).flatMap((el,i)=>{
        const range=document.createRange();range.selectNodeContents(el);
        const bottom=Math.max(...[...range.getClientRects()].map(r=>r.bottom));
        const next=blocks[i+1].getBoundingClientRect().top;
        return bottom>next+1?[{page:p+1,block:i,overlap:bottom-next}]:[];
      });
    })''')
    for i,el in enumerate(page.locator('.page').all()):
        el.screenshot(path=str(OUT/f'html-page-{i+1:02}.png'))
    assert page.locator('.page').count()==10
    assert not errors,errors
    broken=page.locator('img').evaluate_all('(els)=>els.filter(x=>!x.complete || x.naturalWidth===0).length')
    assert broken==0
    assert not collisions,collisions
    browser.close()
report={'pdf_pages':len(doc),'pages':pages,'html_pages':10,'html_page_errors':errors,'html_broken_images':broken,'html_block_collisions':collisions,'html_intrinsic_extent_diagnostics':overflow}
(WORK/'verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report,indent=2))
