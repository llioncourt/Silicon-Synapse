#ifndef SN_SEGA_HOOK_H
#define SN_SEGA_HOOK_H
#include "../transport/md_link.h"
/* Single owner: BlueRetro bare APP CPU. No RTOS, radio or external callbacks. */
typedef struct {
    md_link link;
    uint32_t cycles, us, begun;
    uint8_t p2;
} sn_sega;
static inline void sn_sega_init(sn_sega *s, int enabled, int p1, int p2, uint32_t cycles) {
    memset(s,0,sizeof(*s)); s->cycles=cycles; s->p2=!!p2;
    md_init(&s->link,enabled,p1,0);
}
static inline uint32_t sn_sega_time(sn_sega *s,uint32_t cycles,uint32_t mhz) {
    /* Keep fractional cycles and handle CCOUNT wrap; call continuously. */
    uint32_t d=(cycles-s->cycles)/mhz;
    s->cycles+=d*mhz; s->us+=d; return s->us;
}
static inline int sn_sega_observe(sn_sega *s,int p1,int p2,uint32_t now) {
    if(!s->link.enabled) return 0;
    if(s->p2!=!!p2) {
        s->p2=!!p2; md_init(&s->link,1,p1,now); return 0;
    }
    if(s->link.high!=!!p1) {
        (void)md_edge(&s->link,p1,now);
        if(s->link.phase==MD_ACK) {s->begun=now; return 1;}
    } else (void)md_tick(&s->link,now);
    return 0;
}
/* ACK through TX: bounded session, P2 activity preempts, only pure dispatch.
 * Caller restores original pad output on MD_PAD, including abort. */
static inline md_result sn_sega_step(sn_sega *s,int p1,int p2,uint32_t now) {
    if(s->p2!=!!p2 || now-s->begun>=100000u) {
        s->p2=!!p2; md_init(&s->link,s->link.enabled,p1,now); return md_out(MD_PAD,0);
    }
    if(md_tick(&s->link,now).action==MD_PAD) return md_out(MD_PAD,0);
    md_result r=md_out(MD_KEEP,0);
    if(s->link.high!=!!p1) r=md_edge(&s->link,p1,now);
    if(s->link.phase==MD_WAIT) {
        const sn_backend none={0};
        if(!md_service(&s->link,&none,now)) return md_out(MD_PAD,0);
    }
    return r;
}
#endif
