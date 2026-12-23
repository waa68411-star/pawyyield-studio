import fs from 'node:fs';
import assert from 'node:assert/strict';
import {test} from 'node:test';
import {predict,profile,pixels,photoVector,telemetry,needsReview,economics,coach} from '../web/engine.mjs';
const read=file=>JSON.parse(fs.readFileSync(new URL('../'+file,import.meta.url)));
const models=read('web/model/pawyyield_models.json'),metrics=read('reports/metrics.json');
test('released models match the training report and cohort constraints',()=>{
  assert.equal(models.version,2);
  assert.deepEqual(models.provenance,metrics.provenance);
  assert.equal(models.showcase.length,6);
  assert.ok(models.showcase.every(p=>p.cohort>=100&&predict(models.A,profile(p))>0));
  assert.ok(Math.abs(predict(models.B,photoVector(models.B))-metrics.B.mean)<1e-12);
  assert.equal(models.B.mae,metrics.B.comparison.Ridge.mae);
  assert.equal(photoVector(models.B,{0:0,1:1})[1],1);
});
test('pixel and profile edge cases remain finite',()=>{
  for(const v of [0,255]){
    const z=pixels(new Uint8Array(96*96*4).fill(v),1,50000);
    assert.ok(z.blank&&z.q.every(Number.isFinite));
    assert.equal(coach(z.q).length,3);
  }
  for(const Age of [-1,NaN,Infinity,1e250]) {
    const x=profile({Age,Description:'☺'.repeat(8000),Fee:Age});
    assert.ok(x.every(Number.isFinite));
    assert.ok(predict(models.A,x)>=0&&predict(models.A,x)<=1);
  }
  assert.ok(needsReview(telemetry(Array(16).fill(31),true,true,Array(16).fill('same'))));
  assert.ok(!needsReview([.5,0,0,0,0]));
  assert.ok(telemetry([],false,false,[]).every(Number.isFinite));
});
test('economics and cap reproduce the notebook',()=>{
  for(const [k,v] of Object.entries(models.scenarios))assert.deepEqual(economics(...v),metrics.economics[k]);
  assert.equal(economics(0,0,999999).match,50);
});
