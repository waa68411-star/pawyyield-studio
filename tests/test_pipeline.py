import gzip
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile

import nbformat
import numpy as np
from PIL import Image

from src.ml.features import load_data, adoption_features, pixel_features
import pytest
from src.ml.features import FLAGS, input_root, discover, showcase
from src.ml.models import components, groups_cv

ROOT = Path(__file__).resolve().parents[1]
BOOK = ROOT/'notebooks/pawyyield_ml_pipeline.ipynb'
ARTIFACT = 'web/model/pawyyield_models.json'


def test_starter_layout_and_zip(tmp_path):
    base = tmp_path/'kaggle/input/competitions'
    train = base/'petfinder-adoption-prediction'/'train'
    train.mkdir(parents=True)
    with pytest.raises(FileNotFoundError):
        load_data(base)
    tables = discover(input_root())
    for k, df in tables.items():
        if k=='pawpularity':
            with zipfile.ZipFile(base/'petfinder-pawpularity-score.zip','w') as z:
                z.writestr('train.csv',df.to_csv(index=False))
        else:
            df.to_csv(train/(k+'.csv'),index=False)
    a,b,info = load_data(tmp_path/'kaggle/input')
    assert (len(a),len(b),info["images_read"])==(14993,9912,0)
    assert (info['breeds'],info['colors'],info['states'],info['represented'])==(307,7,15,14)
    assert list(b.columns)==["Id",*FLAGS,"Pawpularity"]
    assert np.isfinite(adoption_features(a)).all()


def test_leakage_and_metrics():
    a,b,_ = load_data()
    X = adoption_features(a)
    y = (a.AdoptionSpeed==4).astype(int).to_numpy()
    groups = components(a)
    # Neither labels nor identifiers are available as model features.
    changed = a.assign(AdoptionSpeed=0,PetID='',RescuerID='',Region='',State=0)
    np.testing.assert_array_equal(X,adoption_features(changed))
    assert set(FLAGS).isdisjoint({'Id','Pawpularity'})
    assert b.Id.is_unique and a.PetID.is_unique
    for train,test in groups_cv(X,y,groups,5):
        assert set(a.RescuerID.iloc[train]).isdisjoint(a.RescuerID.iloc[test])
        for tr,te in groups_cv(X[train],y[train],groups[train],3):
            assert set(train[tr]).isdisjoint(test)
            assert set(train[te]).isdisjoint(test)
    report=json.loads((ROOT/'reports/metrics.json').read_text())
    for problem,n in [('A',14993),('B',9912)]:
        splits=report[problem]['split_audit']
        assert len(splits)==5 and sum(s['n'] for s in splits)==n
        for split in splits:
            assert not any(split.get('overlap',{}).values()) and not split.get('id_overlap',0)
    for model in report['A']['comparison'].values():
        bins=model['reliability']
        assert sum(s[0] for s in bins)==14993
        assert model['ece']==pytest.approx(sum(n*abs(p-o) for n,p,o in bins)/14993)
        assert 0<model['brier']<1
    assert sum(v['n'] for v in report['A']['states'].values())==len(a)
    assert sum(v['n'] for v in list(report['A']['subgroups'].values())[:2])==len(a)
    assert showcase(a)==json.loads((ROOT/ARTIFACT).read_text())['showcase']


def test_transform_parity():
    # No text from the input table leaves the Python process.
    a,_,_ = load_data()
    a = a.head(25).copy()
    a['Description'] = ['  ☺🐾 '*i for i in range(25)]
    a = a[['Type','Age','Breed1','Breed2','Color1','Vaccinated','Fee','Description','Health','PhotoAmt']]
    rgb = np.random.default_rng(123).integers(0,256,(96,96,3),dtype=np.uint8)
    js = """import {profile,pixels} from './web/engine.mjs';
    import fs from 'node:fs';
    const {rows,data}=JSON.parse(fs.readFileSync(0,'utf8'));
    console.log(JSON.stringify([rows.map(profile),pixels(data,96,96).q]))"""
    payload = dict(rows=a.to_dict('records'),data=np.array(Image.fromarray(rgb).convert('RGBA')).flatten().tolist())
    out = subprocess.check_output(['node','--input-type=module','-e',js],cwd=ROOT,input=json.dumps(payload),text=True)
    X,q = json.loads(out)
    np.testing.assert_allclose(X,adoption_features(a),atol=1e-9)
    np.testing.assert_allclose(q,pixel_features(Image.fromarray(rgb)),atol=1e-9)


def test_notebook_and_pipeline(tmp_path):
    env = dict(os.environ,MPLBACKEND='Agg',PAWYIELD_INPUT=str(input_root()),PAWYIELD_OUT=str(tmp_path/'cli'))
    subprocess.run([sys.executable,'-m','src.ml.pipeline'],cwd=ROOT,env=env,check=True,stdout=subprocess.DEVNULL)
    out = tmp_path/'notebook'
    env['PAWYIELD_OUT']=str(out)
    subprocess.run([sys.executable,'-m','nbconvert','--execute','--to','notebook',str(BOOK),
                    '--ExecutePreprocessor.timeout=900','--output',str(tmp_path/'executed.ipynb')],
                   cwd=ROOT,env=env,check=True)
    b = nbformat.read(tmp_path/'executed.ipynb',4)
    for cell in b.cells:
        if cell.cell_type=='code':
            assert cell.execution_count and not any(o.output_type=='error' for o in cell.outputs)
    for base in (out,tmp_path/'cli'):
        model=(base/ARTIFACT).read_bytes()
        summary=json.loads((base/'reports/metrics.json').read_text())
        assert len(gzip.compress(model,compresslevel=9,mtime=0))==summary['gzip_bytes']<150000
        assert model==(tmp_path/'cli'/ARTIFACT).read_bytes()
        plots=list((base/'figures').glob('*.png'))
        assert len(plots)==4
        for f in plots:
            with Image.open(f) as im:
                assert min(im.size)>500 and np.std(np.array(im))>10
        data=json.loads((base/ARTIFACT).read_text())
        assert data['provenance']['adoption_rows']==14993 and data['provenance']['photo_rows']==9912
        for key in 'AB':
            ref=json.loads((ROOT/ARTIFACT).read_text())
            np.testing.assert_allclose(data[key]['weights'],ref[key]['weights'],atol=1e-8)


def test_release_hygiene():
    assert len((ROOT/'WRITEUP.md').read_text().split())<1500
    forbidden = re.compile(r'(?:https?:)?//(?:[a-z0-9-]+\.)*petfinder\.my\b|[\w.+-]+@[\w.-]+\.[a-z]{2,}|'
                           r'-----BEGIN [A-Z ]*PRIVATE KEY-----|(?:gh[pousr]_|sk-|KGAT_)[\w-]{20,}|'
                           r'(?:password|api[_-]?key|access[_-]?token|secret)\s*[:=]\s*["\x27][^\s]{8,}',re.I)
    for path in ROOT.rglob('*'):
        if not path.is_file() or any(p.startswith('.') and p!='.github' for p in path.relative_to(ROOT).parts):
            continue
        if path.suffix=='.ipynb':
            cells=nbformat.read(path,4).cells
            chunks=[]
            for cell in cells:
                chunks.append(cell.source)
                for output in cell.get('outputs',[]):
                    chunks.append(str(output.get('text','')))
                    chunks.extend(str(v) for k,v in output.get('data',{}).items() if k.startswith('text/'))
            body='\n'.join(chunks)
        elif path.suffix in {'.py','.md','.html','.js','.mjs','.css','.json','.txt','.svg','.yml','.sh'}:
            body=path.read_text()
        else:
            continue
        assert not forbidden.search(body),path
