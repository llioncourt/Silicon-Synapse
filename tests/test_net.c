#include "../core/net.h"
#include <assert.h>
#include <pthread.h>
#include <sched.h>
#include <stdio.h>
#include <string.h>
static net_mail m;
static unsigned saved;
static net_config persisted;
static int save(void *ctx,const net_config *c){if(ctx)return 0;saved++;if(c)persisted=*c;else memset(&persisted,0,sizeof(persisted));return 1;}
static void *producer(void *unused){(void)unused;for(unsigned i=0;i<100000;i++){net_msg q={NET_CHUNK,4,{i,i>>8,i>>16,i>>24}};while(!net_put(&m,&q))sched_yield();}return 0;}
static void *consumer(void *unused){(void)unused;for(unsigned i=0;i<100000;i++){net_msg q;while(!net_take(&m,&q))sched_yield();assert(q.op==NET_CHUNK&&q.len==4&&q.data[0]==(uint8_t)i&&q.data[1]==(uint8_t)(i>>8)&&q.data[2]==(uint8_t)(i>>16));net_finish(&m,i);}return 0;}
int main(void){pthread_t a,b;assert(!pthread_create(&a,0,producer,0));assert(!pthread_create(&b,0,consumer,0));assert(!pthread_join(a,0)&&!pthread_join(b,0));assert(net_load(&m.status)==99999&&!net_load(&m.full));
    net_stage s={0};net_msg q={NET_BEGIN,2,{3,8}};assert(net_apply(&s,&q,1,save,0)==NET_ACCEPTED);
    q=(net_msg){NET_CHUNK,12,{0,'a','b','c','p','a','s','s','w','o','r','d'}};assert(net_apply(&s,&q,2,save,0)==NET_ACCEPTED);
    q=(net_msg){NET_COMMIT,0,{0}};assert(net_apply(&s,&q,3,save,0)==NET_ACCEPTED&&saved==1&&net_valid(&persisted)&&!s.active);
    assert(!memcmp(persisted.bytes,"abcpassword",11));assert(net_apply(&s,&q,4,save,0)==NET_EXPIRED);
    q=(net_msg){NET_BEGIN,2,{32,63}};assert(net_apply(&s,&q,UINT32_MAX-10,save,0)==NET_ACCEPTED);
    q=(net_msg){NET_CHUNK,2,{0,1}};assert(net_apply(&s,&q,30000,save,0)==NET_EXPIRED);
    q=(net_msg){NET_BEGIN,2,{1,0}};assert(net_apply(&s,&q,1,save,0)==NET_ACCEPTED);
    q=(net_msg){NET_CHUNK,2,{1,'a'}};assert(net_apply(&s,&q,2,save,0)==NET_INVALID&&!s.active);
    q=(net_msg){NET_CLEAR,0,{0}};assert(net_apply(&s,&q,3,save,(void*)1)==NET_STORAGE&&saved==1);assert(net_apply(&s,&q,4,save,0)==NET_ACCEPTED&&saved==2&&!net_valid(&persisted));
    assert(net_discover((const uint8_t*)NET_QUERY,8));assert(!net_discover((const uint8_t*)NET_QUERY,7));assert(!net_discover((const uint8_t*)"SYNAPSE!",8));puts("PASS: 100000 threaded messages, staging, persistence callback, timeout wrap, storage error, discovery filter");return 0;}
