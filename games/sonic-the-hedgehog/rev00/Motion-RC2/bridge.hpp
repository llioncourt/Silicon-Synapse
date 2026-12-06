#pragma once
#include "transport/md_link.h"
#include "motion.hpp"

namespace sf_synapse {
struct Bridge {
  md_link link{};
  MotionLink motion;
  int nibble = -1;
  bool armed = false;
  void reset() { link = {}; nibble = -1; armed = false; motion.reset(); }
  int update(bool thOutput, bool high, uint32_t now, const sn_backend& backend) {
    if(!thOutput) { reset(); return -1; }
    if(!armed) { md_init(&link, 1, high, now); armed = true; if(motion_enabled()) motion.update(high, now, true, motion_sample); return -1; }
    if(md_tick(&link, now).action == MD_PAD) nibble = -1;
    if(high != bool(link.high)) {
      auto r = md_edge(&link, high, now);
      if(high || r.action == MD_PAD) nibble = -1;
      if(r.action == MD_NIBBLE) nibble = r.nibble;
      if(link.phase == MD_WAIT && !md_service(&link, &backend, now)) { md_abort(&link); nibble = -1; }
    }
    if(motion_enabled()) {
      int m = motion.update(high, now, link.phase == MD_LEGACY, motion_sample);
      if(m >= 0) return m;
    }
    return !high ? nibble : -1;
  }
};
}
