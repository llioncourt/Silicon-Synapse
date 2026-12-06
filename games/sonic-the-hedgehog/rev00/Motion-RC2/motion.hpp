#pragma once
#include <cstdint>
#include <cmath>
#include <algorithm>
namespace sf_synapse {
// Reserved invalid sample: 0x80. Signed values -127..127.
inline constexpr int motion_invalid = -128;
inline uint8_t motion_crc(uint8_t v) {
  uint8_t c = uint8_t(0xa7 ^ v);
  for(unsigned i=0;i<8;i++) c = uint8_t((c<<1)^((c&128)?7:0));
  return c;
}
struct MotionSample { uint32_t tick; double gz, ax, ay, az; };
struct TiltFilter {
  bool initialized=false, gravityReference=false;
  uint32_t tick=0;
  double angle=0, reference=0;
  static double wrap(double d) { return std::remainder(d,360.0); }
  int accept(const MotionSample& s) {
    if(!std::isfinite(s.gz)||!std::isfinite(s.ax)||!std::isfinite(s.ay)||!std::isfinite(s.az)) return motion_invalid;
    double norm=std::sqrt(s.ax*s.ax+s.ay*s.ay+s.az*s.az);
    double projection=std::hypot(s.ax,s.ay);
    bool gravity=norm>=0.82&&norm<=1.18&&projection>=0.32;
    double measured=std::atan2(s.ay,s.ax)*57.29577951308232;
    if(!initialized) {
      if(std::abs(s.gz)>15 || norm<0.82 || norm>1.18) return motion_invalid;
      initialized=true; tick=s.tick; angle=0; gravityReference=gravity; reference=measured;
    } else if(s.tick!=tick) {
      uint32_t dt=s.tick-tick; tick=s.tick;
      if(dt>200) { initialized=false; gravityReference=false; return motion_invalid; }
      angle=wrap(angle+std::clamp(s.gz,-125.0,125.0)*double(dt)/1000.0);
      if(gravity) {
        if(!gravityReference) { reference=wrap(measured-angle); gravityReference=true; }
        // Small complementary correction, with timestamp-derived gain.
        double gain=1.0-std::exp(-double(dt)/350.0);
        angle=wrap(angle+gain*wrap(measured-reference-angle));
      }
    }
    double control=std::clamp(angle,-45.0,45.0);
    // 2-degree deadzone, continuous response outside it.
    if(std::abs(control)<=2) return 0;
    return int(std::lround(std::copysign((std::abs(control)-2.0)*127.0/43.0,control)));
  }
};
// Fast read-only subprotocol. Runs only while the v1 link is in LEGACY.
// Two non-pad low pulse widths, then six low-nibble clocks. A failed
// handshake returns the ordinary controller, never a fabricated sample.
struct MotionLink {
  enum Phase { Idle, Key1, Gap, Key2, Reply } phase=Idle;
  bool armed=false, high=true;
  uint32_t last=0;
  unsigned pos=0;
  int nibble=-1;
  uint8_t packet[6]{};
  void reset() { *this=MotionLink{}; }
  static bool range(uint32_t n,unsigned lo,unsigned hi){return n>=lo&&n<=hi;}
  template<class Provider>
  int update(bool level,uint32_t now,bool allowed,Provider provider) {
    if(!allowed){reset();return -1;}
    if(!armed){armed=true;high=level;last=now;return -1;}
    uint32_t dt=now-last;
    if(phase!=Idle&&dt>500){phase=Idle;nibble=-1;pos=0;}
    if(level==high)return !high&&phase==Reply?nibble:-1;
    high=level;last=now;nibble=-1;
    switch(phase){
      case Idle: if(!high&&dt>=250)phase=Key1;break;
      case Key1: phase=high&&range(dt,135,180)?Gap:Idle;break;
      case Gap: phase=!high&&range(dt,25,80)?Key2:Idle;break;
      case Key2:
        if(high&&range(dt,220,270)){
          int sample=provider(); if(sample< -127||sample>127)sample=motion_invalid;
          uint8_t v=uint8_t(sample),c=motion_crc(v);
          packet[0]=0xd;packet[1]=6;packet[2]=v&15;packet[3]=v>>4;packet[4]=c&15;packet[5]=c>>4;
          pos=0;phase=Reply;
        }else phase=Idle;
        break;
      case Reply:
        if(!high){if(range(dt,20,95))nibble=packet[pos];else phase=Idle;}
        else if(!range(dt,35,120)||++pos==6){phase=Idle;pos=0;}
        break;
    }
    return nibble;
  }
};
// OS boundary: no SDK headers inside the emulator core.
bool motion_enabled();
int motion_sample();
}
