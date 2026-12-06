#include "bridge.hpp"
using namespace sf_synapse;
static Bridge bridge;
static TiltFilter filter;
static int value=0,enabled=1,rumble_requests=0,packet_clock=0,fault=0;
static uint8_t rumble(void*,uint8_t,uint8_t,uint16_t){++rumble_requests;return SN_OK;}
static sn_backend backend={nullptr,nullptr,rumble,SN_CAP_RUMBLE};
namespace sf_synapse {
bool motion_enabled(){return enabled;}
int motion_sample(){return value;}
}
extern "C" {
void init(int en,int status){enabled=en;fault=status;bridge.reset();rumble_requests=0;packet_clock=0;bridge.update(true,true,0,backend);}
void set_sample(int v){value=v;}
int edge(int high,unsigned now){int n=bridge.update(true,high,now,backend);if(!high&&n>=0&&bridge.motion.phase==MotionLink::Reply){if(++packet_clock==5&&fault==1)n^=1;}return n;}
int requests(){return rumble_requests;}
int sample_crc(int v){return motion_crc(uint8_t(v));}
void reset_filter(){filter=TiltFilter{};}
int filter_step(unsigned t,double gz,double ax,double ay,double az){return filter.accept({t,gz,ax,ay,az});}
}
