/* SSYN-007 candidate. Host adapter only, never an ESP32 flash image. */
#include "firmware/net_bridge.h"
net_mail synapse_net;
static md_link link;
static int out;
static unsigned completed,services;
void *memcpy(void *d,const void *s,size_t n){unsigned char *a=d;const unsigned char *b=s;while(n--)*a++=*b++;return d;}
void *memset(void *d,int c,size_t n){unsigned char *a=d;while(n--)*a++=(unsigned char)c;return d;}
void bridge_init(unsigned enabled,unsigned now,unsigned flags){
    md_init(&link,enabled,1,now);memset(&synapse_net,0,sizeof(synapse_net));net_store(&synapse_net.status,flags);out=-1;completed=services=0;
}
int bridge_edge(unsigned high,unsigned now){
    enum md_phase before=link.phase;
    unsigned final=before==MD_TX&&high&&!link.high&&link.tx_pos+1u==2u*link.tx_count&&md_range(now-link.last,40,200);
    md_result r=md_edge(&link,high,now);
    if(high||r.action==MD_PAD)out=-1;
    if(r.action==MD_NIBBLE)out=r.nibble;
    if(link.phase==MD_WAIT){if(!sn_net_service(&link,now))return -2;services++;}
    if(final&&link.phase==MD_LEGACY)completed++;
    return out;
}
int bridge_read(unsigned now){if(md_tick(&link,now).action==MD_PAD||link.high)out=-1;return out;}
unsigned bridge_phase(void){return link.phase;}
unsigned bridge_completed(void){return completed;}
unsigned bridge_services(void){return services;}
