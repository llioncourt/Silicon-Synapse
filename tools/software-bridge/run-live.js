/* Candidate adapter for existing SSYN-006 PicoDrive harness. No JS protocol model. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const [harness,upstream,romFile]=process.argv.slice(2);if(!harness||!upstream||!romFile)throw Error('Usage: node run-live.js PATH/picodrive_db9.js PATH/Genesis.js PATH/SSYN-005D-DB9-TEST.bin');
const blob=fs.readFileSync(harness);const gitHash=crypto.createHash('sha1').update(`blob ${blob.length}\0`).update(blob).digest('hex');assert.equal(gitHash,'7796c1b7f99d0bd5d460060e8edb9a0bb655ff47','unexpected harness revision');
const rom=fs.readFileSync(romFile);assert.equal(crypto.createHash('sha256').update(rom).digest('hex'),'da9b0b6722d269b13d1dea2f6f197c37db6f5691bcc1fea8df5158f0b5d7fe8d','unexpected ROM');
const raw=fs.readFileSync(upstream,'utf8');const wasm=new WebAssembly.Module(fs.readFileSync(path.join(__dirname,'bridge.wasm')));let b;
let src=blob.toString('utf8');const oldStart='sn_write:(e,r,t)=>',oldEnd='return -1}};';const start=src.indexOf(oldStart),end=src.indexOf(oldEnd,start);assert(start>=0&&end>start&&src.indexOf(oldStart,start+1)<0,'unexpected hook anchors');
src=src.slice(0,start)+`sn_write:(e,r,t)=>{if((e&30)===2){const rc=b.bridge_edge(Number(!!(r&64)),Math.round(t/7.670454)>>>0);if(rc===-2)throw Error('C service failed')}},
    sn_read:(e,t)=>{if(e!==0)return -1;const n=b.bridge_read(Math.round(t/7.670454)>>>0);return n<0?-1:0x30|n}};`+src.slice(end+oldEnd.length);
const mod={exports:{}};new Function('module','b',src)(mod,undefined); // syntax check; real closure constructed below
function run(enabled,actions){b=new WebAssembly.Instance(wasm).exports;b.bridge_init(enabled,0,65);const m={exports:{}};new Function('module','b',src)(m,b);const r=m.exports.runLab(raw,rom,'normal',actions);return {states:r.states,services:b.bridge_services(),completed:b.bridge_completed()}}
const positive=run(1,3),absent=run(0,1);console.log(JSON.stringify({positive,absent,note:'Host C/WASM, fixture flags 0x41; no RF or Xtensa execution'},null,2));assert.equal(positive.completed,3);assert.equal(positive.services,3);assert.deepEqual(positive.states.map(x=>[x.op,x.error]),[[1,0],[2,0],[3,0]]);assert.equal(positive.states[1].result,2);assert.equal(positive.states[2].flags,65);assert.equal(absent.states[0].error,1);assert.equal(absent.services,0);
