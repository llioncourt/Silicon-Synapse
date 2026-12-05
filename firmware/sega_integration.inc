/* Included inside sega_io.c, which upstream maps to noflash. */
#if defined(SYNAPSE_EXPERIMENTAL) && SYNAPSE_EXPERIMENTAL
#include "sdkconfig.h"
#include "sega_hook.h"
#if defined(CONFIG_PM_ENABLE) && CONFIG_PM_ENABLE
#error "Synapse timing requires fixed CPU frequency"
#endif
static sn_sega synapse_state;
static inline int sn_p1(uint32_t pins) {return !!(pins & BIT(P1_TH_PIN-32));}
static inline int sn_p2(uint32_t pins) {return !!(pins & BIT(P2_TH_PIN-32));}
static inline uint32_t sn_now(void) {
    return sn_sega_time(&synapse_state,xthal_get_ccount(),CONFIG_ESP32_DEFAULT_CPU_FREQ_MHZ);
}
#define SN_INIT() uint32_t sn_poll_start=0; do { \
    uint32_t pins=GPIO.in1.val; \
    sn_sega_init(&synapse_state, \
      (dev_type[0]==DEV_GENESIS_3BTNS || dev_type[0]==DEV_GENESIS_6BTNS) && \
      (dev_type[1]==DEV_GENESIS_3BTNS || dev_type[1]==DEV_GENESIS_6BTNS), \
      sn_p1(pins),sn_p2(pins),xthal_get_ccount()); \
} while(0)
#define SN_SAMPLE() do { \
    cur_in=GPIO.in1.val; \
    if(synapse_state.link.enabled && sn_sega_observe(&synapse_state,sn_p1(cur_in),sn_p2(cur_in),sn_now())) \
        goto synapse_session; \
} while(0)
#define SN_RESET_SAMPLE() do {SN_SAMPLE();prev_in=cur_in;sn_poll_start=synapse_state.us;} while(0)
#define SN_POLL_EXPIRED() (++timeout > POLL_TIMEOUT || (synapse_state.link.enabled && synapse_state.us-sn_poll_start>=100u))
/* P1 only. Use the existing pad maps and mask only this port's output bits. */
static inline void sn_restore_p1(int high) {
    unsigned i=high?0:1;
    uint32_t v=(map1[i]|map1_mask[i]) & P1_OUT0_MASK;
    GPIO.out_w1tc=P1_OUT0_MASK & ~v;
    GPIO.out_w1ts=v;
}
static void sn_session(void) {
    sn_restore_p1(1);
    for(;;) {
        uint32_t pins=GPIO.in1.val;
        md_result r=sn_sega_step(&synapse_state,sn_p1(pins),sn_p2(pins),sn_now());
        if(r.action==MD_PAD) {sn_restore_p1(sn_p1(pins));return;}
        if(r.action==MD_NIBBLE) tx_nibble(0,r.nibble);
    }
}
#else
#define SN_INIT() do {} while(0)
#define SN_SAMPLE() do {cur_in=GPIO.in1.val;} while(0)
#define SN_RESET_SAMPLE() do {SN_SAMPLE();prev_in=cur_in;} while(0)
#define SN_POLL_EXPIRED() (++timeout > POLL_TIMEOUT)
#endif
