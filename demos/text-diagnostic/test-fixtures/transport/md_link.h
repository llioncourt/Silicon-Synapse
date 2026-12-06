#ifndef SN_MD_LINK_H
#define SN_MD_LINK_H
#include "../core/synapse.h"

/* Experimental timing model; not a board driver. All times are microseconds.
 * Console drives TH only. Adapter owns D0..D3; low nibble is sent first.
 * Caller serializes edge, tick, and service. Never dispatch inside a GPIO ISR. */
enum md_phase { MD_LEGACY, MD_ACK, MD_RX, MD_WAIT, MD_TX };
enum md_action { MD_PAD, MD_KEEP, MD_NIBBLE };
typedef struct { enum md_action action; uint8_t nibble; } md_result;
typedef struct {
    enum md_phase phase;
    uint8_t enabled, high, magic, candidate, bit, count, total, tx_count, tx_pos;
    uint32_t last;
    uint8_t rx[SN_MAX_FRAME], tx[SN_MAX_FRAME];
    sn_frame request;
} md_link;
static inline md_result md_out(enum md_action a, uint8_t n) { return (md_result){a,n}; }
static inline void md_init(md_link *m, int enable, int high, uint32_t now) {
    memset(m,0,sizeof(*m)); m->enabled=!!enable; m->high=!!high; m->last=now;
}
static inline md_result md_abort(md_link *m) {
    m->phase=MD_LEGACY; m->magic=m->candidate=m->bit=m->count=m->total=m->tx_count=m->tx_pos=0;
    return md_out(MD_PAD,0);
}
static inline int md_range(uint32_t n,uint32_t lo,uint32_t hi) { return n>=lo && n<=hi; }
static inline md_result md_tick(md_link *m,uint32_t now) {
    if(m->phase!=MD_LEGACY && now-m->last>25000u) return md_abort(m);
    if(m->phase==MD_LEGACY && now-m->last>15000u) m->magic=m->candidate=0;
    return md_out(m->phase==MD_LEGACY?MD_PAD:MD_KEEP,0);
}
static inline md_result md_edge(md_link *m,int high,uint32_t now) {
    static const uint16_t key[4]={3000,5000,3000,7000};
    uint32_t dt=now-m->last; high=!!high;
    (void)md_tick(m,now);
    if(high==m->high) return md_out(m->phase==MD_LEGACY?MD_PAD:MD_KEEP,0);
    m->high=(uint8_t)high; m->last=now;
    if(!m->enabled) return md_abort(m);
    if(m->phase==MD_LEGACY) {
        if(!high) {
            if(dt>=10000u) {m->magic=0; m->candidate=1;}
            else if(m->magic && md_range(dt,800,1200)) m->candidate=1;
            else m->magic=m->candidate=0;
        } else if(m->candidate) {
            m->candidate=0;
            if(md_range(dt,key[m->magic]-200u,key[m->magic]+200u)) {
                if(++m->magic==4) {m->phase=MD_ACK; m->magic=0;}
            } else m->magic=0;
        } else m->magic=0;
        return md_out(MD_PAD,0);
    }
    if(m->phase==MD_ACK) {
        if(!high && md_range(dt,20,250)) return md_out(MD_NIBBLE,0xa);
        if(high && md_range(dt,40,200)) {m->phase=MD_RX; return md_out(MD_KEEP,0);}
        return md_abort(m);
    }
    if(m->phase==MD_RX) {
        if(!high) return md_range(dt,20,250)?md_out(MD_KEEP,0):md_abort(m);
        unsigned v;
        if(md_range(dt,30,50)) v=0;
        else if(md_range(dt,90,110)) v=1;
        else return md_abort(m);
        if(!m->bit) m->rx[m->count]=0;
        m->rx[m->count]|=(uint8_t)(v<<m->bit);
        if(++m->bit==8) {
            m->bit=0; ++m->count;
            if(m->count==6) {
                if(m->rx[5]>SN_MAX_PAYLOAD) return md_abort(m);
                m->total=(uint8_t)(m->rx[5]+8u);
            }
            if(m->total && m->count==m->total) {
                if(!sn_decode(m->rx,m->count,&m->request) || (m->request.op&0x80u)) return md_abort(m);
                m->phase=MD_WAIT;
            }
        }
        return md_out(MD_KEEP,0);
    }
    if(m->phase==MD_WAIT) return md_abort(m); /* clock before service is a fault */
    if(m->phase==MD_TX) {
        if(!high) {
            if(!md_range(dt,20,m->tx_pos?250u:25000u)) return md_abort(m);
            return md_out(MD_NIBBLE,(uint8_t)((m->tx[m->tx_pos/2]>>((m->tx_pos%2)*4))&15));
        }
        if(!md_range(dt,40,200)) return md_abort(m);
        if(++m->tx_pos==2u*m->tx_count) return md_abort(m);
        return md_out(MD_KEEP,0);
    }
    return md_abort(m);
}
/* Host task only; backend must be bounded/nonblocking in a real integration. */
static inline int md_service(md_link *m,const sn_backend *b,uint32_t now) {
    (void)md_tick(m,now);
    if(m->phase!=MD_WAIT || !m->high) return 0;
    sn_frame response;
    if(!sn_dispatch(&m->request,b,&response)) { (void)md_abort(m); return 0; }
    m->tx_count=(uint8_t)sn_encode(&response,m->tx,sizeof(m->tx));
    if(!m->tx_count) { (void)md_abort(m); return 0; }
    m->tx_pos=0; m->phase=MD_TX; return 1;
}
#endif
