#ifndef SYNAPSE_H
#define SYNAPSE_H
#include <stddef.h>
#include <stdint.h>
#include <string.h>

/* Transport-independent wire codec. No GPIO or network assumptions. */
#define SN_VERSION 1u
#define SN_MAX_PAYLOAD 32u
#define SN_MAX_FRAME (SN_MAX_PAYLOAD + 8u)
enum { SN_PING=1, SN_CAPS=2, SN_STATUS=3, SN_RUMBLE=4 };
enum { SN_OK=0, SN_BAD_ARG=1, SN_UNSUPPORTED=2, SN_IO=3 };
enum { SN_CAP_RUMBLE=1, SN_CAP_WIFI=2 };
typedef struct { uint8_t op, seq, len, data[SN_MAX_PAYLOAD]; } sn_frame;
typedef struct {
    void *ctx;
    uint8_t (*status)(void *ctx, uint8_t *flags);
    uint8_t (*rumble)(void *ctx, uint8_t weak, uint8_t strong, uint16_t ms);
    uint8_t caps;
} sn_backend;
static inline uint16_t sn_crc(const uint8_t *p, size_t n) {
    uint16_t crc=0xffffu;
    while(n--) { crc ^= (uint16_t)*p++ << 8;
        for(unsigned i=0;i<8;i++) crc=(uint16_t)((crc&0x8000u)?((uint32_t)crc<<1)^0x1021u:(uint32_t)crc<<1);
    } return crc;
}
static inline size_t sn_encode(const sn_frame *f, uint8_t *out, size_t cap) {
    if(!f || !out || f->len>SN_MAX_PAYLOAD || cap<(size_t)f->len+8u) return 0;
    out[0]=0xa5; out[1]=0x5a; out[2]=SN_VERSION; out[3]=f->op; out[4]=f->seq; out[5]=f->len;
    memcpy(out+6,f->data,f->len);
    uint16_t crc=sn_crc(out+2,(size_t)f->len+4u);
    out[6+f->len]=(uint8_t)(crc>>8); out[7+f->len]=(uint8_t)crc;
    return (size_t)f->len+8u;
}
static inline int sn_decode(const uint8_t *in, size_t n, sn_frame *f) {
    if(!in || !f || n<8 || in[0]!=0xa5 || in[1]!=0x5a || in[2]!=SN_VERSION || in[5]>SN_MAX_PAYLOAD || n!=(size_t)in[5]+8u) return 0;
    uint16_t crc=sn_crc(in+2,n-4u);
    if(in[n-2]!=(uint8_t)(crc>>8) || in[n-1]!=(uint8_t)crc) return 0;
    f->op=in[3]; f->seq=in[4]; f->len=in[5]; memcpy(f->data,in+6,f->len); return 1;
}
/* Dispatch only decoded requests. Return zero for non-request frames. */
static inline int sn_dispatch(const sn_frame *q, const sn_backend *b, sn_frame *r) {
    if(!q || !b || !r || q==r || (q->op&0x80u) || q->len>SN_MAX_PAYLOAD) return 0;
    memset(r,0,sizeof(*r)); r->op=q->op|0x80u; r->seq=q->seq; r->len=1; r->data[0]=SN_BAD_ARG;
    uint8_t caps=b->caps; if(!b->rumble) caps &= (uint8_t)~SN_CAP_RUMBLE; if(!b->status) caps &= (uint8_t)~SN_CAP_WIFI;
    switch(q->op) {
    case SN_PING:
        if(q->len>SN_MAX_PAYLOAD-1u) break;
        r->data[0]=SN_OK; r->len=(uint8_t)(q->len+1u); memcpy(r->data+1,q->data,q->len); break;
    case SN_CAPS:
        if(q->len) break;
        r->data[0]=SN_OK; r->len=2; r->data[1]=caps; break;
    case SN_STATUS:
        if(q->len) break;
        if(!b->status) { r->data[0]=SN_UNSUPPORTED; break; }
        r->data[0]=b->status(b->ctx,&r->data[1]); if(r->data[0]==SN_OK) r->len=2; break;
    case SN_RUMBLE:
        if(q->len!=4) break;
        { uint16_t ms=(uint16_t)(((uint16_t)q->data[2]<<8)|q->data[3]);
          if(ms>1000u || (!ms && (q->data[0]||q->data[1]))) break;
          if(!(caps&SN_CAP_RUMBLE)) { r->data[0]=SN_UNSUPPORTED; break; }
          r->data[0]=b->rumble(b->ctx,q->data[0],q->data[1],ms); }
        break;
    default: r->data[0]=SN_UNSUPPORTED;
    } return 1;
}
#endif
