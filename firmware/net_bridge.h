#ifndef SN_NET_BRIDGE_H
#define SN_NET_BRIDGE_H
#include "../core/net.h"
#include "../transport/md_link.h"
extern net_mail synapse_net;
/* APP CPU only: snapshot or queue; no locks, waiting, NVS or radio calls. */
static inline uint8_t sn_net_status(void *ctx,uint8_t *flags) {
    (void)ctx;*flags=(uint8_t)net_load(&synapse_net.status);return SN_OK;
}
static inline int sn_net_service(md_link *m,uint32_t now) {
    uint8_t op=m->request.op;
    if(op<NET_BEGIN||op>NET_RESULT){
        const sn_backend b={0,sn_net_status,0,SN_CAP_WIFI};return md_service(m,&b,now);
    }
    if(m->phase!=MD_WAIT||!m->high)return 0;
    sn_frame r={0};r.op=op|0x80u;r.seq=m->request.seq;r.len=1;r.data[0]=SN_BAD_ARG;
    if(op==NET_RESULT&&m->request.len==0){
        uint8_t busy=(uint8_t)net_load(&synapse_net.full);uint32_t v=net_load(&synapse_net.status);r.len=4;r.data[0]=SN_OK;r.data[1]=(uint8_t)v;r.data[2]=(uint8_t)(v>>8);r.data[3]=busy;
    }else if(op!=NET_RESULT&&m->request.len<=32){
        net_msg q={0};q.op=op;q.len=m->request.len;
        for(unsigned i=0;i<q.len;i++)q.data[i]=m->request.data[i];
        if(!(net_load(&synapse_net.status)&NET_READY))r.data[0]=SN_IO;
        else r.data[0]=net_put(&synapse_net,&q)?SN_OK:SN_IO;
        net_wipe(&q,sizeof(q));
        net_wipe(m->request.data,sizeof(m->request.data));net_wipe(m->rx,sizeof(m->rx));
    }
    m->tx_count=(uint8_t)sn_encode(&r,m->tx,sizeof(m->tx));m->tx_pos=0;m->phase=MD_TX;return 1;
}
#endif
