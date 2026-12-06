#ifndef SN_NET_H
#define SN_NET_H
#include <stdint.h>
#include <stddef.h>
/* One producer (APP CPU), one consumer (RTOS task); aligned 32-bit words.
 * Xtensa MEMW barriers avoid a libatomic call on the cacheless APP CPU. */
static inline uint32_t net_load(const uint32_t *p) {
#ifdef __XTENSA__
    uint32_t v=*(const volatile uint32_t *)p; __asm__ volatile("memw" ::: "memory"); return v;
#else
    return __atomic_load_n(p,__ATOMIC_ACQUIRE);
#endif
}
static inline void net_store(uint32_t *p,uint32_t v) {
#ifdef __XTENSA__
    __asm__ volatile("memw" ::: "memory"); *(volatile uint32_t *)p=v; __asm__ volatile("memw" ::: "memory");
#else
    __atomic_store_n(p,v,__ATOMIC_RELEASE);
#endif
}
enum { NET_READY=1, NET_CONFIG=2, NET_IP=4, NET_DISCOVERY=8, NET_ERROR=16, NET_REBOOT=32, NET_BT_INIT=64 };
enum { NET_BEGIN=0x10, NET_CHUNK=0x11, NET_COMMIT=0x12, NET_CLEAR=0x13, NET_RESULT=0x14 };
enum { NET_NONE, NET_ACCEPTED, NET_INVALID, NET_STORAGE, NET_EXPIRED };
typedef struct {uint8_t op,len,data[32];} net_msg;
typedef struct {uint32_t full,status; net_msg msg;} net_mail;
static inline int net_put(net_mail *m,const net_msg *q) {
    if(q->len>32 || net_load(&m->full)) return 0;
    m->msg.op=q->op; m->msg.len=q->len;
    for(unsigned i=0;i<q->len;i++) m->msg.data[i]=q->data[i];
    net_store(&m->full,1); return 1;
}
static inline int net_take(net_mail *m,net_msg *q) {
    if(!net_load(&m->full)) return 0;
    q->op=m->msg.op; q->len=m->msg.len;
    for(unsigned i=0;i<q->len;i++) {q->data[i]=m->msg.data[i];m->msg.data[i]=0;}
    return 1; /* consumer retains slot until result is published */
}
static inline void net_finish(net_mail *m,uint32_t status) {net_store(&m->status,status);net_store(&m->full,0);}
/* Versioned single NVS blob; explicit lengths, no implicit string parsing. */
typedef struct {uint8_t version,ssid_len,psk_len,bytes[95];} net_config;
typedef struct {net_config cfg;uint8_t used,active;uint32_t last;} net_stage;
static inline void net_wipe(void *p,size_t n) {volatile uint8_t *v=p;while(n--)*v++=0;}
static inline int net_lengths(unsigned s,unsigned p) {return s>=1&&s<=32&&(p==0||(p>=8&&p<=63));}
static inline int net_valid(const net_config *c) {
    if(c->version!=1||!net_lengths(c->ssid_len,c->psk_len))return 0;
    for(unsigned i=0;i<(unsigned)c->ssid_len+c->psk_len;i++) {
        if(!c->bytes[i])return 0;
        if(i>=c->ssid_len&&(c->bytes[i]<32||c->bytes[i]>126))return 0;
    }return 1;
}
/* persist(NULL) erases; callback must commit before returning success. */
typedef int (*net_persist)(void *,const net_config *);
static inline uint8_t net_apply(net_stage *s,const net_msg *q,uint32_t now,net_persist save,void *ctx) {
    if(s->active && now-s->last>=30000u)net_wipe(s,sizeof(*s));
    switch(q->op){
    case NET_BEGIN:
        net_wipe(s,sizeof(*s));
        if(q->len!=2||!net_lengths(q->data[0],q->data[1]))return NET_INVALID;
        s->cfg.version=1;s->cfg.ssid_len=q->data[0];s->cfg.psk_len=q->data[1];s->active=1;s->last=now;return NET_ACCEPTED;
    case NET_CHUNK:
        if(!s->active)return NET_EXPIRED;
        if(q->len<2||q->len>32||q->data[0]!=s->used||s->used+q->len-1u>(unsigned)s->cfg.ssid_len+s->cfg.psk_len){net_wipe(s,sizeof(*s));return NET_INVALID;}
        for(unsigned i=1;i<q->len;i++)s->cfg.bytes[s->used++]=q->data[i];
        s->last=now;return NET_ACCEPTED;
    case NET_COMMIT: {
        if(!s->active)return NET_EXPIRED;
        int valid=!q->len&&s->used==(unsigned)s->cfg.ssid_len+s->cfg.psk_len&&net_valid(&s->cfg);
        uint8_t r=!valid?NET_INVALID:save(ctx,&s->cfg)?NET_ACCEPTED:NET_STORAGE;
        net_wipe(s,sizeof(*s));return r; }
    case NET_CLEAR:
        net_wipe(s,sizeof(*s));return q->len?NET_INVALID:save(ctx,0)?NET_ACCEPTED:NET_STORAGE;
    default:return NET_INVALID;
    }
}
/* UDP discovery exact query, fixed reply; no credentials, mutation or reflection payload. */
#define NET_QUERY "SYNAPSE?"
#define NET_REPLY "SYNAPSE/1"
#define NET_PORT 45123
static inline int net_discover(const uint8_t *q,size_t n) {
    if(n!=8)return 0;
    const char *key=NET_QUERY;for(unsigned i=0;i<8;i++)if(q[i]!=(uint8_t)key[i])return 0;return 1;
}
#endif
