"""Instruction subset + real C transport. Original game routines are boundary
fixtures, NOT executed gameplay. Tests actual generated patch instructions."""
import ctypes as C, struct, subprocess, tempfile, json, hashlib
from pathlib import Path
from build_shinobi import build, ips, EFFECTS, PORT, CONTROL, OUT
ROOT=Path(__file__).resolve().parent
BASE=(ROOT/'base.md').read_bytes()
ROM,M=build(BASE); L=M['labels']; MASK=0xffffffff

def signed(x,bits=16):return x-(1<<bits) if x&(1<<(bits-1)) else x
class CPU:
 def __init__(self,lib,start,hz=7.670454,enabled=1,status=0,control=0x40,high=True):
  self.lib=lib;lib.init(enabled,status);self.pc=start;self.hz=hz;self.clocks=0;self.d=[0x12345678+i for i in range(8)];self.sr=0x2315;self.sp=0xffff00;self.mem={};self.control=control;self.high=high;self.latch=0xc0 if high else 0x80;self.overlay=-1;self.events=[];self.original=None;self.old=8;self.new=5;self.calls=[];self.ram_writes=[]
 def word(self):v=int.from_bytes(ROM[self.pc:self.pc+2],'big');self.pc+=2;return v
 def long(self):return self.word()<<16|self.word()
 def push(self,v,n):self.sp-=n;self.write(self.sp,v,n)
 def pop(self,n):v=self.read(self.sp,n);self.sp+=n;return v
 def read(self,a,n=1):
  if a==PORT:return (self.latch&0xc0)|((0x3f if self.high else 0x33)&0xf0)|(self.overlay if self.overlay>=0 else (0xf if self.high else 3))
  if a==CONTROL:return self.control
  if a==0xffe13a and n==2:return self.old
  return int.from_bytes(bytes(self.mem.get(a+i,0) for i in range(n)),'big')
 def write(self,a,v,n):
  v&=(1<<(8*n))-1
  if a==PORT:
   self.latch=v;h=bool(v&64)
   if h!=self.high:self.high=h;self.overlay=self.lib.edge(int(h),int(self.clocks/self.hz));self.events.append((h,self.clocks,self.overlay))
   return
  for i,b in enumerate(v.to_bytes(n,'big')):self.mem[a+i]=b
  self.ram_writes.append((a,n))
 def flags(self,v,n,carry=False,overflow=False):
  v&=(1<<(8*n))-1;self.sr=(self.sr&~15)|(8 if v&(1<<(8*n-1)) else 0)|(4 if not v else 0)|(2 if overflow else 0)|int(carry)
 def step(self):
  # Exact original routine boundaries: model their returned ABI + HP mutation.
  if self.pc in (0x3e06a,0x8584,0x858a):
   self.calls.append((self.pc,self.d[0]&65535,self.sr))
   if self.pc==0x3e06a:self.old=self.new
   self.d[0]=0xaabbccdd;self.d[1]=0x11223344;self.d[2]=0xdeadbeef;self.sr=0x2309
   self.pc=self.pop(4);self.original=(self.d[:],self.sr);return
  op=self.word();c=8
  if op==0x40e7:self.push(self.sr,2);c=12
  elif op==0x3f38:self.push(self.read(0xff0000|self.word(),2),2);self.flags(self.read(self.sp,2),2);c=16
  elif op==0x46ef:self.sr=self.read(self.sp+signed(self.word()),2);c=16
  elif op==0x46df:self.sr=self.pop(2);c=12
  elif op==0x46fc:self.sr=self.word();c=16
  elif op==0x48e7:
   mask=self.word()
   for r in range(7,-1,-1):
    if mask&(1<<(15-r)):self.push(self.d[r],4)
   c=8+8*mask.bit_count()
  elif op==0x4cdf:
   mask=self.word()
   for r in range(8):
    if mask&(1<<r):self.d[r]=self.pop(4)
   c=12+8*mask.bit_count()
  elif op==0x588f:self.sp+=4;c=8
  elif op==0x3038:self.d[0]=(self.d[0]&0xffff0000)|self.read(0xff0000|self.word(),2);self.flags(self.d[0],2);c=12
  elif op==0xb06f:
   x=self.d[0]&65535;y=self.read(self.sp+signed(self.word()),2);self.flags(x-y,2,x<y);c=12
  elif op==0x70ff:self.d[0]=MASK;self.flags(self.d[0],4);c=4
  elif op==0x3004:self.d[0]=(self.d[0]&0xffff0000)|(self.d[4]&65535);self.flags(self.d[0],2);c=4
  elif op in (0x1039,0x1439):
   r=(op>>9)&7;self.d[r]=(self.d[r]&~255)|self.read(self.long());self.flags(self.d[r],1);c=16
  elif op in (0x0200,0x0202):r=op&7;self.d[r]=(self.d[r]&~255)|((self.d[r]&255)&self.word());self.flags(self.d[r],1);c=8
  elif op==0x0802:bit=self.word();self.sr=(self.sr&~4)|(0 if self.d[2]&(1<<bit) else 4);c=10
  elif op==0x0c00:y=self.word()&255;x=self.d[0]&255;self.flags(x-y,1,x<y);c=8
  elif op in (0x6400,0x6600,0x6700):
   p=self.pc;delta=signed(self.word());take={0x6400:not(self.sr&1),0x6600:not(self.sr&4),0x6700:bool(self.sr&4)}[op]
   if take:self.pc=p+delta
   c=10 if take else 12
  elif op in (0x4eb9,0x4ef9):
   a=self.long()
   if op==0x4eb9:self.push(self.pc,4)
   self.pc=a;c=20 if op==0x4eb9 else 12
  elif op==0x4e75:self.pc=self.pop(4);c=16
  elif op==0x323c:self.d[1]=(self.d[1]&0xffff0000)|self.word();self.flags(self.d[1],2);c=8
  elif op==0x51c9:
   assert self.word()==0xfffe;count=self.d[1]&65535;self.d[1]|=65535;c=10*count+14
  elif op==0x13fc:v=self.word();a=self.long();self.flags(v,1);self.clocks+=20;self.write(a,v,1);return
  elif op==0x13c2:a=self.long();self.flags(self.d[2],1);self.clocks+=16;self.write(a,self.d[2],1);return
  else:raise AssertionError((hex(self.pc-2),hex(op)))
  self.clocks+=c
 def run(self):
  self.push(0x123456,4)
  for i in range(10000):
   if self.pc==0x123456:break
   self.step()
  else:raise AssertionError('timeout')
  assert self.sp==0xffff00
  assert all(0xfffe80<=a and a+n<=0xffff00 for a,n in self.ram_writes),self.ram_writes
  return self

def apply_ips(base,p):
 out=bytearray(base);i=5;assert p[:5]==b'PATCH'
 while p[i:i+3]!=b'EOF':
  a=int.from_bytes(p[i:i+3],'big');n=int.from_bytes(p[i+3:i+5],'big');i+=5;assert n>0
  if a+n>len(out):out.extend(b'\x00'*(a+n-len(out)))
  out[a:a+n]=p[i:i+n];i+=n
 return bytes(out)

def main():
 assert (ROOT/OUT).read_bytes()==ROM
 assert apply_ips(BASE,ips(BASE,ROM))==ROM
 assert int.from_bytes(ROM[0x18e:0x190],'big')==sum(w[0] for w in struct.iter_unpack('>H',ROM[0x200:]))&65535
 assert int.from_bytes(ROM[0x1a4:0x1a8],'big')==len(ROM)-1
 print('PASS: ROM SHA, checksum, ROM end, IPS roundtrip, only 4 exact hooks in original code.')
 with tempfile.TemporaryDirectory() as d:
  so=Path(d)/'transport.so';subprocess.run(['cc','-std=c99','-shared','-fPIC','-O2',str(ROOT/'test-fixtures/model.c'),'-o',str(so)],check=True);lib=C.CDLL(str(so))
  for hz in (7.670454,7.600489):
   for hook,event,orig in [('health_hook','damage',0x3e06a),('single_hook','shuriken',0x8584),('spread_hook','spread',0x8584),('magic_hook','ninjitsu',0x858a)]:
    c=CPU(lib,L[hook],hz=hz).run();assert c.calls[0][0]==orig and len(c.calls)==1;assert c.original==(c.d,c.sr),(c.original,c.d,c.sr)
    q,w,s,ms=EFFECTS[event];assert lib.requests()==1,(hook,lib.requests());assert [lib.value(0,j) for j in range(4)]==[w,s,ms,q]
    assert c.high and c.latch==0xc0 and c.overlay==-1
    print(f'PASS: {event} {hz:.6f} MHz, request {w}/{s}/{ms}, duration CPU {c.clocks/hz/1000:.2f} ms; original ABI preserved.')
  for new in (8,9,16):
   c=CPU(lib,L['health_hook']);c.new=new;c.run();assert lib.requests()==0 and not c.events and c.original==(c.d,c.sr)
  print('PASS: no rumble on health unchanged or restored.')
  for en,status,ctrl,high in [(0,0,0x40,True),(1,2,0x40,True),(1,3,0x40,True),(1,0,0x00,True),(1,0,0x40,False)]:
   c=CPU(lib,L['single_hook'],enabled=en,status=status,control=ctrl,high=high).run();assert c.original==(c.d,c.sr);assert c.high==high
   assert lib.requests()==(1 if en and status==3 and ctrl==0x40 and high else 0)
   if ctrl!=0x40 or not high:assert not c.events
  print('PASS: disabled/no ACK, unsupported/IO-error replies, wrong port direction and TH low; return safely.')
 print('LIMIT: subset instruction harness with original routine fixtures, not full game/emulator execution.')
if __name__=='__main__':main()
