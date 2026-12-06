#include "transport/md_link.h"
static md_link m; static int status, count, enabled;
static uint8_t motor(void *ctx,uint8_t w,uint8_t s,uint16_t ms) { (void)ctx; if(w!=64||s!=200||ms!=500)return SN_BAD_ARG; count++; return status; }
static sn_backend b;
void init(int en,int result) { enabled=en; status=result; count=0; md_init(&m,en,1,0); b=(sn_backend){0,0,motor,SN_CAP_RUMBLE}; if(result==SN_UNSUPPORTED)b.caps=0; }
int edge(int high,unsigned us) { md_result r=md_edge(&m,high,us); md_service(&m,&b,us);return r.action==MD_NIBBLE?r.nibble:-1; }
int requests(void) { return count; }
