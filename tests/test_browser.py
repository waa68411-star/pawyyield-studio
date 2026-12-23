"""Real Chromium interactions against a loopback-only static server."""
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import io
from pathlib import Path
import threading
import json
import platform
import os
import pytest
from PIL import Image
from playwright.sync_api import sync_playwright, expect

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture(scope='module')
def site():
    server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT/'web')))
    thread=threading.Thread(target=server.serve_forever,daemon=True)
    thread.start()
    try:
        yield f'http://127.0.0.1:{server.server_port}/'
    finally:
        server.shutdown()
        server.server_close()


def test_workflows(site,tmp_path):
    errors,requests=[],[]
    with sync_playwright() as pw:
        chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN',str(chrome) if chrome.exists() else None))
        page=browser.new_page(viewport=dict(width=1330,height=850))
        page.set_default_timeout(5000)
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.on('request',lambda req: requests.append(req.url))
        page.goto(site)
        expect(page.locator('#petTitle')).to_have_text('Milo')
        assert page.locator('.tip').count()==3
        page.get_by_role('button',name='Try Mochi').click()
        expect(page.locator('#petTitle')).to_have_text('Mochi')
        expect(page.locator('#scoreLabel')).to_have_text('Train mean')
        expect(page.locator('#score')).to_have_text('38')
        page.locator('summary').click()
        page.locator('[data-flag="1"]').select_option('0')
        expect(page.locator('#scoreLabel')).to_have_text('Flag estimate')
        expect(page.locator('#score')).not_to_have_text('38')
        page.locator('summary').click()
        page.click('#card')
        page.fill('#name','Scout')
        page.fill('#campaign','#FoodFund')
        page.select_option('#badge',label='Adopt me')
        with page.expect_download() as download:
            page.click('#download')
        with Image.open(download.value.path()) as art:
            assert art.size==(1200,1500)
        page.click('#give')
        page.select_option('#amount','5')
        expect(page.locator('#split')).to_contain_text('$4.50')
        page.click('#pay')
        expect(page.locator('#content')).to_contain_text('RM 18.00')
        page.click('#view')
        expect(page.locator('#pets article')).to_have_count(6)
        top=page.locator('.profile').first
        initial=float(top.locator('progress').get_attribute('value'))
        top.locator('[data-edit]').click()
        old=page.inner_text('#simScore')
        page.fill('#age','0')
        page.fill('#fee','999999')
        page.fill('#desc','Playful and fully vaccinated.')
        page.select_option('#vaccine','1')
        page.select_option('#breed','0')
        assert page.inner_text('#simScore')!=old
        page.click('#restore')
        assert page.inner_text('#simScore')==old
        page.click('#close')
        top.locator('[data-fund]').click()
        page.select_option('#amount','45')
        page.click('#pay')
        page.click('#close')
        assert float(top.locator('progress').get_attribute('value'))==initial+40.5
        page.click('nav a[href="#match"]')
        page.click('#human')
        page.click('#bot')
        expect(page.locator('#saved')).to_have_text('RM 10.00')
        expect(page.locator('#matched')).to_have_text('RM 0.50')
        for _ in range(3):
            page.click('#walk')
        expect(page.locator('#matched')).to_have_text('RM 1.00')
        page.evaluate("for(let i=0;i<406;i++)document.getElementById('human').click()")
        expect(page.locator('#matched')).to_have_text('RM 200.00')
        page.click('#reset')
        page.click('nav a[href="#lab"]')
        expect(page.locator('#gross')).to_have_text('$368.75')
        page.get_by_text('Optimistic',exact=True).click()
        expect(page.locator('#gross')).to_have_text('$807.50')
        expect(page.locator('#preview a')).to_have_attribute('href',site+'#rescue/2')
        page.click('nav a[href="#studio"]')
        f=io.BytesIO()
        Image.new('RGB',(150,100),'black').save(f,format='PNG')
        page.set_input_files('#file',dict(name='blank.png',mimeType='image/png',buffer=f.getvalue()))
        expect(page.locator('#score')).to_have_text('—')
        expect(page.locator('#card')).to_be_disabled()
        page.set_input_files('#file',dict(name='bad.png',mimeType='image/png',buffer=b'bad'))
        expect(page.locator('#notice')).to_be_visible()
        page.set_input_files('#file',ROOT/'web/assets/0.jpg')
        expect(page.locator('#card')).to_be_enabled()
        expect(page.locator('#notice')).to_be_hidden()
        for width in [320,390,768,980,1366]:
            page.set_viewport_size(dict(width=width,height=850))
            for tab in ['studio','rescue','match','lab']:
                page.click('nav a[href="#'+tab+'"]')
                expect(page.locator('#'+tab)).to_be_visible()
                assert page.evaluate('document.documentElement.scrollWidth<=window.innerWidth'),(tab,width)
        result=page.evaluate("""async()=>{
          const e=await import('./engine.mjs');
          const m=await (await fetch('model/pawyyield_models.json')).json();
          const x=[m.A,m.B].map(spec=>spec.weights.map(()=>.5));
          const timings=[];
          let checksum=0;
          for(let j=0;j<100;j++){
            const t=performance.now();
            for(let i=0;i<100;i++)checksum+=e.predict(m.A,x[0])+e.predict(m.B,x[1]);
            timings.push((performance.now()-t)/100);
          }
          return {batchMeanP95ms:timings.sort((a,b)=>a-b)[94],checksum};
        }""")
        assert result['batchMeanP95ms']<5 and result['checksum']>0
        result.update(chromium=browser.version,architecture=platform.machine(),consoleErrors=errors,
                      widths=[320,390,768,980,1366],modelsPerCall=2)
        print('Browser timings',result)
        assert all(url.startswith((site,'blob:'+site,'data:')) for url in requests)
        assert not errors
        if os.environ.get('PAWYIELD_EVIDENCE'):
            (ROOT/'reports/browser.json').write_text(json.dumps(result,indent=2)+'\n')
        browser.close()


def test_cross_runtime_parity(site,tmp_path):
    import subprocess
    from src.ml.features import load_data, FLAGS
    from src.ml.pipeline import run

    probes = {"A":[], "B":[]}
    run(tmp_path,probes=probes)
    a,b,_ = load_data()
    cols = ["Type","Age","Breed1","Breed2","Color1","Vaccinated","Fee","PhotoAmt","Health"]
    records = a[cols].copy()
    records["length"] = a.Description.fillna("").str.strip().str.len().clip(0,2000)
    payload = {}
    for key,frame in [("A",records),("B",b[FLAGS])]:
        *folds, full = probes[key]
        assert len(folds)==5 and sorted(i for idx,_,_ in folds for i in idx)==list(range(len(frame)))
        payload[key] = dict(rows=frame.astype(int).values.tolist(),
                            folds=[dict(indices=idx.tolist(),model=m,y=y.tolist()) for idx,m,y in folds],
                            full=full[2].tolist())
    # No raw text, identifiers or targets. Pass numeric inputs in memory only.
    check = (ROOT/'tests/score_probes.js').read_text()
    encoded = json.dumps(payload,separators=(',',':'),allow_nan=False)
    node = check + """
    import * as engine from './web/engine.mjs';
    import fs from 'node:fs';
    const model=JSON.parse(fs.readFileSync('web/model/pawyyield_models.json','utf8'));
    console.log(JSON.stringify(verifyProbes(engine,model,JSON.parse(fs.readFileSync(0,'utf8')))));
    """
    results = {'node':json.loads(subprocess.check_output(
        ['node','--input-type=module','-e',node],cwd=ROOT,input=encoded,text=True))}
    with sync_playwright() as pw:
        chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
        browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN',str(chrome) if chrome.exists() else None))
        page=browser.new_page()
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.on('console',lambda m:errors.append(m.text) if m.type=='error' else None)
        page.goto(site)
        model_path='model/pawyyield_models.json'
        assert page.request.get(site+model_path).body()==(ROOT/'web'/model_path).read_bytes()
        results['chrome']=page.evaluate("async data=>{"+check+"""
            const engine=await import('./engine.mjs');
            const model=await (await fetch('model/pawyyield_models.json')).json();
            return verifyProbes(engine,model,JSON.parse(data));
        }""",encoded)
        assert not errors
        browser.close()
    for runtime,summary in results.items():
        for k,res in summary.items():
            assert res['count']==sum(f['count'] for f in res['heldOut'])>=50
            assert max(res['maxOOF'],res['maxRelease'])<1e-12
            print(runtime,k,res['count'],'OOF',res['maxOOF'],'release',res['maxRelease'])
    if os.environ.get('PAWYIELD_EVIDENCE'):
        (ROOT/'reports/parity.json').write_text(json.dumps(results,indent=2)+'\n')
