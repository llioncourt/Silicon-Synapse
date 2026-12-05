#include "../transport/md_link.h"
#include <assert.h>
#include <stdio.h>
static md_link m;
static uint32_t t;
static unsigned calls;
static md_result edge(int hi,uint32_t dt) {t+=dt;return md_edge(&m,hi,t);}
static void init(int enabled,uint32_t start) {t=start;md_init(&m,enabled,1,t);}
static void pulse(uint32_t gap,uint32_t width) {assert(edge(0,gap).action==MD_PAD);assert(edge(1,width).action==MD_PAD);}
static void key(void) {pulse(10000,3000);pulse(1000,5000);pulse(1000,3000);pulse(1000,7000);}
static void enter(void) {key();assert(m.phase==MD_ACK);md_result a=edge(0,50);assert(a.action==MD_NIBBLE&&a.nibble==10);assert(edge(1,60).action==MD_KEEP&&m.phase==MD_RX);}
static void bytes(const uint8_t *p,size_t n) {for(size_t i=0;i<n;i++) for(unsigned b=0;b<8;b++) {assert(edge(0,50).action==MD_KEEP);edge(1,(p[i]&(1u<<b))?100:40);}}
static uint8_t rumble(void *ctx,uint8_t w,uint8_t s,uint16_t ms) {(void)ctx;assert(w==20&&s==80&&ms==250);calls++;return SN_OK;}
static void exchange(sn_frame q,const sn_backend *b) {
    uint8_t raw[SN_MAX_FRAME], answer[SN_MAX_FRAME]={0};
    size_t n=sn_encode(&q,raw,sizeof(raw));enter();bytes(raw,n);assert(m.phase==MD_WAIT);
    t+=100;assert(md_service(&m,b,t));assert(!md_service(&m,b,t));size_t len=m.tx_count;
    for(size_t i=0;i<len*2;i++) {md_result a=edge(0,50);assert(a.action==MD_NIBBLE);answer[i/2]|=(uint8_t)(a.nibble<<((i%2)*4));md_result z=edge(1,60);assert(z.action==(i+1==len*2?MD_PAD:MD_KEEP));}
    sn_frame r;assert(sn_decode(answer,len,&r));assert(r.op==(q.op|0x80)&&r.seq==q.seq&&r.data[0]==SN_OK);if(q.op==SN_PING)assert(r.len==q.len+1&&!memcmp(r.data+1,q.data,q.len));assert(m.phase==MD_LEGACY);
}
int main(void) {
    sn_backend b={0,0,rumble,SN_CAP_RUMBLE};sn_frame q={SN_PING,42,3,{1,2,3}};
    init(0,0);key();assert(m.phase==MD_LEGACY);
    init(1,0);for(unsigned i=0;i<10000;i++) pulse(i%4?10:17000,8+i%100);assert(m.phase==MD_LEGACY);
    init(1,0);pulse(10000,3000);pulse(1000,5000);pulse(1000,4000);pulse(1000,7000);assert(m.phase==MD_LEGACY);
    init(1,0);key();assert(md_tick(&m,t+25001).action==MD_PAD&&m.phase==MD_LEGACY);
    init(1,UINT32_MAX-1000);exchange(q,&b);
    q=(sn_frame){SN_RUMBLE,43,4,{20,80,0,250}};exchange(q,&b);assert(calls==1);
    uint8_t raw[SN_MAX_FRAME];size_t n=sn_encode(&q,raw,sizeof(raw));
    enter();raw[n-1]^=1;bytes(raw,n);assert(m.phase==MD_LEGACY&&!md_service(&m,&b,t)&&calls==1);
    enter();assert(edge(0,50).action==MD_KEEP);assert(edge(1,70).action==MD_PAD);
    enter();raw[n-1]^=1;bytes(raw,n);assert(m.phase==MD_WAIT);assert(edge(0,50).action==MD_PAD);assert(!md_service(&m,&b,t)&&calls==1);
    init(1,0);enter();bytes(raw,n);assert(m.phase==MD_WAIT);t+=25001;assert(!md_service(&m,&b,t)&&calls==1);
    init(1,0);enter();edge(0,50);t+=25001;assert(md_tick(&m,t).action==MD_PAD);edge(1,1);assert(m.phase==MD_LEGACY);
    init(1,0);enter();bytes(raw,n);assert(md_service(&m,&b,t));assert(calls==2);assert(edge(0,50).action==MD_NIBBLE);assert(edge(1,300).action==MD_PAD);
    puts("PASS: disabled mode, 10000 legacy pulses, bad negotiation, timeout, wrap, ping, rumble mock, CRC, premature clock, stuck TH, bad reply clock");return 0;
}
