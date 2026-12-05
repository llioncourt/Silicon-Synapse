#include "../firmware/sega_hook.h"
#include "../transport/md_host.h"
#include <assert.h>
#include <stdio.h>
typedef struct {sn_sega s; uint32_t now; int p1,p2,owned; uint8_t bus; unsigned restores; int preempt;} fixture;
static void step(fixture *f) {
    if(!f->owned) {f->owned=sn_sega_observe(&f->s,f->p1,f->p2,f->now);return;}
    md_result r=sn_sega_step(&f->s,f->p1,f->p2,f->now);
    if(r.action==MD_PAD){f->owned=0; f->bus=15;f->restores++;}
    else if(r.action==MD_NIBBLE)f->bus=r.nibble;
}
static void th(void *ctx,int hi){fixture *f=ctx;f->p1=hi;step(f);}
static void delay(void *ctx,uint32_t us){fixture *f=ctx;f->now+=us;if(f->preempt&&f->owned){f->p2^=1;f->preempt=0;}step(f);}
static uint8_t readbus(void *ctx){return ((fixture *)ctx)->bus;}
static void init(fixture *f,int enabled){memset(f,0,sizeof(*f));f->p1=f->p2=1;f->bus=15;sn_sega_init(&f->s,enabled,1,1,0);}
int main(void){
    fixture f;init(&f,1);md_host_io io={&f,th,delay,readbus};sn_frame q={SN_PING,7,1,{23}},r;
    assert(md_host_exchange(&io,&q,&r)&&r.len==2&&r.data[1]==23&&f.restores==1&&!f.owned);
    q=(sn_frame){SN_CAPS,8,0,{0}};assert(md_host_exchange(&io,&q,&r)&&r.data[1]==0);
    q=(sn_frame){SN_RUMBLE,9,4,{20,80,0,250}};assert(md_host_exchange(&io,&q,&r)&&r.data[0]==SN_UNSUPPORTED);
    f.preempt=1;assert(!md_host_exchange(&io,&q,&r)&&!f.owned);assert(md_host_exchange(&io,&q,&r));
    init(&f,0);assert(!md_host_exchange(&io,&q,&r)&&f.restores==0);
    init(&f,1);md_host_pulse(&io,10000,3000);md_host_pulse(&io,1000,5000);f.p2=0;step(&f);md_host_pulse(&io,1000,3000);md_host_pulse(&io,1000,7000);assert(!f.owned);
    init(&f,1);md_host_pulse(&io,10000,3000);md_host_pulse(&io,1000,5000);md_host_pulse(&io,1000,3000);md_host_pulse(&io,1000,7000);assert(f.owned);f.now+=25001;step(&f);assert(!f.owned&&f.restores==1);
    init(&f,1);f.s.link.phase=MD_RX;f.s.begun=0;f.s.link.last=99999;assert(sn_sega_step(&f.s,1,1,100000).action==MD_PAD);
    sn_sega s;sn_sega_init(&s,1,1,1,UINT32_MAX-119);assert(sn_sega_time(&s,120,240)==1);assert(sn_sega_time(&s,359,240)==1);assert(sn_sega_time(&s,360,240)==2);
    puts("PASS: integrated session model, no fake capabilities, P2 preemption, timeout, opt-in, recovery, CCOUNT wrap");return 0;
}
