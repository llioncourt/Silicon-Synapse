#!/usr/bin/env python3
"""Native motion candidate for exact Sonic REV00; preserves all RC1 hooks."""
from pathlib import Path
import sys,struct,json,hashlib
from build_sonic import build,load,ips,PORT,CONTROL
HOOK=0x1BA4C; ORIG=bytes.fromhex('3038 f780 d078 f782 31c0 f780'); OUT='Sonic-The-Hedgehog-Sense-Native-Motion-RC2.md'

def build_motion(base):
    original,meta=build(base);rom=bytearray(original);p=int(meta['code_end'],16);start=p;labels={};fix=[]
    def emit(*words):
        nonlocal p
        for w in words:struct.pack_into('>H',rom,p,w&65535);p+=2
    def addr(a):return a>>16,a&65535
    def label(n):labels[n]=p
    def br(op,n):emit(op);fix.append((p,n));emit(0)
    def delay(n):emit(0x323c,n,0x51c9,0xfffe)
    def th(high):emit(0x13fc,0x40 if high else 0,*addr(PORT))
    def pulse(gap,width):delay(gap);th(False);delay(width);th(True)
    def sample():delay(25);th(False);delay(12);emit(0x1039,*addr(PORT),0x0200,15);delay(20);th(True)
    # Preserve the original D0 upper half, D1..D4, stack and interrupt mask.
    emit(0x48e7,0x7800,0x2f00,0x40e7,0x46fc,0x2700,0x7600)
    # Skip attract/ending demos, and any other game mode. The normal control
    # hook is not executed by the Special Stage exit-spin routine.
    emit(0x4a78,0xfff0);br(0x6600,'finish')
    emit(0x0c38,0x10,0xf600);br(0x6600,'finish')
    emit(0x1039,*addr(CONTROL),0x0200,0x4f,0x0c00,0x40);br(0x6600,'finish')
    emit(0x1439,*addr(PORT),0x0202,0xc0,0x0802,6);br(0x6700,'finish')
    pulse(240,112);pulse(25,175)
    sample();emit(0x0c00,0xd);br(0x6600,'invalid')
    sample();emit(0x0c00,6);br(0x6600,'invalid')
    sample();emit(0x1600);sample();emit(0xe908,0x8600)
    sample();emit(0x1800);sample();emit(0xe908,0x8800)
    emit(0x0c03,0x80);br(0x6700,'invalid')
    # CRC8 polynomial 07, init A7, over signed sample byte. No table or RAM.
    emit(0x1003,0x0a00,0xa7)
    for i in range(8):
        emit(0xd000);br(0x6400,'crc'+str(i));emit(0x0a00,7);label('crc'+str(i))
    emit(0xb004);br(0x6600,'invalid')
    emit(0x4883,0xe543);br(0x6000,'restore') # signed sample x4; original speed remains untouched
    label('invalid');emit(0x7600)
    label('restore');emit(0x13c2,*addr(PORT))
    label('finish');emit(0x46df,0x201f,0x4a43);br(0x6700,'original')
    emit(0x3038,0xf780,0xd078,0xf782,0xd043,0x31c0,0xf780);br(0x6000,'return')
    label('original');emit(0x3038,0xf780,0xd078,0xf782,0x31c0,0xf780)
    label('return');emit(0x4cdf,0x001e,0x4e75)
    for off,n in fix:struct.pack_into('>h',rom,off,labels[n]-off)
    assert base[HOOK:HOOK+12]==ORIG and original[HOOK:HOOK+12]==ORIG
    assert original[start:p]==b'\xff'*(p-start)
    rom[HOOK:HOOK+12]=struct.pack('>HIHHH',0x4eb9,start,0x4e71,0x4e71,0x4e71)
    struct.pack_into('>H',rom,0x18e,sum(w[0] for w in struct.iter_unpack('>H',rom[0x200:]))&65535)
    assert all(i in range(HOOK,HOOK+12) or i in range(start,p) or i in (0x18e,0x18f) for i,(a,b) in enumerate(zip(rom,original)) if a!=b)
    meta.update({'rc1_sha256':meta['rom_sha256'],'rom_sha256':hashlib.sha256(rom).hexdigest(),'motion':{'hook':hex(HOOK),'routine':hex(start),'end':hex(p),'fallback':'original angle + original rotation speed','valid_sample':'signed -127..127; delta = sample*4','reserved_invalid':'0x80','demo_flag':'FFF0','mode':'F600=10','checksum':'CRC8/07 init A7'}})
    return bytes(rom),meta
if __name__=='__main__':
    root=Path(__file__).resolve().parent; base=load(Path(sys.argv[1])); rom,meta=build_motion(base)
    (root/OUT).write_bytes(rom);(root/'Sonic-REV00-Sense-Native-Motion-RC2.ips').write_bytes(ips(base,rom));(root/'motion-manifest.json').write_text(json.dumps(meta,indent=2)+'\n');print(meta['rom_sha256'],meta['motion'])
