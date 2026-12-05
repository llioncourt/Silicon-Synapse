/* Replay actual PicoDrive edge timestamps against pinned firmware C, on host. */
#include <stdio.h>
#include <stdlib.h>
#include <assert.h>
#include "firmware/net_bridge.h"
net_mail synapse_net;
static size_t values(FILE *f,unsigned *v,size_t cap){
    char line[4096];if(!fgets(line,sizeof line,f))return 0;size_t n=0;
    for(char *p=strtok(line,",\r\n");p;p=strtok(NULL,",\r\n")){
        assert(n<cap);char *e;unsigned long x=strtoul(p,&e,10);assert(!*e&&x<=UINT32_MAX);v[n++]=(unsigned)x;
    }return n;
}
int main(int argc,char **argv){
    assert(argc==2);FILE *f=fopen(argv[1],"r");assert(f);unsigned d[512],nibbles[80],request[40],response[40];size_t count,ns=0,total_edges=0,total_reads=0;
    net_store(&synapse_net.status,NET_READY|NET_BT_INIT);
    while((count=values(f,d,512))){
        size_t nr=values(f,nibbles,80),nq=values(f,request,40),nt=values(f,response,40);assert(nr&&nq&&nt&&d[0]==0);
        md_link m;md_init(&m,1,1,0);uint32_t now=0;size_t read=0;int serviced=0;
        for(size_t i=1;i<count;i++){
            now+=d[i];md_result r=md_edge(&m,!(i&1),now);
            if(r.action==MD_NIBBLE){assert(read<nr&&r.nibble==nibbles[read]);read++;}
            if(m.phase==MD_WAIT){assert(!serviced&&m.count==nq);for(size_t j=0;j<nq;j++)assert(m.rx[j]==request[j]);assert(sn_net_service(&m,now));assert(m.tx_count==nt);for(size_t j=0;j<nt;j++)assert(m.tx[j]==response[j]);serviced=1;}
        }
        assert(serviced&&m.phase==MD_LEGACY&&read==nr);
        printf("PASS op=%02x seq=%u edges=%zu nibbles=%zu request_bytes=%zu response_bytes=%zu\n",request[3],request[4],count-1,read,nq,nt);
        ns++;total_edges+=count-1;total_reads+=read;
    }
    fclose(f);assert(ns==3);printf("PASS %zu sessions, %zu actual transitions, %zu response nibbles. Host C only; no Xtensa or radio execution.\n",ns,total_edges,total_reads);return 0;
}
