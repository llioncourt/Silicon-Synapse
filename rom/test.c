/* Host tests of pure ROM functions only. No mocked hardware response. */
#include <assert.h>
#include <stdio.h>
#include "diag.c"
int main(void){assert(crc((const uint8_t*)"123456789",9)==0x29b1);unsigned seen[128]={0};for(unsigned i=0;i<95;i++){assert((unsigned char)keys[i]>=32&&(unsigned char)keys[i]<=126);seen[(unsigned char)keys[i]]++;}for(unsigned i=32;i<127;i++)assert(seen[i]==1);uint32_t n=0xdeadbeef;for(unsigned i=0;i<100000;i++){n=n*1664525u+1013904223u;uint32_t d=(n>>7)|1u;assert(__udivsi3(n,d)==n/d);assert(__udivsi3(n,0xf0000001u)==n/0xf0000001u);}puts("PASS: CRC-16 vector, complete printable ASCII keyboard, 200000 division comparisons");}
