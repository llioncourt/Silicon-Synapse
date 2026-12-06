#include "transport/md_link.h"
static md_link m; static sn_backend b;
static int status, count, fail_at; static unsigned now;
static struct { unsigned w,s,ms,seq,time; } records[100];
static uint8_t motor(void *ctx,uint8_t w,uint8_t s,uint16_t ms) {
  (void)ctx;
  if(count>=100) return SN_IO;
  records[count].w=w; records[count].s=s; records[count].ms=ms;records[count].seq=m.request.seq;records[count].time=now;
  count++;
  return count==fail_at?status:SN_OK;
}
void init(int en,int result) {status=result;fail_at=1;count=0;md_init(&m,en,1,0);b=(sn_backend){0,0,motor,SN_CAP_RUMBLE};if(result==SN_UNSUPPORTED)b.caps=0;}
void set_fail_at(int n) {fail_at=n;}
int edge(int high,unsigned us) {now=us;md_result r=md_edge(&m,high,us);md_service(&m,&b,us);return r.action==MD_NIBBLE?r.nibble:-1;}
int requests(void) {return count;}
unsigned value(int i,int j) { if(i<0||i>=count)return 0xffffffff;switch(j){case 0:return records[i].w;case 1:return records[i].s;case 2:return records[i].ms;case 3:return records[i].seq;case 4:return records[i].time;default:return 0xffffffff;} }
