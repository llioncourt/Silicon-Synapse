#include "../transport/md_link.h"
#include "../transport/md_host.h"
#include <assert.h>
#include <stdio.h>
typedef struct { md_link link; uint32_t now; uint8_t bus; unsigned calls, absent, corrupt; sn_backend backend; } fixture;
static uint8_t rumble(void *ctx,uint8_t w,uint8_t s,uint16_t ms) {fixture *f=ctx;assert(w==20&&s==80&&ms==250);f->calls++;return SN_OK;}
static void th(void *ctx,int high) {fixture *f=ctx; if(f->absent)return;md_result r=md_edge(&f->link,high,f->now);if(r.action==MD_NIBBLE)f->bus=r.nibble;else if(r.action==MD_PAD)f->bus=15;}
static void delay(void *ctx,uint32_t us) {fixture *f=ctx;f->now+=us;if(f->absent)return;if(md_tick(&f->link,f->now).action==MD_PAD)f->bus=15;(void)md_service(&f->link,&f->backend,f->now);}
static uint8_t read_bus(void *ctx) {fixture *f=ctx;return (uint8_t)(f->bus ^ ((f->corrupt&&f->link.phase==MD_TX&&f->link.tx_pos==3)?1u:0u));}
int main(void) {
    fixture f={0};f.bus=15;f.backend=(sn_backend){&f,0,rumble,SN_CAP_RUMBLE};md_init(&f.link,1,1,0);
    md_host_io io={&f,th,delay,read_bus};sn_frame q={SN_PING,41,3,{3,2,1}},r;
    assert(md_host_exchange(&io,&q,&r)&&r.len==4&&r.data[0]==SN_OK&&!memcmp(r.data+1,q.data,3));assert(f.link.phase==MD_LEGACY);
    q=(sn_frame){SN_RUMBLE,42,4,{20,80,0,250}};assert(md_host_exchange(&io,&q,&r)&&r.data[0]==SN_OK&&f.calls==1);
    f.corrupt=1;q=(sn_frame){SN_PING,43,1,{7}};assert(!md_host_exchange(&io,&q,&r)&&f.link.phase==MD_LEGACY);f.corrupt=0;
    assert(md_host_exchange(&io,&q,&r));f.absent=1;f.bus=15;assert(!md_host_exchange(&io,&q,&r));f.absent=0;
    md_init(&f.link,0,1,f.now);assert(!md_host_exchange(&io,&q,&r)&&f.link.phase==MD_LEGACY);
    assert(f.calls==1);puts("PASS: independent host exchange, response length discovery, rumble mock, corrupted response, missing adapter, disabled mode");return 0;
}
