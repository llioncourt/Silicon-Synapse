#include "../core/synapse.h"
#include <assert.h>
#include <stdio.h>
static unsigned calls;
static uint8_t rumble(void *ctx,uint8_t w,uint8_t s,uint16_t ms) {
    (void)ctx; assert(w==20 && s==80 && ms==250); calls++; return SN_OK;
}
static uint8_t status(void *ctx,uint8_t *flags) { (void)ctx; *flags=1; return SN_OK; }
int main(void) {
    uint8_t raw[SN_MAX_FRAME]; sn_frame q={SN_PING,42,3,{1,2,3}}, p, r;
    sn_backend b={0,status,rumble,SN_CAP_RUMBLE|SN_CAP_WIFI}, none={0};
    assert(sn_crc((const uint8_t*)"123456789",9)==0x29b1);
    for(unsigned len=0;len<=SN_MAX_PAYLOAD;len++) {
        q.len=(uint8_t)len; for(unsigned i=0;i<len;i++) q.data[i]=(uint8_t)(i*17u);
        size_t n=sn_encode(&q,raw,sizeof(raw)); assert(n==len+8u);
        assert(sn_encode(&q,raw,n-1)==0);
        assert(sn_decode(raw,n,&p)); assert(p.op==q.op && p.seq==q.seq && p.len==q.len && !memcmp(p.data,q.data,len));
        for(size_t cut=0;cut<n;cut++) assert(!sn_decode(raw,cut,&p));
        for(size_t i=0;i<n;i++) for(unsigned bit=0;bit<8;bit++) {
            raw[i]^=(uint8_t)(1u<<bit); assert(!sn_decode(raw,n,&p)); raw[i]^=(uint8_t)(1u<<bit);
        }
    }
    q.len=33; assert(!sn_encode(&q,raw,sizeof(raw)));
    q=(sn_frame){SN_PING,42,3,{1,2,3}}; assert(sn_dispatch(&q,&b,&r)); assert(r.op==0x81 && r.seq==42 && r.len==4 && r.data[0]==SN_OK && !memcmp(r.data+1,q.data,3));
    q=(sn_frame){SN_PING,1,32,{0}}; assert(sn_dispatch(&q,&b,&r)&&r.data[0]==SN_BAD_ARG);
    q=(sn_frame){SN_CAPS,2,0,{0}}; assert(sn_dispatch(&q,&none,&r)&&r.len==2&&r.data[1]==0);
    assert(sn_dispatch(&q,&b,&r)&&r.data[1]==3);
    q.op=SN_STATUS; assert(sn_dispatch(&q,&none,&r)&&r.data[0]==SN_UNSUPPORTED); assert(sn_dispatch(&q,&b,&r)&&r.len==2&&r.data[1]==1);
    q=(sn_frame){SN_RUMBLE,3,4,{20,80,0,250}};
    assert(sn_dispatch(&q,&none,&r)&&r.data[0]==SN_UNSUPPORTED&&calls==0);
    assert(sn_dispatch(&q,&b,&r)&&r.data[0]==SN_OK&&calls==1);
    q.data[2]=4; assert(sn_dispatch(&q,&b,&r)&&r.data[0]==SN_BAD_ARG&&calls==1);
    q.len=3; assert(sn_dispatch(&q,&b,&r)&&r.data[0]==SN_BAD_ARG&&calls==1);
    q.op=0x7f; assert(sn_dispatch(&q,&b,&r)&&r.data[0]==SN_UNSUPPORTED);
    q.op=0x81; assert(!sn_dispatch(&q,&b,&r));
    puts("PASS: CRC vector, all 33 lengths, truncations, single-bit corruption, dispatch and backend gates"); return 0;
}
