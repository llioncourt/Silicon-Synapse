import sys,ctypes as C,math,struct,csv,statistics
from pathlib import Path
import test_sonic as legacy
from build_motion import build_motion,HOOK,OUT
from build_sonic import ips,BASE_SHA,SITES
ROOT=Path(__file__).resolve().parent
BASE=legacy.BASE;ROM,M=build_motion(BASE);LEGACY=legacy.build(BASE)[0]
lib=C.CDLL(str(ROOT/'motion_model.so'))
lib.filter_step.argtypes=[C.c_uint,C.c_double,C.c_double,C.c_double,C.c_double]
lib.filter_step.restype=C.c_int
class CPU(legacy.CPU):
 def step(self):
  at=self.pc;op=self.word();c=8
  def low(r,v,bits):self.d[r]=(self.d[r]&~((1<<bits)-1))|(v&((1<<bits)-1))
  def add(a,b,bits):
   mask=(1<<bits)-1;x=a&mask;y=b&mask;r=(x+y)&mask;carry=x+y>mask;overflow=bool((~(x^y)&(x^r))&(1<<(bits-1)))
   self.flags(r,bits//8,carry,overflow);self.sr=(self.sr&~16)|(16 if carry else 0);return r
  if op==0x2f00:self.push(self.d[0],4);self.flags(self.d[0],4);c=12
  elif op==0x201f:self.d[0]=self.pop(4);self.flags(self.d[0],4);c=12
  elif op==0x7600:self.d[3]=0;self.flags(0,4);c=4
  elif op==0x4a78:self.flags(self.read(0xff0000|self.word(),2),2);c=12
  elif op==0x0c38:y=self.word()&255;x=self.read(0xff0000|self.word());self.flags(x-y,1,x<y);c=16
  elif op in (0x1600,0x1800):r=(op>>9)&7;low(r,self.d[0],8);self.flags(self.d[r],1);c=4
  elif op==0xe908:
   x=self.d[0]&255;r=x<<4;low(0,r,8);carry=bool(x&16);self.flags(r,1,carry);self.sr=(self.sr&~16)|(16 if carry else 0);c=14
  elif op in (0x8600,0x8800):r=(op>>9)&7;low(r,self.d[r]|self.d[0],8);self.flags(self.d[r],1);c=4
  elif op==0x0c03:y=self.word()&255;x=self.d[3]&255;self.flags(x-y,1,x<y);c=8
  elif op==0x1003:low(0,self.d[3],8);self.flags(self.d[0],1);c=4
  elif op==0x0a00:low(0,self.d[0]^self.word(),8);self.flags(self.d[0],1);c=8
  elif op==0xd000:low(0,add(self.d[0],self.d[0],8),8);c=4
  elif op==0xb004:x=self.d[0]&255;y=self.d[4]&255;self.flags(x-y,1,x<y);c=4
  elif op==0x4883:low(3,legacy.signed(self.d[3]&255,8),16);self.flags(self.d[3],2);c=4
  elif op==0xe543:
   x=self.d[3]&65535;r=x<<2;low(3,r,16);carry=bool(x&0x4000);overflow=not ((x&0xe000)==0 or (x&0xe000)==0xe000);self.flags(r,2,carry,overflow);self.sr=(self.sr&~16)|(16 if carry else 0);c=10
  elif op==0x6000:p=self.pc;self.pc=p+legacy.signed(self.word());c=10
  elif op==0x4a43:self.flags(self.d[3],2);c=4
  elif op==0xd078:low(0,add(self.d[0],self.read(0xff0000|self.word(),2),16),16);c=12
  elif op==0xd043:low(0,add(self.d[0],self.d[3],16),16);c=4
  elif op==0x31c0:self.write(0xff0000|self.word(),self.d[0],2);self.flags(self.d[0],2);c=12
  elif op==0x4e71:c=4
  else:self.pc=at;return super().step()
  self.clocks+=c

def run(rom,hz,sample=0,enabled=1,corrupt=0,demo=0,mode=0x10,control=0x40,high=True,angle=0xffa0,speed=0xff80):
 legacy.ROM=rom;lib.set_sample(sample);cpu=CPU(lib,HOOK,hz=hz,enabled=enabled,status=corrupt,control=control,high=high)
 for a,v,n in [(0xfff780,angle,2),(0xfff782,speed,2),(0xfffff0,demo,2),(0xfff600,mode,1)]:cpu.write(a,v,n)
 cpu.ram_writes=[];return cpu.run(HOOK+12)

def main():
 assert (ROOT/OUT).read_bytes()==ROM
 assert legacy.apply_ips(BASE,ips(BASE,ROM))==ROM
 assert ROM[0x1bc12:0x1bc1e]==BASE[0x1bc12:0x1bc1e]
 worst=0
 for hz in (7.670454,7.600489):
  orig=run(BASE,hz);target=orig.read(0xfff780,2)
  for sample in range(-127,128):
   c=run(ROM,hz,sample);assert c.read(0xfff780,2)==(target+sample*4)&65535,(hz,sample,hex(c.read(0xfff780,2)),c.events)
   assert c.d[1:]==orig.d[1:] and c.d[0]>>16==orig.d[0]>>16 and c.sp==orig.sp and (c.sr&0xffe0)==(orig.sr&0xffe0)
   assert c.read(0xfff782,2)==0xff80 and c.high and c.latch==0xc0
   assert all(a==0xfff780 or (0xfffe80<=a and a+n<=0xffff00) for a,n in c.ram_writes)
   worst=max(worst,(c.clocks-orig.clocks)/hz/1000)
  for opts in [dict(enabled=0),dict(sample=-128),dict(sample=99,corrupt=1),dict(demo=1),dict(mode=4),dict(control=0),dict(high=False)]:
   o=run(BASE,hz,**opts);c=run(ROM,hz,**opts)
   assert (o.d,o.sr,o.sp,o.read(0xfff780,2),o.high)==(c.d,c.sr,c.sp,c.read(0xfff780,2),c.high),opts
   if opts.get('demo') or opts.get('mode')==4 or opts.get('control')==0 or opts.get('high')==False:assert not c.events
  # RC1 event hooks executed through the actual extended Bridge, not just the old C model.
  for name,(sfx,sites) in SITES.items():
   for a in sites:
    legacy.ROM=ROM;stop=a+10 if BASE[a+4:a+6]==bytes.fromhex('4eb9') else 0x123456;c=CPU(lib,a,hz=hz).run(stop)
    assert lib.requests()==1 and c.read(0xfff00b)==sfx,(name,hex(a),lib.requests())
  print(f'PASS {hz} MHz: 255 signed values, 7 fallback cases, all 10 RC1 rumble sites on extended bridge')
 print(f'MAX modeled motion-hook overhead {worst:.3f} ms (not a hardware or full emulator timing measurement)')
 # Known controlled synthetic trajectory, separately labeled from actual recorded motion.
 lib.reset_filter();assert lib.filter_step(0,0,0,-1,0)==0
 results=[]
 for i in range(1,101):
  a=math.radians(-90+i*.3);results.append(lib.filter_step(i*10,30,math.cos(a),math.sin(a),0))
 assert 75<results[-1]<95,results[-1];assert lib.filter_step(1500,0,0,-1,0)==-128
 print('PASS synthetic reference rotation, deadzone, stale-reset')
 if len(sys.argv)>2:
  lib.reset_filter();data=list(csv.DictReader(open(sys.argv[2],encoding='utf-8-sig')));vals=[]
  for r in data:
   v=[float(r[k].replace(',','.')) for k in ('gz','ax','ay','az')];vals.append(lib.filter_step(int(r['ms']),*v))
  good=[x for x in vals if x!=-128];assert len(good)>200 and min(good)<0<max(good),(len(good),min(good),max(good))
  print(f'REAL CAPTURE OFFLINE replay: {len(data)} samples, {len(good)} valid, signed tilt range {min(good)}..{max(good)}; no live hardware gameplay claim')
 print('PASS: exact original REV00, RC1-preserved ROM, IPS roundtrip, exit routine untouched. Instruction subset + compiled C++ bridge only.')
if __name__=='__main__':main()
