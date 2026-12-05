"""Correct one verified M68k code-generation branch in pinned SSYN-005B."""
import hashlib, sys
from pathlib import Path
ORIG='6b6d17d266b559cbc3ab81060c2be477d660268e08ee125835fd1beac11ca4c7'
def patch(raw):
    if hashlib.sha256(raw).hexdigest()!=ORIG or len(raw)!=16384:
        raise ValueError('Not the exact SSYN-005B binary')
    b=bytearray(raw)
    if b[0x23fa:0x2402]!=bytes.fromhex('0300661c60000002'):
        raise ValueError('Unexpected BTST/BNE branch')
    b[0x23fc]=0x67 # BEQ: zero bit selects 27; one bit selects 73.
    checksum=sum(int.from_bytes(b[i:i+2],'big') for i in range(0x200,len(b),2))&65535
    b[0x18e:0x190]=checksum.to_bytes(2,'big')
    assert checksum==0xf3b7
    return bytes(b)
if __name__=='__main__':
    inp,out=map(Path,sys.argv[1:]);raw=patch(inp.read_bytes());out.write_bytes(raw)
    print('SHA256',hashlib.sha256(raw).hexdigest(), 'checksum',raw[0x18e:0x190].hex())
