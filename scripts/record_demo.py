"""Record the actual static app with the 18 captions in DEMO_SCRIPT.md."""
import base64
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic
from playwright.sync_api import sync_playwright

root=Path(__file__).resolve().parents[1]
media=root/'media'
media.mkdir(exist_ok=True)
site=os.getenv('PAWYIELD_URL','http://127.0.0.1:8675/')
lines=[l.split('|')[3].strip() for l in (root/'DEMO_SCRIPT.md').read_text().splitlines() if l.startswith(('| 0m','| 1m','| 2m'))]
assert len(lines)==18
shell="""<!doctype html><style>
*{margin:0;box-sizing:border-box}body{background:#123f35;font-family:system-ui}
iframe,#plot{border:0;width:100%;height:800px;display:block;background:white}
#plot{display:none;position:absolute;top:0;object-fit:contain}
#label{height:100px;display:flex;align-items:center;gap:36px;padding:0 64px;color:white;font-size:25px;line-height:1.35}
strong{font-size:20px;letter-spacing:.5px;color:#daff96;white-space:nowrap}
#cursor{position:absolute;width:26px;height:26px;border-radius:100%;background:#ffc042c0;border:2px solid #fff;box-shadow:0 0 0 4px #c0802750;transition:all .3s ease;pointer-events:none;left:85%;top:25%}
</style><iframe src="/"></iframe><img id="plot"><div id="label"><strong></strong><span></span></div><div id="cursor"></div>"""
with TemporaryDirectory() as tmp,sync_playwright() as pw:
    chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    b=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN',str(chrome) if chrome.exists() else None))
    size=dict(width=1440,height=900)
    p=b.new_page(viewport=size,record_video_dir=tmp,record_video_size=size)
    p.set_default_timeout(6500)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
    p.route(site+'walkthrough',lambda r:r.fulfill(content_type='text/html',body=shell))
    p.goto(site+'walkthrough')
    f=p.frames[1]
    f.wait_for_selector('#thumbs button')
    f.wait_for_function("document.querySelector('#petTitle').textContent==='Milo'")
    start=monotonic()

    def scene(i):
        p.wait_for_timeout(max(0,1000*(8*i-(monotonic()-start))))
        p.evaluate("""([i,s])=>{
          document.querySelector('strong').textContent='PAWYIELD   /   '+String(i+1).padStart(2,'0');
          document.querySelector('span').textContent=s;
          document.getElementById('cursor').style.display='block';
          document.getElementById('plot').style.display='none'
        }""",[i,lines[i]])
        print(i,round(monotonic()-start,1),flush=True)

    def point(selector,click=True):
        node=f.locator(selector).first
        node.scroll_into_view_if_needed()
        box=node.bounding_box()
        p.evaluate("""([x,y])=>Object.assign(document.querySelector('#cursor').style,
          {left:x+'px',top:y+'px'})""",[box['x']+box['width']*.77-13,box['y']+box['height']*.6-13])
        p.wait_for_timeout(480)
        if click:
            node.click()
            p.wait_for_timeout(300)

    def capture(name):
        p.evaluate("document.querySelector('#cursor').style.display='none'")
        p.locator('iframe').screenshot(path=media/(name+'.png'))

    def plot(i,name):
        scene(i)
        src='data:image/png;base64,'+base64.b64encode((root/'figures'/(name+'.png')).read_bytes()).decode()
        p.evaluate("""src=>{const im=document.querySelector('#plot');im.src=src;im.style.display='block';
        document.querySelector('#cursor').style.display='none'}""",src)

    scene(0);capture('01-studio')
    scene(1);point('[aria-label="Try Mochi"]');point('#ring',False)
    scene(2);point('#upload',False)
    f.set_input_files('#file',root/'web/assets/3.jpg')
    p.wait_for_timeout(1200);point('#tips',False)
    scene(3);point('summary');f.evaluate("document.querySelector('#flags').scrollIntoView({block:'center'})")
    point('[data-flag="2"]',False);f.select_option('[data-flag="2"]','1')
    p.wait_for_timeout(2700);point('summary')
    scene(4);point('#card');f.locator('#name').fill('Oreo')
    f.locator('#campaign').fill('#FoodForFriends')
    capture('02-card');p.wait_for_timeout(2500);point('#download')
    scene(5);point('#give');f.select_option('#amount','5');point('#split',False)
    scene(6);point('#pay')
    scene(7);point('#view');f.evaluate('scrollTo(0,0)');capture('03-rescue')
    scene(8);point('[data-edit="2"]');f.fill('#fee','30')
    p.wait_for_timeout(950);f.locator('#desc').press_sequentially('Kopi enjoys slow walks and gentle introductions.',delay=45)
    p.wait_for_timeout(1250);point('#close')
    scene(9);point('[data-fund="2"]');f.select_option('#amount','45')
    p.wait_for_timeout(1300);point('#pay');p.wait_for_timeout(800);point('#close');point('#pet2 progress',False)
    scene(10);point('a[href="#match"]')
    for _ in range(3):
        point('#walk');p.wait_for_timeout(350)
    scene(11);point('#bot');capture('04-sponsor')
    plot(12,'model_comparison_cv');plot(13,'calibration_and_error_analysis');plot(14,'pawpularity_cv')
    scene(15);point('a[href="#lab"]');capture('05-cost')
    scene(16);point('#scenarios button')
    f.locator('#tip').press('Home');point('#money',False)
    scene(17);f.evaluate("document.querySelector('#preview').scrollIntoView({behavior:'smooth'})")
    p.wait_for_timeout(1000);point('#preview',False)
    p.wait_for_timeout(max(0,(144-(monotonic()-start))*1000))
    assert not errors, errors
    p.close()
    video=p.video.path()
    b.close()
    subprocess.run([os.getenv('FFMPEG','ffmpeg'),'-v','error','-y','-i',str(video),'-an','-c:v','libx264',
                    '-crf','17','-preset','fast','-pix_fmt','yuv420p','-movflags','+faststart',
                    str(media/'PawYield-walkthrough.mp4')],check=True)
