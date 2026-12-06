#!/usr/bin/env python3
"""Revision B native 68000 hooks; no host memory watcher or direct motor API."""
from pathlib import Path
import struct, hashlib, json, zipfile, sys
ROOT=Path(__file__).resolve().parent
BASE_SHA='d2163f1cc7a200075e1129f038a245c421688e2d62afca9934fedeffdf833cf5'
OUT='Revenge-of-Shinobi-Synapse-Rumble-RC1.md'
PORT=0xa10003; CONTROL=0xa10009
EFFECTS={'damage':(1,160,220,240),'shuriken':(2,125,0,80),'spread':(3,220,65,160),'ninjitsu':(4,150,245,550)}
def frame(op,seq,payload):
    a=bytes([0xa5,0x5a,1,op,seq,len(payload),*payload]);c=65535
    for x in a[2:]:
        c^=x<<8
        for _ in range(8):c=((c<<1)^(0x1021 if c&0x8000 else 0))&65535
    return a+struct.pack('>H',c)
def build(base):
    assert len(base)==0x80000 and hashlib.sha256(base).hexdigest()==BASE_SHA,'Wrong revision/hash'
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
    def jump(n):emit(0x4ef9);fix.append((p,n,4));emit(0,0)
    def mb(v,a):emit(0x13fc,v,*addr(a))
    def delay(n):emit(0x323c,n,0x51c9,0xfffe)
    def th(high):mb(0x40 if high else 0,PORT)
    def pulse(gap,width):delay(gap);th(False);delay(width);th(True)
    def sample(gap):delay(gap);th(False);delay(12);emit(0x1039,*addr(PORT),0x0200,0xf);delay(27);th(True)
    def hook(a,expected,target,op):
        assert base[a:a+6]==bytes.fromhex(expected),(hex(a),base[a:a+6].hex())
        rom[a:a+6]=struct.pack('>HI',op,labels[target]);patches.append({'offset':hex(a),'original':expected,'replacement':rom[a:a+6].hex(),'target':target})
    # Original health subroutine is called through a JMP at 857E. Preserve
    # original input SR, record old health on stack, call original routine,
    # then restore exact post-call registers and SR. No game RAM allocated.
    label('health_hook')
    emit(0x40e7,0x3f38,0xe13a,0x46ef,2) # move SR,-(SP); move.w ($e13a).w,-(SP); move.w 2(SP),SR
    call(0x3e06a)
    emit(0x40e7,0x48e7,0xc000,0x3038,0xe13a,0xb06f,10) # save SR,D0-D1; cmp.w old,D0
    br(0x6400,'health_return') # unsigned new >= old: no damage
    call('damage')
    label('health_return');emit(0x4cdf,3,0x46df,0x588f,0x4e75)
    # Specific launch code paths, not the common ammo setter (bonus screen).
    label('single_hook');emit(0x70ff);call(0x8584);call('shuriken');emit(0x4e75)
    label('spread_hook');emit(0x3004);call(0x8584);call('spread');emit(0x4e75)
    # Negative stock change in the ninjitsu activation sequence at B44E.
    label('magic_hook');emit(0x70ff);call(0x858a);call('ninjitsu');emit(0x4e75)
    # Bounded synchronous transport. The exact TH timing is from the motor
    # music ROM. Do not use work RAM or VDP/audio registers, preserve all
    # touched registers and SR. Skip if controller pins are not in pad mode.
    for name,(seq,w,s,ms) in EFFECTS.items():
        label(name);emit(0x40e7,0x48e7,0xe000,0x46fc,0x2700)
        emit(0x1039,*addr(CONTROL),0x0200,0x4f,0x0c00,0x40);br(0x6600,name+'_ret')
        emit(0x1439,*addr(PORT),0x0202,0xc0,0x0802,6);br(0x6700,name+'_ret')
        pulse(9500,2290);pulse(745,3820);pulse(745,2290);pulse(745,5350);sample(45)
        emit(0x0c00,10);br(0x6600,name+'_restore')
        req=frame(4,seq,[w,s,ms>>8,ms&255]);reply=frame(0x84,seq,[0]);
        for b in req:
            for bit in range(8):pulse(80,73 if b&(1<<bit) else 27)
        # Always drain all 18 response nibbles, including backend errors.
        # D3 not used. Reply data is intentionally not written into game RAM.
        for i in range(18):sample(3800 if i==0 else 45)
        label(name+'_restore');emit(0x13c2,*addr(PORT))
        label(name+'_ret');emit(0x4cdf,7,0x46df,0x4e75)
    for off,n,size in fix:
        if size==2:struct.pack_into('>h',rom,off,labels[n]-off)
        else:struct.pack_into('>I',rom,off,labels[n])
    hook(0x857e,'4ef90003e06a','health_hook',0x4ef9)
    hook(0xc17e,'70ff6000c402','single_hook',0x4ef9)
    hook(0xc22a,'30046100c356','spread_hook',0x4eb9)
    hook(0xb44e,'70ff6100d138','magic_hook',0x4eb9)
    struct.pack_into('>I',rom,0x1a4,len(rom)-1)
    struct.pack_into('>H',rom,0x18e,sum(v[0] for v in struct.iter_unpack('>H',rom[0x200:]))&65535)
    # Only four six-byte hooks and header end/checksum changed in original.
    allowed=set(range(0x18e,0x190))|set(range(0x1a4,0x1a8))
    for a in (0x857e,0xc17e,0xc22a,0xb44e):allowed.update(range(a,a+6))
    assert all(i in allowed for i,(x,y) in enumerate(zip(base,rom)) if x!=y)
    assert p<0x100000
    manifest={'base_sha256':BASE_SHA,'rom_sha256':hashlib.sha256(rom).hexdigest(),'size':len(rom),'code_end':hex(p),'hooks':patches,'labels':labels,'effects':{k:{'seq':q,'weak':w,'strong':s,'ms':ms,'request':frame(4,q,[w,s,ms>>8,ms&255]).hex()} for k,(q,w,s,ms) in EFFECTS.items()}}
    return bytes(rom),manifest

def ips(base,rom):
    # IPS records <= 65535; write only actual changes including expansion.
    result=bytearray(b'PATCH');i=0
    while i<len(rom):
        if i<len(base) and base[i]==rom[i]:i+=1;continue
        j=i+1
        while j<len(rom) and j-i<65535 and (j>=len(base) or base[j]!=rom[j]):j+=1
        assert i!=0x454f46
        result.extend(i.to_bytes(3,'big')+(j-i).to_bytes(2,'big')+rom[i:j]);i=j
    return bytes(result+b'EOF')
if __name__=='__main__':
    src=Path(sys.argv[1]) if len(sys.argv)>1 else ROOT/'base.md'
    if src.suffix.lower()=='.zip':
        with zipfile.ZipFile(src) as z:base=z.read(next(n for n in z.namelist() if n.lower().endswith(('.md','.bin','.gen'))))
    else:base=src.read_bytes()
    rom,manifest=build(base);(ROOT/OUT).write_bytes(rom);(ROOT/'Shinobi-Synapse-RevB.ips').write_bytes(ips(base,rom));(ROOT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest,indent=2))
