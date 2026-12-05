/* SSYN virtual lab: real PicoDrive 68000 execution, JS reference adapter only.
 * Upstream emulator is fetched separately from the pinned Genesis.js revision.
 * This is NOT Xtensa emulation and does NOT test radio, electrical or P2 timing.
 */
function runLab(raw, rom, mode='normal', actions=3) {
  let a=raw.indexOf("WebAssembly={Memory:"),b=raw.indexOf(";WebAssembly.isWasm2js",a);
  if(a<0||b<a)throw Error('Unexpected PicoDrive wrapper');
  let core=raw.slice(a+"WebAssembly=".length,b);
  function once(old,replacement){if(core.split(old).length!==2)throw Error('Unexpected emulator hook '+old);core=core.replace(old,replacement)}
  once("function jr(e,r){","function jr(e,r){E.sn_write(e,r,i[14994]-i[51346]);");
  once("function Oa(e){","function Oa(e){var sn=E.sn_read(e,i[14994]-i[51346]);if(sn>=0)return sn;");
  const pure=new Function("return ("+core+")")();
  const crc=p=>{let c=65535;for(const v of p){c^=v<<8;for(let i=0;i<8;i++)c=((c<<1)^((c&32768)?4129:0))&65535}return c};
  let m={phase:"LEGACY",high:true,last:0,magic:0,candidate:false,bytes:[],bit:0,out:-1,tx:[],pos:0}, events=[],timings=[],history=[],sessions=[],session=null,heap;
  const range=(x,lo,hi)=>x>=lo&&x<=hi;
  function abort(reason,dt){if(m.phase!=="LEGACY")events.push({abort:reason,phase:m.phase,dt,bytes:m.bytes.slice(),bit:m.bit});m.phase="LEGACY";m.magic=0;m.candidate=false;m.out=-1;m.bit=0;m.bytes=[];session=null}
  function edge(high,t){
    if(m.phase!=="LEGACY"&&t-m.last>25000)abort("timeout",t-m.last);
    if(m.phase==="LEGACY"&&t-m.last>15000){m.magic=0;m.candidate=false}
    if(high===m.high)return;
    const dt=t-m.last;m.high=high;m.last=t;
    history.push([t,+high]);if(history.length>9)history.shift();
    if(session)session.edges.push([t,+high]);
    if(m.phase==="LEGACY"){
      if(!high){if(dt>=10000){m.magic=0;m.candidate=true}else if(m.magic&&range(dt,800,1200))m.candidate=true;else{m.magic=0;m.candidate=false}}
      else if(m.candidate){m.candidate=false;let key=[3000,5000,3000,7000][m.magic];if(range(dt,key-200,key+200)){if(++m.magic===4){m.phase="ACK";events.push({magic:"accepted",t});m.magic=0;session={edges:history.map(e=>e.slice()),reads:[]};sessions.push(session)}}else m.magic=0}
      else m.magic=0;return;
    }
    if(m.phase==="ACK"){
      if(!high&&range(dt,20,250)){m.out=10;return}
      if(high&&range(dt,40,200)){m.phase="RX";m.out=-1;return}
      return abort("ACK timing",dt);
    }
    if(m.phase==="RX"){
      if(!high){if(!range(dt,20,250))abort("RX gap",dt);return}
      timings.push(dt);let v=range(dt,30,50)?0:range(dt,90,110)?1:-1;
      if(v<0)return abort("RX pulse",dt);
      if(m.bit===0)m.bytes.push(0);m.bytes[m.bytes.length-1]|=v<<m.bit;m.bit=(m.bit+1)%8;
      if(m.bit===0&&m.bytes.length>=6&&m.bytes.length===m.bytes[5]+8){
        let q=m.bytes,c=crc(q.slice(2,-2));if(q[0]!==165||q[1]!==90||q[2]!==1||q[5]>32||q[q.length-2]!==c>>8||q[q.length-1]!==(c&255))return abort("frame CRC/header",dt);
        let payload=q[3]===1?[0,...q.slice(6,-2)]:q[3]===2?[0,2]:q[3]===3?[0,65]:[2];
        let tx=[165,90,1,q[3]|128,(q[4]+(mode==="sequence"?1:0))&255,payload.length,...payload];c=crc(tx.slice(2));tx.push(c>>8,(c&255)^(mode==="crc"?1:0));m.tx=tx;m.pos=0;m.phase="TX";
        events.push({request:q.slice(),response:tx.slice()});
        session.request=q.slice();session.response=tx.slice();
      }return;
    }
    if(m.phase==="TX"){
      if(!high){if(!range(dt,20,m.pos?250:25000))return abort("TX gap",dt);m.out=m.tx[m.pos>>1]>>(4*(m.pos%2))&15;return}
      m.out=-1;if(!range(dt,40,200))return abort("TX pulse",dt);
      if(++m.pos===m.tx.length*2){events.push({completed:true});m.phase="LEGACY";m.bytes=[];m.bit=0;session.complete=true;session=null}return;
    }
  }
  let imp={__syscall_fcntl64:()=>-9,__syscall_ioctl:()=>-25,__syscall_openat:()=>-2,emscripten_asm_const_int:()=>0,emscripten_date_now:()=>0,emscripten_resize_heap:()=>0,fd_close:()=>8,fd_read:()=>8,fd_seek:()=>8,
    fd_write:(fd,iov,cnt,ptr)=>{let d=new DataView(heap.buffer),n=0;for(let i=0;i<cnt;i++)n+=d.getUint32(iov+i*8+4,true);d.setUint32(ptr,n,true);return 0},
    sn_write:(e,r,t)=>{if(mode!=="absent"&&(e&30)===2)edge(!!(r&64),Math.round(t/7.670454))},
    sn_read:(e,t)=>{if(mode!=="absent"&&e===0&&!m.high&&m.out>=0){if(session)session.reads.push([Math.round(t/7.670454),m.out]);return 0x30|m.out}return -1}};
  const ex=new pure.Instance({}, {env:imp,wasi_snapshot_preview1:imp}).exports;
  heap=new Uint8Array(ex.memory.buffer);ex.__wasm_call_ctors();ex.pico_init();
  heap.set(rom,ex.pico_get_rom_buffer(rom.length));const name=ex.malloc(32);heap.set([...Array.from("synapse.bin",x=>x.charCodeAt(0)),0],name);
  if(ex.pico_load_rom(name)!==1)throw Error('PicoDrive ROM load failed');
  function frames(n){while(n--)ex.pico_run_frame()}
  function press(key){ex.pico_set_input(0,ex["pico_get_button_"+key]());frames(6);ex.pico_set_input(0,0);frames(8)}
  function state(){if(!ex.pico_state_save())throw Error('Savestate failed');let base=ex.pico_get_state_buffer();let v=new DataView(heap.buffer);if(heap[base+113]!==2||v.getUint32(base+114,true)!==65536)throw Error('Unexpected WRAM chunk layout');let p=base+118;return Object.fromEntries([["seq",100],["error",101],["flags",102],["op",103],["result",104],["busy",105],["key",98]].map(([k,x])=>[k,heap[p+(x^1)]]))}
  frames(90);for(let j=0;j<5;j++)press("down");
  let states=[],shots=[];
  for(let j=0;j<actions;j++){if(j)press("right");press("start");frames(25);states.push(state());if(mode==="normal"){let w=ex.pico_get_video_width(),h=ex.pico_get_video_height();shots.push({w,h,pixels:Array.from(new Uint16Array(heap.buffer,ex.pico_get_video_buffer(),w*h))})}}
  return {states,events,timings,sessions,shots};
}
function decode64(s){const abc="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";let v=0,n=0,b=[];for(const ch of s){if(ch==="=")break;const j=abc.indexOf(ch);if(j<0)continue;v=(v<<6)|j;n+=6;if(n>=8){n-=8;b.push((v>>n)&255)}}return Uint8Array.from(b)}
function patchRom(original){let b=Uint8Array.from(original);if(b.length!==16384||b[0x23fa]!==3||b[0x23fb]!==0||b[0x23fc]!==0x66||b[0x23fd]!==0x1c)throw Error('Unexpected ROM code');b[0x23fc]=0x67;let sum=0;for(let i=0x200;i<b.length;i+=2)sum=(sum+(b[i]<<8)+b[i+1])&65535;b[0x18e]=sum>>8;b[0x18f]=sum&255;if(sum!==0xf3b7)throw Error('ROM checksum');return b}
function testLab(raw,original){
  const patched=patchRom(original);
  const old=runLab(raw,original,'normal',1),good=runLab(raw,patched,'normal',3),absent=runLab(raw,patched,'absent',1),crc=runLab(raw,patched,'crc',1),seq=runLab(raw,patched,'sequence',1);
  const checks={original_rejected:old.states[0].error===2,corrected_ping:good.states[0].error===0&&good.states[0].op===1,corrected_caps:good.states[1].error===0&&good.states[1].result===2,corrected_status:good.states[2].error===0&&good.states[2].flags===65,absent_adapter:absent.states[0].error===1,corrupt_response_crc:crc.states[0].error===3,wrong_response_sequence:seq.states[0].error===4,completed_sessions:good.sessions.length===3&&good.sessions.every(x=>x.complete)};
  return {patched,checks,old,good,absent,crc,seq}
}
if(typeof module!=='undefined')module.exports={runLab,testLab,patchRom};
