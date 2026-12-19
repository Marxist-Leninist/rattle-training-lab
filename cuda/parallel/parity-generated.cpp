#include <assert.h>
#include <stdio.h>
#include <stdint.h>
#include <string.h>
#define HD
#define __device__
#define __forceinline__ inline
#include "head.h"
#include "translated_stages.inc"
static double sample(uint64_t &x){
 x=x*6364136223846793005ull+1442695040888963407ull;
 return (double(x>>32)/4294967296.0-.5)*2.;
}
int main(){
 uint64_t seed=39219,cells=0;double sum=0.;
 for(int n=0;n<128;n++){
  double h[HS],w[WS];uint8_t y[CT];
  double scale=(n%9)/2.0;
  for(double &v:h)v=sample(seed)*scale;
  for(double &v:w)v=sample(seed)*scale*.25;
  for(uint8_t &v:y)v=static_cast<uint8_t>(sample(seed)*127.+128.);
  double h0[HS],w0[WS],l0;uint64_t hit0;
  head_ref(h,w,y,h0,w0,&l0,&hit0);
  double l[CT*VOCAB],e[CT*VOCAB],inv[CT],loss[CT],hit[CT];size_t top[CT];
  for(size_t j=0;j<CT*VOCAB;j++)_rt_logit(j,h,w,l);
  for(size_t t=0;t<CT;t++)_rt_row_peak(t,l,top);
  for(size_t j=0;j<CT*VOCAB;j++)_rt_row_exp(j,l,top,e);
  for(size_t t=0;t<CT;t++)_rt_row_norm(t,l,e,top,y,inv,loss,hit);
  double h1[HS],w1[WS],s1[2];
  for(size_t j=0;j<WS;j++)_rt_g_weight(j,h,y,e,inv,w1);
  for(size_t j=0;j<HS;j++)_rt_g_hidden(j,w,y,e,inv,h1);
  _rt_stats(loss,hit,s1);
  assert(memcmp(h0,h1,sizeof h0)==0 && memcmp(w0,w1,sizeof w0)==0 && memcmp(&l0,s1,sizeof(double))==0 && hit0==s1[1]);
  cells+=HS+WS+2;sum+=s1[0];
 }
 uint64_t bits;memcpy(&bits,&sum,sizeof bits);
 printf("generated stage math compiled as host C++ versus original C reference, bit-parity cases=128 cells=%llu loss_checksum_bits=%llu\n",(unsigned long long)cells,(unsigned long long)bits);
}
