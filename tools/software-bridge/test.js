const fs=require('node:fs'), assert=require('node:assert/strict'), path=require('node:path');
const b=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync(path.join(__dirname,'bridge.wasm')))).exports;
const rows=fs.readFileSync(path.join(__dirname,'trace.txt'),'utf8').trim().split(/\r?\n/).map(s=>s.split(',').map(Number));
let edges=0,nibbles=0;
for(let i=0;i<rows.length;i+=4){const [d,expected,q,resp]=rows.slice(i,i+4);let t=0,got=[];b.bridge_init(1,0,65);for(let j=1;j<d.length;j++){t+=d[j];const high=Number(j%2===0);const r=b.bridge_edge(high,t);assert.notEqual(r,-2);if(!high&&r>=0){assert.equal(b.bridge_read(t+1),r);got.push(r)}}assert.deepEqual(got,expected);assert.equal(b.bridge_completed(),1);assert.equal(b.bridge_services(),1);assert.equal(b.bridge_phase(),0);const decoded=[];for(let j=1;j<got.length;j+=2)decoded.push(got[j]|got[j+1]<<4);assert.deepEqual(decoded,resp);edges+=d.length-1;nibbles+=got.length;console.log(`PASS opcode=${q[3]} edges=${d.length-1} nibbles=${got.length}`)}
assert.equal(edges,550);assert.equal(nibbles,63);
// No adapter: captured inputs cannot produce any DB9 reply.
b.bridge_init(0,0,0);let t=0;for(let j=1;j<rows[0].length;j++){t+=rows[0][j];assert.equal(b.bridge_edge(Number(j%2===0),t),-1)}assert.equal(b.bridge_services(),0);console.log('PASS disabled adapter');
// Timeout during active session clears output; fresh handshake recovers.
b.bridge_init(1,0,65);t=0;for(let j=1;j<=9;j++){t+=rows[0][j];b.bridge_edge(Number(j%2===0),t)}assert.equal(b.bridge_read(t),10);assert.equal(b.bridge_read(t+25001),-1);assert.equal(b.bridge_phase(),0);console.log('PASS timeout releases bus');
console.log(`PASS ${edges} recorded transitions, ${nibbles} nibbles; status=0x41 is a fixture, not Bluetooth evidence.`);
function frame(op,seq,data){let a=[165,90,1,op,seq,data.length,...data];let c=65535;for(const x of a.slice(2)){c^=x<<8;for(let k=0;k<8;k++)c=((c<<1)^((c&32768)?4129:0))&65535}return [...a,c>>8,c&255]}
function send(q){b.bridge_init(1,0,0);let t=0;function e(high,dt){t+=dt;return b.bridge_edge(high,t)}for(const [i,p] of [3000,5000,3000,7000].entries()){e(0,i?1000:12000);e(1,p)}assert.equal(e(0,73),10);e(1,63);for(const v of q)for(let k=0;k<8;k++){e(0,110);e(1,(v>>k&1)?100:40)}return {e}}
let q=frame(4,7,[100,200,0,250]);let s=send(q);assert.equal(b.bridge_services(),1);let expected=frame(132,7,[2]), got=[];for(let i=0;i<expected.length*2;i++){got.push(s.e(0,i?110:5000));s.e(1,63)}assert.deepEqual(got,expected.flatMap(v=>[v&15,v>>4]));assert.equal(b.bridge_completed(),1);console.log('PASS valid RUMBLE returns UNSUPPORTED (production core has no rumble backend)');
q=frame(1,8,[83]);q[q.length-1]^=1;send(q);assert.equal(b.bridge_services(),0);assert.equal(b.bridge_phase(),0);console.log('PASS corrupted request CRC rejected');
