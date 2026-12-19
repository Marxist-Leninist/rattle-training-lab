#define HD
#include "head.h"
int rattle_head_start(void){return 0;}
int rattle_head_stop(void){return 0;}
int rattle_head_step(const double*h,const double*w,const uint8_t*y,double*dh,double*dw,double*l,uint64_t*c){
    head_ref(h,w,y,dh,dw,l,c);
    return 0;
}
