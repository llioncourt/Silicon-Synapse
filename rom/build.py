"""Build a native M68000 ROM using clang IR + LLVM 19 and a restricted ELF linker."""
import struct as s, subprocess as sp, sys, pathlib, hashlib
R=pathlib.Path(__file__).resolve().parent

def link(obj):
 b=obj.read_bytes(); assert b[:7]==b'\x7fELF\x01\x02\x01' and s.unpack_from('>H',b,18)[0]==4
 shoff=s.unpack_from('>I',b,32)[0]; ents,num,st=s.unpack_from('>HHH',b,46)
 assert ents==40
 sh=[s.unpack_from('>10I',b,shoff+40*i) for i in range(num)]
 def data(i):return b[sh[i][4]:sh[i][4]+sh[i][5]]
 def cstr(d,i):return d[i:d.index(0,i)].decode()
 names=[cstr(data(st),h[0]) for h in sh]; rom=bytearray(0x300); addr={}
 for i,h in enumerate(sh):
  if h[2]&2:
   assert h[1]==1 and not h[2]&1,('unsupported writable/alloc section',names[i])
   a=max(2,h[8]);rom.extend(bytes(-len(rom)%a));addr[i]=len(rom);rom.extend(data(i))
 symidx=next(i for i,h in enumerate(sh) if h[1]==2); syms=[s.unpack_from('>IIIBBH',data(symidx),i) for i in range(0,sh[symidx][5],16)]
 def value(i):
  n,v,sz,info,other,idx=syms[i];assert idx in addr,('unresolved',cstr(data(sh[symidx][6]),n));return addr[idx]+v
 count=0
 for i,h in enumerate(sh):
  if h[1]!=4:continue
  assert h[6]==symidx and h[7] in addr and h[9]==12
  for off,info,add in s.iter_unpack('>IIi',data(i)):
   p=addr[h[7]]+off;v=value(info>>8)+add;typ=info&255
   if typ==1:s.pack_into('>I',rom,p,v&0xffffffff)
   elif typ==5:s.pack_into('>h',rom,p,v-p)
   else:raise ValueError(('unsupported relocation',typ))
   count+=1
 boot=next(value(i) for i,x in enumerate(syms) if cstr(data(sh[symidx][6]),x[0])=='boot')
 # Reset vector, fatal vectors to a deliberate infinite loop, masked IRQs, JMP to C.
 for i in range(64):s.pack_into('>I',rom,i*4,0x210)
 s.pack_into('>II',rom,0,0xfffffc,0x200)
 rom[0x200:0x20a]=bytes.fromhex('46fc27004ef9')+s.pack('>I',boot)
 rom[0x210:0x212]=bytes.fromhex('60fe')
 rom[0x220:0x22a]=bytes.fromhex('202f000451c8fffe4e75')
 # Pulse: two stack args; gap DBRA, TH low, width DBRA, TH high, RTS.
 pulse=bytes.fromhex('202f0004222f000851c8fffe13fc000000a1000351c9fffe13fc004000a100034e75')
 rom[0x240:0x240+len(pulse)]=pulse
 # Read nibble: gap DBRA, TH low, 12+1 loops, sample, 27+1 loops, TH high.
 nib=bytes.fromhex('222f000451c9fffe13fc000000a10003720c51c9fffe7000103900a100030200000f721b51c9fffe13fc004000a100034e75')
 rom[0x280:0x280+len(nib)]=nib
 def field(off,n,t):rom[off:off+n]=t.encode('ascii').ljust(n,b' ')
 field(0x100,16,'SEGA MEGA DRIVE');field(0x110,16,'(C)SF 2026.DEC');field(0x120,48,'SILICON SYNAPSE SSYN-005B');field(0x150,48,'SILICON SYNAPSE SSYN-005B');field(0x180,14,'GM 00000000-00');field(0x190,16,'J');field(0x1f0,16,'JUE')
 rom.extend(bytes((-len(rom))%0x4000));s.pack_into('>IIII',rom,0x1a0,0,len(rom)-1,0xff0000,0xffffff)
 s.pack_into('>H',rom,0x18e,sum(v[0] for v in s.iter_unpack('>H',rom[0x200:]))&0xffff)
 print(f'Linked {count} relocations, boot=0x{boot:x}, text={sh[names.index(".text")][5]} bytes')
 return rom

def main():
 out=R/'build';out.mkdir(exist_ok=True);c=out/'all.c';c.write_text((R/'diag.c').read_text()+(R/'font.c').read_text());ir=out/'diag.ll';obj=out/'diag.o'
 sp.run(['clang','--target=m68k-none-elf','-O0','-ffreestanding','-fno-builtin','-fno-stack-protector','-fno-jump-tables','-S','-emit-llvm',str(c),'-o',str(ir)],check=True)
 sp.run([sys.executable,str(R/'llvm68.py'),str(ir),str(obj)],check=True)
 rom=link(obj);p=R/'Silicon-Synapse-SSYN-005B.bin';p.write_bytes(rom)
 print(len(rom),hashlib.sha256(rom).hexdigest(),p)
if __name__=='__main__':main()
