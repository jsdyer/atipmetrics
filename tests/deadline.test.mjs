import { readFileSync } from 'node:fs';
import test from 'node:test';
import assert from 'node:assert/strict';
import {
  DEFAULT_OFFICE, deadlineTotals, deadlinePair, changeInPoints,
} from '../deadline-model.mjs';

const data = JSON.parse(readFileSync(new URL('../data.json', import.meta.url), 'utf8'));

test('the 2024–25 access comparison reverses without IRCC', () => {
  const pair = deadlinePair(data, 'ati', '2024-25', DEFAULT_OFFICE);
  const counts = lens => pair.map(p => [p[lens].onTime,p[lens].closed,p[lens].folders]);
  assert.deepEqual(counts('all'), [[191061,252406,76],[167800,215029,78]]);
  assert.deepEqual(counts('others'), [[33309,47644,70],[23453,36361,65]]);
  assert.deepEqual(counts('only'), [[157752,204762,77],[144347,178668,81]]);
  assert.equal(pair[1].share, 178668/215029);
  assert.equal(changeInPoints(pair,'all').toFixed(1),'2.3');
  assert.equal(changeInPoints(pair,'others').toFixed(1),'-5.4');
});

test('count files once each, regardless of how many closed at each office', () => {
  const row = (closed, onTime) => ['office',3000, 0, closed, 0, 0, onTime];
  const totals = deadlineTotals([
    row(1,0), row(99,99), row(0,null), row(null,null), row(2,3), row(300,null),
    row(3,1.1), row(10,-1),
  ]);
  assert.deepEqual(totals, {
    closed:100, onTime:99, included:2, missing:5, rows:8, rate:0.99, folders:99,
  });
  assert.equal(deadlineTotals([row(0,0)]).rate,null);
  assert.equal(deadlineTotals([row(100,0)]).rate,0);
});

test('use the same Act and only the preceding fiscal year', () => {
  const pair = deadlinePair(data,'privacy','2024-25','Canada Revenue Agency');
  assert.deepEqual(pair.map(p => p.period), ['2023-24','2024-25']);
  assert.deepEqual(pair.map(p => p.all.closed), [174542,233829]);
  assert.deepEqual(pair.map(p => p.all.onTime), [140949,199103]);
  const gap = {years:{'2022-23':data.years['2022-23'],'2024-25':data.years['2024-25']}};
  const incomplete = deadlinePair(gap,'privacy','2024-25',DEFAULT_OFFICE);
  assert.equal(incomplete[0].source, undefined);
  assert.equal(changeInPoints(incomplete,'all'),null);
});

test('absent names, renamed institutions and zero closures stay distinct', () => {
  const snapshot = (name, n) => ({ati:{rows:[[name,4,0,n,0,0,n]]}});
  const example = {years:{'2022-23':snapshot('Old',2),'2023-24':snapshot('New',0)}};
  const pair = deadlinePair(example, 'ati','2023-24','New');
  assert.deepEqual(pair.map(p => p.only.rows), [0,1]);
  assert.deepEqual(pair.map(p => p.only.rate), [null,null]);
  assert.equal(pair[0].others.rate,1);
  assert.equal(pair[1].others.folders,null);
  assert.equal(changeInPoints(pair,'only'),null);
});

test('the next release reverses direction again without dropping the IRCC row', () => {
  const pair = deadlinePair(data,'ati','2025-26',DEFAULT_OFFICE);
  assert.equal(pair[1].sourceName,'Immigration, Refugees and Citizenship Canada');
  assert.deepEqual(pair.map(p => [p.all.onTime,p.all.closed]),[[167800,215029],[80785,145233]]);
  assert.deepEqual(pair.map(p => [p.others.onTime,p.others.closed]),[[23453,36361],[23983,35300]]);
  assert.equal(changeInPoints(pair,'all').toFixed(1),'-22.4');
  assert.equal(changeInPoints(pair,'others').toFixed(1),'3.4');
  assert.equal(pair[1].share,109933/145233);
});
