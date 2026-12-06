"""Independent instruction/VDP subset harness, using actual C transport/codec.
Not a full 68000 emulator; approximate bus timing, no ares or real XInput.
"""
import ctypes,struct,sys
from pathlib import Path
from build_text_rom import build,PORT,CTRL,DATA,HIGH,LOW,PREV,SEEN,DONE,ACK,RESP
from PIL import Image
ROOT=Path(__file__).parent
lib=ctypes.CDLL(str(ROOT/'test-fixtures/model.so'))

def signed(w):return w-65536 if w&32768 else w
class Model:
 def __init__(self,rom,enabled=1,status=0,start=False):
  self.rom=rom;self.pc=0x200;self.d=[0]*8;self.mem={};self.vram=bytearray(65536);self.cram=bytearray(128);self.va=0;self.vmode=0;self.regs={};self.z=False;self.c=False;self.stack=[];self.clocks=0;self.high=1;self.overlay=-1;self.start=start;self.edges=[];lib.init(enabled,status)
 def w(self):v=struct.unpack_from('>H',self.rom,self.pc)[0];self.pc+=2;return v
 def l(self):return (self.w()<<16)|self.w()
 def read(self,a):
  if a==PORT:
   pad=0x7f if self.high else (0x13 if self.start else 0x33)
   return (pad&0xf0)|self.overlay if self.overlay>=0 else pad
  return self.mem.get(a,0)
 def write(self,a,v,size):
  if a==PORT:
   h=bool(v&64)
   if h!=self.high:
    us=int(self.clocks/7.670454);self.overlay=lib.edge(int(h),us);self.high=h;self.edges.append((h,us,self.overlay))
  elif a==CTRL:
   if size==2 and v&0xc000==0x8000:self.regs[(v>>8)&31]=v&255
   elif size==4:self.va=((v>>16)&0x3fff)|((v&3)<<14);self.vmode=(v>>30)&3
   else:raise AssertionError(('VDP cmd',hex(v),size))
  elif a==DATA:
   target=self.cram if self.vmode==3 else self.vram
   for i in range(size//2):
    target[self.va%len(target):(self.va%len(target))+2]=(v>>(8*(size-2-i*2))&65535).to_bytes(2,'big');self.va=(self.va+self.regs.get(15,2))&65535
  elif a>=0xff0000:self.mem[a]=v&255
 def step(self):
  pc=self.pc;op=self.w();cycles=8
  if op==0x46fc:self.w();cycles=12
  elif op in (0x13fc,0x33fc,0x23fc):
   size={0x13fc:1,0x33fc:2,0x23fc:4}[op];v=self.l() if size==4 else self.w();a=self.l();cycles=28 if size==4 else 20;self.clocks+=cycles;self.write(a,v,size);return
  elif op==0x1039:self.d[0]=(self.d[0]&~255)|self.read(self.l());cycles=16
  elif op==0x13c0:a=self.l();self.write(a,self.d[0],1);cycles=16
  elif op==0x33c0:a=self.l();self.write(a,self.d[0],2);cycles=16
  elif op in (0x303c,0x323c,0x383c):self.d[(op>>9)&7]=self.w();cycles=8
  elif op==0x7000:self.d[0]=0;self.z=True;cycles=4
  elif op==0xe808:self.d[0]=(self.d[0]&~255)|((self.d[0]&255)>>4);cycles=14
  elif op==0x0200:self.d[0]&=self.w();self.z=self.d[0]==0;cycles=8
  elif op==0x0600:self.d[0]=(self.d[0]+self.w())&255;cycles=8
  elif op==0x0800:self.z=not bool(self.d[0]&(1<<self.w()));cycles=10
  elif op in (0x0c00,0x0c39):v=self.w()&255;x=self.read(self.l()) if op==0x0c39 else self.d[0]&255;self.z=x==v;self.c=x<v;cycles=20 if op==0x0c39 else 8
  elif op&0xfff8==0x51c8:
   r=op&7;at=self.pc;delta=signed(self.w());self.d[r]=(self.d[r]-1)&65535
   if self.d[r]!=65535:
    if delta==-2: # tight DBRA delay, exact cycle sum
     cycles=10*(self.d[r]+1)+14;self.d[r]=65535
    else:self.pc=at+delta;cycles=10
   else:cycles=14
  elif op in (0x6000,0x6100,0x6500,0x6600,0x6700):
   at=self.pc;delta=signed(self.w());take={0x6000:True,0x6100:True,0x6500:self.c,0x6600:not self.z,0x6700:self.z}[op]
   if take:
    if op==0x6100:self.stack.append(self.pc)
    self.pc=at+delta
   cycles=18 if op==0x6100 else 10 if take else 12
  elif op==0x4e75:self.pc=self.stack.pop();cycles=16
  else:raise AssertionError((hex(pc),hex(op)))
  self.clocks+=cycles
 def line(self,row):return ''.join(chr(struct.unpack_from('>H',self.vram,0xc000+128*row+2*x)[0] or 32) for x in range(40)).strip()
 def run_until(self,predicate,limit=1500000):
  for i in range(limit):
   self.step()
   if i%100==0 and predicate():return
  raise AssertionError(('timeout',hex(self.pc),self.line(13)))
 def screenshot(self,path):
  img=Image.new('RGB',(320,224));pixels=img.load()
  for y in range(224):
   for x in range(320):
    tile=struct.unpack_from('>H',self.vram,0xc000+128*(y//8)+2*(x//8))[0]&2047
    byte=self.vram[tile*32+4*(y%8)+(x%8)//2];idx=byte&15 if x%2 else byte>>4
    color=struct.unpack_from('>H',self.cram,idx*2)[0];pixels[x,y]=tuple(((color>>s)&14)*255//14 for s in (0,4,8))
  img.resize((960,672),Image.Resampling.NEAREST).save(path)

rom,labels,end=build()
for enabled,status,want,requests in [(1,0,'OK - HOST ACCEPTED',1),(1,1,'BAD ARGUMENT',1),(1,2,'UNSUPPORTED BACKEND',0),(1,3,'HOST IO ERROR',1),(0,0,'NO ACK - CHECK PAD/PORT',0)]:
 m=Model(rom,enabled,status);m.run_until(lambda: want in m.line(13));assert lib.requests()==requests,(lib.requests(),requests);assert m.line(5)=='START OBSERVED: NO';assert 'AUTOMATIC' in m.line(7);print(m.line(13),'|',m.line(9),'|',m.line(11));
 if enabled and status==0:
  m.screenshot(ROOT/'preview_model.png');m.run_until(lambda: m.pc==labels['poll']);m.start=True;m.run_until(lambda: lib.requests()==2);m.run_until(lambda: want in m.line(13));assert 'YES' in m.line(5);assert 'START BUTTON' in m.line(7);print('START retry and latch: PASS')
print('5 outcome cases + START retry: instruction/VDP subset + actual C transport model PASS')
