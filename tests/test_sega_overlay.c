/* Compile and exercise the actual inclusion file with fake GPIO registers.
 * Does not emulate GPIO hardware, BlueRetro, or ESP32 execution. */
#include <stdint.h>
#include <assert.h>
#include <stdio.h>
#define SYNAPSE_EXPERIMENTAL 1
#define BIT(n) (UINT32_C(1)<<(n))
#define P1_TH_PIN 35
#define P2_TH_PIN 36
#define P1_OUT0_MASK (BIT(27)|BIT(26)|BIT(23)|BIT(18)|BIT(5)|BIT(3))
#define POLL_TIMEOUT 512
#define DEV_GENESIS_3BTNS 1
#define DEV_GENESIS_6BTNS 2
static struct {struct {uint32_t val;} in1; uint32_t out_w1tc,out_w1ts;} GPIO;
static uint8_t dev_type[2]={1,2};
static uint32_t map1[6]={P1_OUT0_MASK, BIT(5),0},map1_mask[6];
static uint32_t cycles;
static uint32_t xthal_get_ccount(void){cycles+=240;return cycles;}
static unsigned nibble_calls;
static void tx_nibble(unsigned port,uint8_t n){assert(port==0&&n<16);nibble_calls++;}
#include "../firmware/sega_integration.inc"
static int probe(void) {
    uint32_t cur_in,prev_in,timeout=0;
    SN_INIT(); SN_RESET_SAMPLE(); assert(prev_in==cur_in);
    assert(!SN_POLL_EXPIRED());
    return synapse_state.link.enabled;
synapse_session:
    return -1;
}
int main(void){
    GPIO.in1.val=BIT(3)|BIT(4);assert(probe()==1);
    dev_type[1]=99;assert(probe()==0);dev_type[1]=2;assert(probe()==1);
    sn_restore_p1(0);assert(GPIO.out_w1ts==BIT(5));assert(GPIO.out_w1tc==(P1_OUT0_MASK&~BIT(5)));
    synapse_state.link.phase=MD_ACK;synapse_state.begun=synapse_state.us;synapse_state.link.last=synapse_state.us;
    sn_session();assert(synapse_state.link.phase==MD_LEGACY);assert(GPIO.out_w1ts==P1_OUT0_MASK&&GPIO.out_w1tc==0);assert(!nibble_calls);
    puts("PASS: actual overlay compiled with host GPIO stubs; device gate, masked restore, timeout");return 0;
}
