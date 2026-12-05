#define SYNAPSE_HOST_TEST 1
#include "diag.c"
#include <assert.h>
#include <stdio.h>
int main(void){
 for(unsigned k=0;k<=100;k++)for(unsigned m=1;m<=8;m*=2){S.k=k;input(m);assert(S.k<=100);}
 memset(&S,0,sizeof(S));input(64);assert(S.ns==1&&S.ssid[0]=='A');input(8);input(64);assert(S.ns==2&&S.ssid[1]=='B');input(16);assert(S.ns==1&&S.ssid[1]==0);
 input(32);assert(S.field==1);for(unsigned i=0;i<80;i++)input(64);assert(S.np==63);input(16);assert(S.np==62&&S.psk[62]==0);
 S.k=95;input(128);assert(S.msg==1&&S.op==1&&S.seen&&host_port==64&&host_dir==64);for(unsigned i=0;i<40;i++)assert(S.tx[i]==0);
 S.k=98;unsigned seq=S.seq;input(128);assert(S.confirm==98&&S.seq==seq);input(128);assert(!S.confirm&&S.op==1&&S.msg==1&&S.seq==(uint8_t)(seq+1));
 S.k=99;input(128);assert(S.confirm==99);input(4);assert(!S.confirm);S.k=99;input(128);input(128);assert(S.op==1&&S.msg==1);
 S.k=100;input(128);assert(!S.np);for(unsigned i=0;i<63;i++)assert(!S.psk[i]);
 assert(!exchange(1,0,33)&&S.msg==7);assert(!exchange(1,0,1)&&S.msg==7);
 puts("PASS: all 404 directional transitions, editing, absent adapter, confirmation and preflight, bounds and wipe");return 0;
}
