// CPU C ABI shim: schedule arithmetic generated from stages.rt, no GPU required.
#define HD
#define __device__
#define __forceinline__ inline
#include "head.h"
#include "translated_stages.inc"

extern "C" int rattle_head_start(){return 0;}
extern "C" int rattle_head_stop(){return 0;}
extern "C" int rattle_head_step(const double*h,const double*w,const uint8_t*y,double*dh,double*dw,double*loss,uint64_t*hits){
 if(!h||!w||!y||!dh||!dw||!loss||!hits) return 1;
 double l[CT*VOCAB],e[CT*VOCAB],inv[CT],losses[CT],ok[CT],stats[2];
 size_t top[CT];
 for(size_t j=0;j<CT*VOCAB;j++)_rt_logit(j,h,w,l);
 for(size_t t=0;t<CT;t++)_rt_row_peak(t,l,top);
 for(size_t j=0;j<CT*VOCAB;j++)_rt_row_exp(j,l,top,e);
 for(size_t t=0;t<CT;t++)_rt_row_norm(t,l,e,top,y,inv,losses,ok);
 for(size_t j=0;j<WS;j++)_rt_g_weight(j,h,y,e,inv,dw);
 for(size_t j=0;j<HS;j++)_rt_g_hidden(j,w,y,e,inv,dh);
 _rt_stats(losses,ok,stats);*loss=stats[0];*hits=static_cast<uint64_t>(stats[1]);
 return 0;
}
