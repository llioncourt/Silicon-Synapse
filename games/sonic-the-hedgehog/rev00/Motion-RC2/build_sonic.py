#!/usr/bin/env python3
"""Sonic 1 REV00: native event-site 68000 Sense Native rumble, DB9 v1."""
from pathlib import Path
import struct, hashlib, json, zipfile, sys, zlib
ROOT=Path(__file__).resolve().parent
BASE_SHA='46160baa06362c711c9f1a5017cb7371026444936c8af5e93a78996cf32ff2a6'
OUT='Sonic-The-Hedgehog-Sense-Native-RC1.md'
PORT=0xa10003; CONTROL=0xa10009; SOUND=0x139c
# Distinct explicit event sound sites (not a global sound-ID watcher).
EFFECTS={'ring_loss':(1,255,255,450),'explosion':(2,255,255,550),'wall_smash':(3,230,255,340),'spring':(4,210,175,170)}
SITES={'ring_loss':(0xc6,[0x9d84]),'explosion':(0xc4,[0x8e3e]),'wall_smash':(0xcb,[0xd26c,0x197d4,0x19cea]),'spring':(0xcc,[0xdbca,0xdc62,0xdcde,0x11922,0x18ffe])}
def frame(op,seq,payload):
    a=bytes([0xa5,0x5a,1,op,seq,len(payload),*payload]);c=65535
    for x in a[2:]:
        c^=x<<8
        for _ in range(8):c=((c<<1)^(0x1021 if c&0x8000 else 0))&65535
    return a+struct.pack('>H',c)
def build(base):
    assert len(base)==0x80000 and hashlib.sha256(base).hexdigest()==BASE_SHA,'Wrong REV00 hash'
    assert base[SOUND:SOUND+6]==bytes.fromhex('11c0f00b4e75')
    rom=bytearray(base+b'\xff'*0x80000);p=0x80000;labels={};fix=[];patches=[]
    def emit(*words):
        nonlocal p
        for w in words:struct.pack_into('>H',rom,p,w&65535);p+=2
    def addr(a):return a>>16,a&65535
    def label(n):assert n not in labels;labels[n]=p
    def br(op,n):emit(op);fix.append((p,n,2));emit(0)
    def call(n):
        emit(0x4eb9)
        if isinstance(n,str):fix.append((p,n,4));emit(0,0)
        else:emit(*addr(n))
    def mb(v,a):emit(0x13fc,v,*addr(a))
    def delay(n):emit(0x323c,n,0x51c9,0xfffe)
    def th(high):mb(0x40 if high else 0,PORT)
    def pulse(gap,width):delay(gap);th(False);delay(width);th(True)
    def sample(gap):delay(gap);th(False);delay(12);emit(0x1039,*addr(PORT),0x0200,0xf);delay(27);th(True)
    # Keep original SFX write and return conventions. 139C only writes D0.b to FFF00B.
    # Sound is queued after DB9 to avoid blocking pending sound processing.
    for name in EFFECTS:
        label(name+'_hook');call(name);call(SOUND);emit(0x4e75)
    for name,(seq,w,s,ms) in EFFECTS.items():
        label(name);emit(0x40e7,0x48e7,0xe000,0x46fc,0x2700)
        emit(0x1039,*addr(CONTROL),0x0200,0x4f,0x0c00,0x40);br(0x6600,name+'_ret')
        emit(0x1439,*addr(PORT),0x0202,0xc0,0x0802,6);br(0x6700,name+'_ret')
        pulse(9500,2290);pulse(745,3820);pulse(745,2290);pulse(745,5350);sample(45)
        emit(0x0c00,10);br(0x6600,name+'_restore')
        req=frame(4,seq,[w,s,ms>>8,ms&255])
        for b in req:
            for bit in range(8):pulse(80,73 if b&(1<<bit) else 27)
        for i in range(18):sample(3800 if i==0 else 45)
        label(name+'_restore');emit(0x13c2,*addr(PORT))
        label(name+'_ret');emit(0x4cdf,7,0x46df,0x4e75)
    for off,n,size in fix:
        if size==2:struct.pack_into('>h',rom,off,labels[n]-off)
        else:struct.pack_into('>I',rom,off,labels[n])
    for name,(sfx,sites) in SITES.items():
        for a in sites:
            assert base[a:a+4]==bytes([0x30,0x3c,0,sfx])
            o=base[a+4:a+10];op=int.from_bytes(o[:2],'big');assert op in (0x4eb9,0x4ef9) and int.from_bytes(o[2:],'big')==SOUND
            rom[a+4:a+10]=struct.pack('>HI',op,labels[name+'_hook'])
            patches.append({'offset':hex(a+4),'original':o.hex(),'replacement':rom[a+4:a+10].hex(),'event':name,'sfx':sfx,'type':'JSR' if op==0x4eb9 else 'JMP'})
    # New identity shown in cartridge header. Preserve region/product ID.
    title=b'SONIC THE HEDGEHOG - SILICON SENSE NATIVE'.ljust(48,b' ')
    rom[0x120:0x150]=title;rom[0x150:0x180]=title
    struct.pack_into('>I',rom,0x1a4,len(rom)-1)
    struct.pack_into('>H',rom,0x18e,sum(v[0] for v in struct.iter_unpack('>H',rom[0x200:]))&65535)
    allowed=set(range(0x120,0x180))|set(range(0x18e,0x190))|set(range(0x1a4,0x1a8))
    for h in patches: a=int(h['offset'],16);allowed.update(range(a,a+6))
    assert all(i in allowed for i,(x,y) in enumerate(zip(base,rom)) if x!=y)
    assert p<0x100000
    manifest={'base_sha256':BASE_SHA,'base_crc32':f'{zlib.crc32(base):08X}','rom_sha256':hashlib.sha256(rom).hexdigest(),'size':len(rom),'code_end':hex(p),'hooks':patches,'labels':labels,'effects':{k:{'seq':q,'weak':w,'strong':s,'ms':ms,'request':frame(4,q,[w,s,ms>>8,ms&255]).hex()} for k,(q,w,s,ms) in EFFECTS.items()}}
    return bytes(rom),manifest

def ips(base,rom):
    result=bytearray(b'PATCH');i=0
    while i<len(rom):
        if i<len(base) and base[i]==rom[i]:i+=1;continue
        j=i+1
        while j<len(rom) and j-i<65535 and (j>=len(base) or base[j]!=rom[j]):j+=1
        # RLE for padding or homogeneous regions
        k=i
        while k<j:
            r=k+1
            while r<j and rom[r]==rom[k]:r+=1
            if r-k>=8:
                result.extend(k.to_bytes(3,'big')+b'\0\0'+(r-k).to_bytes(2,'big')+rom[k:k+1]);k=r;continue
            end=r
            while end<j:
                rr=end+1
                while rr<j and rom[rr]==rom[end]:rr+=1
                if rr-end>=8:break
                end=rr
            result.extend(k.to_bytes(3,'big')+(end-k).to_bytes(2,'big')+rom[k:end]);k=end
        i=j
    return bytes(result+b'EOF')
def load(path):
    if path.suffix.lower()=='.zip':
        with zipfile.ZipFile(path) as z:return z.read(next(n for n in z.namelist() if n.lower().endswith(('.md','.bin','.gen'))))
    return path.read_bytes()
if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'base.md'
    base=load(src);rom,manifest=build(base);(ROOT/OUT).write_bytes(rom);(ROOT/'Sonic-REV00-Sense-Native-RC1.ips').write_bytes(ips(base,rom));(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
