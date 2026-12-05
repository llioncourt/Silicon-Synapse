#ifndef SN_MD_HOST_H
#define SN_MD_HOST_H
#include "../core/synapse.h"
/* Platform must supply a monotonic delay, TH output, and input-only D0..D3.
 * Calls must be exclusive with normal pad polling, and run outside IRQs.
 * Timings are experimental; do not deploy before physical validation. */
typedef struct { void *ctx; void (*th)(void *,int); void (*delay)(void *,uint32_t); uint8_t (*read)(void *); } md_host_io;
static inline void md_host_pulse(const md_host_io *io,uint32_t gap,uint32_t width) {
    io->delay(io->ctx,gap);io->th(io->ctx,0);io->delay(io->ctx,width);io->th(io->ctx,1);
}
static inline uint8_t md_host_nibble(const md_host_io *io,uint32_t gap) {
    io->delay(io->ctx,gap);io->th(io->ctx,0);io->delay(io->ctx,20);
    uint8_t v=io->read(io->ctx)&15u;io->delay(io->ctx,40);io->th(io->ctx,1);return v;
}
static inline int md_host_exchange(const md_host_io *io,const sn_frame *q,sn_frame *r) {
    uint8_t tx[SN_MAX_FRAME],rx[SN_MAX_FRAME];size_t n=sn_encode(q,tx,sizeof(tx)),total=6;
    if(!io||!io->th||!io->delay||!io->read||!r||!n||(q->op&0x80u)) return 0;
    io->th(io->ctx,1);
    md_host_pulse(io,10000,3000);md_host_pulse(io,1000,5000);md_host_pulse(io,1000,3000);md_host_pulse(io,1000,7000);
    if(md_host_nibble(io,50)!=10) goto fail;
    for(size_t i=0;i<n;i++)for(unsigned bit=0;bit<8;bit++)md_host_pulse(io,50,(tx[i]&(1u<<bit))?100:40);
    for(size_t i=0;i<total;i++) {
        uint8_t low=md_host_nibble(io,i?50:5000);rx[i]=(uint8_t)(low|(md_host_nibble(io,50)<<4));
        if(i==5) {if(rx[0]!=0xa5||rx[1]!=0x5a||rx[2]!=SN_VERSION||rx[5]>SN_MAX_PAYLOAD)goto fail;total=(size_t)rx[5]+8u;}
    }
    if(sn_decode(rx,total,r)&&r->op==(q->op|0x80u)&&r->seq==q->seq&&r->len) return 1;
fail:
    io->th(io->ctx,1);io->delay(io->ctx,26000);return 0;
}
#endif
