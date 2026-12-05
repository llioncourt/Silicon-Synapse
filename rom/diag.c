/* Silicon Synapse SSYN-005B. Native 68000, no simulated adapter responses. */
#include <stdint.h>
#include <stddef.h>
#define B(a) (*(volatile uint8_t *)(a))
#define W(a) (*(volatile uint16_t *)(a))
#define L(a) (*(volatile uint32_t *)(a))
#define DATA W(0xc00000)
#define CTRL W(0xc00004)
#define PORT B(0xa10003)
#define DIR B(0xa10009)
#define MAX 32
#define OK 0
#define NET_BEGIN 16
#define NET_CHUNK 17
#define NET_COMMIT 18
#define NET_CLEAR 19
#define NET_RESULT 20
/* Work RAM, explicitly initialized. No writable ELF sections. */
typedef struct {uint8_t ssid[32],psk[63],ns,np,field,k,prev,seq,msg,flags,op,result,busy;uint8_t tx[40],rx[40],confirm,seen;} State;
#ifdef SYNAPSE_HOST_TEST
static State host_state;
#define S host_state
static uint8_t host_port,host_dir,host_idle=15;
#undef PORT
#undef DIR
#define PORT host_port
#define DIR host_dir
#else
#define S (*(State*)0xff0000)
#endif
extern const uint8_t font[96][8];
uint32_t __udivsi3(uint32_t n,uint32_t d){uint32_t q=0,r=0;for(unsigned i=0;i<32;i++){uint32_t carry=r>>31;r=(r<<1)|(n>>31);n<<=1;q<<=1;if(carry||r>=d){r-=d;q|=1;}}return q;}
uint32_t __umodsi3(uint32_t n,uint32_t d){return n-__udivsi3(n,d)*d;}
uint32_t __mulsi3(uint32_t a,uint32_t b){uint32_t r=0;while(b){if(b&1)r+=a;a<<=1;b>>=1;}return r;}
int32_t __divsi3(int32_t a,int32_t b){uint32_t x=a<0?0u-(uint32_t)a:(uint32_t)a,y=b<0?0u-(uint32_t)b:(uint32_t)b,q=__udivsi3(x,y);return (int32_t)((a<0)!=(b<0)?0u-q:q);}
void *memset(void *p,int c,size_t n){uint8_t *b=p;while(n--)*b++=(uint8_t)c;return p;}
void *memcpy(void *p,const void *q,size_t n){uint8_t *d=p;const uint8_t *s=q;while(n--)*d++=*s++;return p;}
/* Routine at 0x220: move.l 4(sp),d0; dbra d0,loop; rts.
 * 68000 10-cycle taken DBRA, 7.60-7.67 MHz. Timing unverified on target. */
#ifdef SYNAPSE_HOST_TEST
static void waitn(uint32_t n){(void)n;}
static void th(int hi){if(hi)PORT=0x40;else PORT=0;}
static void pulse(unsigned gap,unsigned width){(void)gap;(void)width;th(0);th(1);}
static uint8_t nib(unsigned gap){(void)gap;th(0);th(1);return host_idle;}
#else
static __attribute__((noinline)) void waitn(uint32_t n){((void(*)(uint32_t))0x220)(n);}
static void th(int hi){if(hi)PORT=0x40;else PORT=0;}
static __attribute__((noinline)) void pulse(unsigned gap,unsigned width){((void(*)(uint32_t,uint32_t))0x240)(gap,width);}
static __attribute__((noinline)) uint8_t nib(unsigned gap){return (uint8_t)((uint32_t(*)(uint32_t))0x280)(gap);}
#endif
static uint16_t crc(const uint8_t *p,unsigned n){uint16_t c=0xffff;while(n--){c^=(uint16_t)*p++<<8;for(unsigned b=0;b<8;b++)c=(uint16_t)((c<<1)^((c&0x8000)?0x1021:0));}return c;}
/* Error codes: 1 ACK, 2 header, 3 CRC, 4 sequence/op, 5 remote error. */
static int exchange(uint8_t op,const uint8_t *p,uint8_t n){
    uint8_t *t=S.tx,*r=S.rx;unsigned total=6;uint16_t c;
    if(n>MAX||(n&&!p)||(op&128)){S.msg=7;return 0;}
    t[0]=0xa5;t[1]=0x5a;t[2]=1;t[3]=op;t[4]=++S.seq;t[5]=n;if(n)memcpy(t+6,p,n);c=crc(t+2,n+4);t[n+6]=c>>8;t[n+7]=c;
    DIR=0x40;th(1);pulse(7700,2290);pulse(745,3820);pulse(745,2290);pulse(745,5350);
    S.msg=1;if(nib(30)!=10)goto fail;
    for(unsigned i=0;i<n+8u;i++)for(unsigned b=0;b<8;b++){if(t[i]&(1u<<b))pulse(30,73);else pulse(30,27);}
    for(unsigned i=0;i<total;i++){uint8_t lo;if(i)lo=nib(30);else lo=nib(3800);r[i]=lo|(nib(30)<<4);if(i==5){S.msg=2;if(r[0]!=0xa5||r[1]!=0x5a||r[2]!=1||r[5]>MAX||!r[5])goto fail;total=r[5]+8u;}}
    S.msg=3;c=crc(r+2,total-4);if(r[total-2]!=(uint8_t)(c>>8)||r[total-1]!=(uint8_t)c)goto fail;
    S.msg=4;if(r[3]!=(op|128)||r[4]!=t[4])goto fail;
    S.result=r[6];if(r[6])S.msg=5;else S.msg=0;memset(t,0,40);return !S.msg;
fail:th(1);waitn(20000);memset(t,0,40);return 0;
}
static void vram(uint16_t a){L(0xc00004)=0x40000000u|((uint32_t)(a&0x3fff)<<16)|(a>>14);}
static void reg(unsigned r,unsigned v){CTRL=0x8000|(r<<8)|v;}
static void put(unsigned x,unsigned y,const char *p,unsigned pal){vram(0xc000+2*(y*64+x));while(*p){unsigned c=(uint8_t)*p++;if(c<32||c>=128)c=32;DATA=(pal<<13)|(c-31);}}
static void ch(unsigned x,unsigned y,unsigned c,unsigned pal){vram(0xc000+2*(y*64+x));if(c<32||c>=128)c=32;DATA=(pal<<13)|(c-31);}
static void clear(void){vram(0xc000);for(unsigned i=0;i<2048;i++)DATA=0;}
static void hex(unsigned x,unsigned y,uint8_t n){const char *h="0123456789ABCDEF";ch(x,y,h[n>>4],0);ch(x+1,y,h[n&15],0);}
static void field(unsigned row,const uint8_t *p,unsigned n,int secret){unsigned start=0;if(n>32)start=n-32;for(unsigned i=0;i<32;i++){volatile unsigned c=' ';if(i+start<n){if(secret)c='*';else c=p[i+start];}ch(3+i,row,c,0);}}
static const char keys[]="ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789 !\"#$%&'()*+,-./:;<=>?@[\\]^_`{|}~";
_Static_assert(sizeof(keys)==96,"keyboard size");
static const char *const actions[]={"PING","CAPS","STATUS","SAVE WIFI","CLEAR WIFI","ERASE FIELD"};
static void screen(void){
    put(3,1,"SILICON SYNAPSE  /  SSYN-005B",1);put(3,2,"MEGA DRIVE / CDX DIAGNOSTICS",0);
    if(S.field)put(3,4,"SSID   ",1);else put(3,4,"SSID  <",1);
    field(5,S.ssid,S.ns,0);
    if(S.field)put(3,6,"PASSWORD  <",1);else put(3,6,"PASSWORD   ",1);
    field(7,S.psk,S.np,1);
    put(3,9,"D-PAD SELECT  A ADD  B DELETE",0);put(3,10,"C FIELD  START EXECUTE ACTION",0);
    for(unsigned row=0,i=0;row<5;row++)for(unsigned col=0;col<19;col++,i++){
        volatile unsigned c=(unsigned char)keys[i];if(c==' ')c=127;
        volatile unsigned x=3+col*2,y=12+row;
        if(S.k==i)ch(x,y,c,2);else ch(x,y,c,0);
    }
    for(unsigned row=0,i=0;row<2;row++)for(unsigned col=0;col<3;col++,i++){
        volatile unsigned x=3+col*12,y=18+row;
        if(S.k==95+i)put(x,y,actions[i],2);else put(x,y,actions[i],1);
    }
    put(3,21,"                                  ",0);
    if(S.confirm)put(3,21,"START AGAIN TO CONFIRM",1);else if(S.seen)put(3,21,"RESPONSE / ERROR FROM DB9",1);else put(3,21,"NOT TESTED - SELECT PING",1);
    put(3,22,"LAST OP: ",0);hex(12,22,S.op);put(16,22,"ERROR:",0);hex(23,22,S.msg);put(27,22,"RES:",0);hex(32,22,S.result);
    put(3,23,"STATUS:",0);hex(11,23,S.flags);put(16,23,"BUSY:",0);hex(22,23,S.busy);
    put(3,24,"01 READY 02 CONFIG 04 IP 08 UDP",0);put(3,25,"10 ERR 20 REBOOT 40 BT INIT",0);
    put(3,26,"ERR 01 ACK 02 HDR 03 CRC 04 SEQ",0);put(3,27,"05 REMOTE 06 TIMEOUT 07 LENGTH",0);
}
/* Read actual 3-button pad; no writes to data directions besides TH. */
static uint8_t pad(void){th(1);waitn(4);uint8_t a=PORT;th(0);waitn(4);uint8_t b=PORT;th(1);return (uint8_t)((~a&0x3f)|((~b&0x30)<<2));}
static void frame(void){while(CTRL&8){}while(!(CTRL&8)){} }
static int cmd(uint8_t op,const uint8_t *p,uint8_t n){S.seen=1;S.op=op;S.result=0;return exchange(op,p,n);}
static int pending(void){for(unsigned i=0;i<20;i++){waitn(20000);if(!cmd(NET_RESULT,0,0))return 0;if(S.rx[5]!=4){S.msg=7;return 0;}S.flags=S.rx[7];S.result=S.rx[8];S.busy=S.rx[9];if(!S.busy){if(S.result==1)S.msg=0;else S.msg=5;return !S.msg;}}S.msg=6;return 0;}
static int mutation(uint8_t op,const uint8_t *p,uint8_t n){return cmd(op,p,n)&&pending();}
static int verified_ping(void){uint8_t p=0x53;if(!cmd(1,&p,1))return 0;if(S.rx[5]!=2||S.rx[7]!=p){S.msg=7;return 0;}return 1;}
static void save(void){uint8_t d[32];if(!S.ns||(S.np&&S.np<8)){S.msg=7;return;}if(!verified_ping())return;d[0]=S.ns;d[1]=S.np;if(!mutation(NET_BEGIN,d,2)){memset(d,0,32);return;}unsigned total=S.ns+S.np;for(unsigned i=0;i<total;){unsigned n=total-i;if(n>31)n=31;d[0]=i;for(unsigned j=0;j<n;j++){unsigned k=i+j;if(k<S.ns)d[j+1]=S.ssid[k];else d[j+1]=S.psk[k-S.ns];}if(!mutation(NET_CHUNK,d,n+1)){memset(d,0,32);return;}i+=n;}memset(d,0,32);if(mutation(NET_COMMIT,0,0)){memset(S.psk,0,63);S.np=0;}}
static void action(void){switch(S.k){case 95:verified_ping();break;case 96:if(cmd(2,0,0)){if(S.rx[5]==2)S.result=S.rx[7];else S.msg=7;}break;case 97:if(cmd(3,0,0)){if(S.rx[5]==2)S.flags=S.rx[7];else S.msg=7;}break;case 98:case 99:if(S.confirm!=S.k){S.confirm=S.k;return;}S.confirm=0;if(S.k==98)save();else if(verified_ping())mutation(NET_CLEAR,0,0);break;case 100:if(S.field){memset(S.psk,0,63);S.np=0;}else{memset(S.ssid,0,32);S.ns=0;}break;}}
static void input(uint8_t e){if(e&0x7f)S.confirm=0;
      if(e&1){if(S.k>=95){if(S.k<98)S.k=76+(S.k-95)*6;else S.k=95+(S.k-98);}else if(S.k>=19)S.k-=19;}
      if(e&2){if(S.k<76)S.k+=19;else if(S.k<95)S.k=95+(S.k-76)/7;else if(S.k<98)S.k+=3;}
      if(e&4){if(S.k)S.k--;else S.k=100;}if(e&8){if(S.k<100)S.k++;else S.k=0;}
      if(e&32)S.field^=1;
      if(e&16){if(S.field&&S.np)S.psk[--S.np]=0;else if(!S.field&&S.ns)S.ssid[--S.ns]=0;}
      if(e&64&&S.k<95){if(S.field&&S.np<63)S.psk[S.np++]=keys[S.k];else if(!S.field&&S.ns<32)S.ssid[S.ns++]=keys[S.k];}
      if(e&128&&S.k>=95)action();}
void boot(void){
    /* TMSS only when hardware version low nibble is nonzero. */
    if(B(0xa10001)&15)L(0xa14000)=0x53454741;W(0xa11200)=0;B(0xc00011)=0x9f;B(0xc00011)=0xbf;B(0xc00011)=0xdf;B(0xc00011)=0xff;DIR=0x40;th(1);
    memset((void*)&S,0,sizeof(S));
    reg(0,4);reg(1,4);reg(2,0x30);reg(3,0x3c);reg(4,7);reg(5,0x7c);reg(7,0);reg(10,0xff);reg(11,0);reg(12,0x81);reg(13,0x3f);reg(15,2);reg(16,1);reg(17,0);reg(18,0);
    vram(0);for(unsigned i=0;i<32768;i++)DATA=0;
    L(0xc00004)=0xc0000000;for(unsigned i=0;i<64;i++){if(i==1)DATA=0xeee;else if(i==17)DATA=0x0ce;else if(i==33)DATA=0x0ee;else DATA=0;}
    L(0xc00004)=0x40000010;DATA=0;DATA=0; /* VSRAM */
    vram(32);for(unsigned c=0;c<96;c++)for(unsigned y=0;y<8;y++){uint32_t v=0;for(unsigned x=0;x<8;x++)v=(v<<4)|((font[c][y]>>(7-x))&1);L(0xc00000)=v;}
    clear();screen();reg(1,0x44);S.prev=pad();
    for(;;){frame();uint8_t v=pad(),e=v&~S.prev;S.prev=v;if(e){input(e);screen();}}
}
