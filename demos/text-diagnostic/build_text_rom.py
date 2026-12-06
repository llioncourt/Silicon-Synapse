#!/usr/bin/env python3
"""Native Mega Drive 68000 diagnostic. Keep FIX7's proven DB9 timings.
No emulator-specific addresses, dependencies or assembler required.
"""
import hashlib, struct
from pathlib import Path
FONT = {
'A':'0E11111F111111','B':'1E11111E11111E','C':'0E11101010110E','D':'1E11111111111E','E':'1F10101E10101F','F':'1F10101E101010','G':'0E11101711110F','H':'1111111F111111','I':'0E04040404040E','J':'0702020212120C','K':'11121418141211','L':'1010101010101F','M':'111B1515111111','N':'11191915131311','O':'0E11111111110E','P':'1E11111E101010','Q':'0E11111115120D','R':'1E11111E141211','S':'0F10100E01011E','T':'1F040404040404','U':'1111111111110E','V':'11111111110A04','W':'11111115151B11','X':'11110A040A1111','Y':'11110A04040404','Z':'1F01020408101F',
'0':'0E11131519110E','1':'040C040404040E','2':'0E11010204081F','3':'1E01010601011E','4':'02060A121F0202','5':'1F10101E01011E','6':'0E10101E11110E','7':'1F010204080808','8':'0E11110E11110E','9':'0E11110F01010E',
'-':'0000001F000000',':':'00040400040400','.':'00000000000404','/':'01010204081010','=':'00001F001F0000','(':'02040808080402',')':'08040202020408','?':'0E110102040004',' ':'00000000000000'}
PORT=0xa10003; CTRL=0xc00004; DATA=0xc00000
HIGH=0xff0000; LOW=0xff0001; PREV=0xff0002; SEEN=0xff0003; DONE=0xff0004; ACK=0xff0010; RESP=0xff0020

def frame(op,seq,payload):
    a=bytes([0xa5,0x5a,1,op,seq,len(payload),*payload]);c=65535
    for x in a[2:]:
        c^=x<<8
        for _ in range(8):c=((c<<1)^(0x1021 if c&0x8000 else 0))&65535
    return a+struct.pack('>H',c)

def build():
    rom=bytearray(0x8000); p=0x200; labels={}; branches=[]
    def emit(*words):
        nonlocal p
        for w in words:struct.pack_into('>H',rom,p,w&65535);p+=2
    def addr(a):return (a>>16,a&65535)
    def mb(v,a):emit(0x13fc,v,*addr(a))
    def mw(v,a):emit(0x33fc,v,*addr(a))
    def ml(v,a):emit(0x23fc,v>>16,v&65535,*addr(a))
    def read(a):emit(0x1039,*addr(a))
    def store(a):emit(0x13c0,*addr(a))
    def label(n):
        assert n not in labels,n
        labels[n]=p
    def br(op,n):emit(op);branches.append((p,n));emit(0)
    def jump(n):br(0x6000,n)
    def call(n):br(0x6100,n)
    def delay(n):emit(0x323c,n,0x51c9,0xfffe)
    def cmpmem(v,a):emit(0x0c39,v,*addr(a))
    def vram(a):ml(0x40000000|((a&0x3fff)<<16)|(a>>14),CTRL)
    def pos(row,col):assert 0<=row<28 and 0<=col<40;vram(0xc000+row*128+col*2)
    def text(row,col,s,width=None):
        s=s.ljust(width) if width else s
        assert col+len(s)<=40 and all(c in FONT for c in s),s
        pos(row,col)
        for c in s:mw(ord(c),DATA)
    def rawhex(row,col,a):
        pos(row,col);emit(0x7000);read(a);emit(0xe808);call('nibble');emit(0x7000);read(a);call('nibble')
    def nibhex(a):emit(0x7000);read(a);call('nibble')
    def th(high):mb(0x40 if high else 0,PORT)
    def pulse(gap,width):delay(gap);th(False);delay(width);th(True)
    def sample(gap,a):
        delay(gap);th(False);delay(12);read(PORT);emit(0x0200,0x000f);delay(27);th(True);store(a)
    request=frame(4,1,[64,200,1,244]);responses=[frame(0x84,1,[v]) for v in range(4)]
    # VDP, TMSS, sound and port setup exactly as in original probe.
    emit(0x46fc,0x2700);ml(0x53454741,0xa14000);mw(0,0xa11200)
    for v in [0x9f,0xbf,0xdf,0xff]:mb(v,0xc00011)
    mb(0x40,0xa10009);th(True)
    for r,v in [(0,4),(1,4),(2,0x30),(3,0x3c),(4,7),(5,0x7c),(7,0),(10,0xff),(11,0),(12,0x81),(13,0x3f),(15,2),(16,1),(17,0),(18,0)]:mw(0x8000|(r<<8)|v,CTRL)
    vram(0);emit(0x303c,0x7fff);label('clear');mw(0,DATA);br(0x51c8,'clear')
    # Set 64 CRAM entries, palette index 1 bright white. No status by color.
    ml(0xc0000000,CTRL);emit(0x303c,63);label('palette');mw(0,DATA);br(0x51c8,'palette')
    ml(0xc0020000,CTRL);mw(0x0eee,DATA)
    for ch,glyph in FONT.items():
        vram(ord(ch)*32)
        for y in range(8):
            bits=int(glyph[y*2:y*2+2],16) if y<7 else 0
            pixel=sum(1<<((6-x)*4) for x in range(5) if bits&(1<<(4-x)))
            ml(pixel,DATA)
    for a in (HIGH,LOW,PREV,SEEN,DONE,ACK):mb(0,a)
    for i in range(18):mb(0xff,RESP+i)
    text(1,2,'SILICON SYNAPSE - DB9 DIAG')
    text(3,2,'PORT 1 TH HIGH: -- LOW: --')
    text(4,2,'START BIT 5: RELEASED')
    text(5,2,'START OBSERVED: NO')
    text(7,2,'TRIGGER: AUTO IN ABOUT 2 SEC')
    text(9,2,'HANDSHAKE ACK: -- (EXPECT A)')
    text(11,2,'REPLY: -- -- -- -- -- -- -- -- --')
    text(13,2,'RESULT: WAITING')
    text(16,2,'START RETRIES AFTER AUTO TEST')
    text(18,2,'OK = HOST ACCEPTED COMMAND ONLY')
    text(19,2,'CHECK VIBRATION ON THE DEVICE')
    text(21,2,'RUMBLE: 500 MS  W=64 S=200')
    mw(0x8144,CTRL);emit(0x383c,120)
    label('poll')
    th(False);delay(12);read(PORT);store(LOW);th(True);delay(12);read(PORT);store(HIGH)
    rawhex(3,18,HIGH);rawhex(3,26,LOW)
    read(LOW);emit(0x0800,5);br(0x6600,'released')
    text(4,15,'PRESSED',8);text(5,18,'YES',3);mb(1,SEEN)
    cmpmem(0,PREV);br(0x6600,'poll_end');mb(1,PREV)
    text(7,11,'START BUTTON',28);mb(1,DONE);call('exchange');jump('poll_end')
    label('released');text(4,15,'RELEASED',8);mb(0,PREV)
    cmpmem(0,DONE);br(0x6600,'poll_end');br(0x51cc,'poll_end');mb(1,DONE)
    text(7,11,'AUTOMATIC (NO START)',28);call('exchange')
    label('poll_end');delay(10000);jump('poll')
    label('exchange')
    text(9,17,'--');text(11,9,'-- -- -- -- -- -- -- -- --');text(13,10,'SENDING',28)
    # No VRAM traffic between timed edges. Capture nibble after TH returns high.
    pulse(9500,2290);pulse(745,3820);pulse(745,2290);pulse(745,5350);sample(45,ACK)
    cmpmem(10,ACK);br(0x6600,'no_ack')
    for b in request:
        for bit in range(8):pulse(80,73 if b&(1<<bit) else 27)
    for i in range(18):sample(3800 if i==0 else 45,RESP+i)
    pos(9,17);nibhex(ACK);text(9,18,' ')
    for i in range(9):
        pos(11,9+3*i);nibhex(RESP+2*i+1);nibhex(RESP+2*i)
    # Full reply including sync, opcode, seq, len, result and CRC, compared against
    # four valid precomputed frames. An invalid CRC is never reported as success.
    verdicts=['OK - HOST ACCEPTED','BAD ARGUMENT','UNSUPPORTED BACKEND','HOST IO ERROR']
    for code,reply in enumerate(responses):
        for i,b in enumerate(reply):
            cmpmem(b&15,RESP+2*i);br(0x6600,'next'+str(code))
            cmpmem(b>>4,RESP+2*i+1);br(0x6600,'next'+str(code))
        text(13,10,verdicts[code],28);emit(0x4e75);label('next'+str(code))
    text(13,10,'INVALID REPLY OR CRC',28);emit(0x4e75)
    label('no_ack');pos(9,17);nibhex(ACK);text(9,18,' ');text(13,10,'NO ACK - CHECK PAD/PORT',28);emit(0x4e75)
    label('nibble');emit(0x0200,0x000f,0x0c00,10);br(0x6500,'digit');emit(0x0600,7);label('digit');emit(0x0600,48,0x33c0,*addr(DATA),0x4e75)
    label('halt');jump('halt')
    for offset,n in branches:struct.pack_into('>h',rom,offset,labels[n]-offset)
    for i in range(64):struct.pack_into('>I',rom,i*4,labels['halt'])
    struct.pack_into('>II',rom,0,0xfffffc,0x200)
    def field(o,n,s):rom[o:o+n]=s.encode('ascii').ljust(n,b' ')
    field(0x100,16,'SEGA MEGA DRIVE');field(0x110,16,'(C)SF 2026.DEC');field(0x120,48,'SILICON SYNAPSE TEXT DIAGNOSTIC');field(0x150,48,'SILICON SYNAPSE TEXT DIAGNOSTIC');field(0x180,14,'GM 00000000-00');field(0x190,16,'J');field(0x1f0,16,'JUE')
    struct.pack_into('>IIII',rom,0x1a0,0,len(rom)-1,0xff0000,0xffffff)
    struct.pack_into('>H',rom,0x18e,sum(w[0] for w in struct.iter_unpack('>H',rom[0x200:]))&65535)
    assert p<len(rom)
    return rom,labels,p

if __name__=='__main__':
    rom,labels,end=build();out=Path(__file__).with_name('Silicon-Synapse-Text-Diag.bin');out.write_bytes(rom)
    print(f'{out.name}: {len(rom)} bytes; code end={end:#x}; SHA256={hashlib.sha256(rom).hexdigest()}')
