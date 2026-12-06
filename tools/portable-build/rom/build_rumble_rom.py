#!/usr/bin/env python3
"""Build a native 68000 DB9 rumble probe, no emulator-specific addresses."""
from pathlib import Path
import struct, hashlib

def build():
    rom=bytearray(0x4000); p=0x200; labels={}; branches=[]
    def emit(*words):
        nonlocal p
        for w in words: struct.pack_into('>H',rom,p,w&65535);p+=2
    def addr(a):return (a>>16,a&65535)
    def mb(v,a):emit(0x13fc,v,*addr(a))
    def mw(v,a):emit(0x33fc,v,*addr(a))
    def ml(v,a):emit(0x23fc,v>>16,v&65535,*addr(a))
    def label(n):labels[n]=p
    def br(op,n):emit(op);branches.append((p,n));emit(0)
    def delay(n):emit(0x323c,n,0x51c9,0xfffe)
    port=0xa10003;ctrl=0xc00004;data=0xc00000
    def th(high):mb(0x40 if high else 0,port)
    def pulse(gap,width):delay(gap);th(False);delay(width);th(True)
    def sample(gap,value):
        delay(gap);th(False);delay(12);emit(0x1039,*addr(port),0x0200,0x000f);delay(27);th(True)
        emit(0x0c00,value);br(0x6600,'fail')
    def color(v):ml(0xc0000000,ctrl);mw(v,data)
    def crc(a):
        c=65535
        for x in a:
            c^=x<<8
            for _ in range(8):c=((c<<1)^(0x1021 if c&0x8000 else 0))&65535
        return c
    def frame(op,seq,payload):
        a=bytes([0xa5,0x5a,1,op,seq,len(payload),*payload]);return a+struct.pack('>H',crc(a[2:]))
    # Main: disable interrupts, TMSS, mute PSG, set controller and VDP.
    emit(0x46fc,0x2700);ml(0x53454741,0xa14000);mw(0,0xa11200)
    for v in [0x9f,0xbf,0xdf,0xff]:mb(v,0xc00011)
    mb(0x40,0xa10009);th(True)
    for r,v in [(0,4),(1,4),(2,0x30),(3,0x3c),(4,7),(5,0x7c),(7,0),(10,0xff),(11,0),(12,0x81),(13,0x3f),(15,2),(16,1),(17,0),(18,0)]:mw(0x8000|(r<<8)|v,ctrl)
    ml(0x40000000,ctrl);emit(0x303c,0x7fff);label('clear');mw(0,data);br(0x51c8,'clear')
    ml(0xc0000000,ctrl);emit(0x303c,63);label('palette');mw(0,data);br(0x51c8,'palette')
    color(0x0e00);mw(0x8144,ctrl)
    # Active-low Start: ordinary three-button controller read, then real DB9 handshake.
    label('wait');th(False);delay(12);emit(0x1039,*addr(port));th(True);emit(0x0800,5);br(0x6600,'wait')
    pulse(9500,2290);pulse(745,3820);pulse(745,2290);pulse(745,5350);sample(45,10)
    request=frame(4,1,[64,200,1,244]);reply=frame(0x84,1,[0])
    for b in request:
        for bit in range(8):pulse(80,73 if b&(1<<bit) else 27)
    for i,b in enumerate(reply):sample(3800 if i==0 else 45,b&15);sample(45,b>>4)
    color(0x00e0);br(0x6000,'release')
    label('fail');th(True);color(0x000e);delay(30000)
    label('release');th(False);delay(12);emit(0x1039,*addr(port));th(True);emit(0x0800,5);br(0x6700,'release');br(0x6000,'wait')
    label('halt');br(0x6000,'halt')
    for pos,n in branches:struct.pack_into('>h',rom,pos,labels[n]-pos)
    for i in range(64):struct.pack_into('>I',rom,i*4,labels['halt'])
    struct.pack_into('>II',rom,0,0xfffffc,0x200)
    def field(o,n,s):rom[o:o+n]=s.encode('ascii').ljust(n,b' ')
    field(0x100,16,'SEGA MEGA DRIVE');field(0x110,16,'(C)SF 2026.DEC');field(0x120,48,'SILICON SYNAPSE RUMBLE PROBE');field(0x150,48,'SILICON SYNAPSE RUMBLE PROBE');field(0x180,14,'GM 00000000-00');field(0x190,16,'J');field(0x1f0,16,'JUE')
    struct.pack_into('>IIII',rom,0x1a0,0,len(rom)-1,0xff0000,0xffffff)
    struct.pack_into('>H',rom,0x18e,sum(w[0] for w in struct.iter_unpack('>H',rom[0x200:]))&65535)
    assert p<len(rom) and request==bytes.fromhex('a55a0104010440c801f4')+request[-2:]
    return rom,p,request,reply
if __name__=='__main__':
    rom,end,req,reply=build();out=Path(__file__).with_name('Silicon-Synapse-Rumble-Probe.bin');out.write_bytes(rom)
    print(f'{out.name}: {len(rom)} bytes; code end={end:#x}; SHA256={hashlib.sha256(rom).hexdigest()}')
    print('request',req.hex(),'expected reply',reply.hex())
