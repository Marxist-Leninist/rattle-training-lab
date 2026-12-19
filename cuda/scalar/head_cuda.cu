#include <cuda_runtime.h>
#define HD __device__
#include "head.h"
#ifdef RATTLE_TRANSLATED_HEAD
#include "translated.inc"
#endif
// Intentionally scalar as a correctness-first baseline. No host fallback.
struct Input {double h[HS],w[WS];uint8_t y[CT];};
struct Output {double dh[HS],dw[WS],loss;uint64_t hits;};
static Input *di=nullptr;
static Output *dout=nullptr;
__global__ void head_kernel(const Input *p,Output *q){
#ifdef RATTLE_TRANSLATED_HEAD
    double stat[2];
    _rt_output_head(p->h,p->w,p->y,q->dh,q->dw,stat);
    q->loss=stat[0]; q->hits=static_cast<uint64_t>(stat[1]);
#else
    head_ref(p->h,p->w,p->y,q->dh,q->dw,&q->loss,&q->hits);
#endif
}
extern "C" int rattle_head_stop(void){
    cudaError_t a=cudaSuccess,b=cudaSuccess;
    if(di){a=cudaFree(di);di=nullptr;}
    if(dout){b=cudaFree(dout);dout=nullptr;}
    return int(a!=cudaSuccess?a:b);
}
extern "C" int rattle_head_start(void){
    if(di&&dout)return 0;
    cudaError_t e=cudaMalloc(&di,sizeof(Input));
    if(e==cudaSuccess)e=cudaMalloc(&dout,sizeof(Output));
    if(e!=cudaSuccess)rattle_head_stop();
    return int(e);
}
extern "C" int rattle_head_step(const double*h,const double*w,const uint8_t*y,double*dh,double*dw,double*l,uint64_t*c){
    if(!di||!dout) return int(cudaErrorNotReady);
    Input p{}; Output q{};
    for(int i=0;i<HS;i++)p.h[i]=h[i];
    for(int i=0;i<WS;i++)p.w[i]=w[i];
    for(int i=0;i<CT;i++)p.y[i]=y[i];
    cudaError_t e=cudaMemcpy(di,&p,sizeof(p),cudaMemcpyHostToDevice);
    if(e!=cudaSuccess)return int(e);
    head_kernel<<<1,1>>>(di,dout);
    e=cudaGetLastError();
    if(e!=cudaSuccess)return int(e);
    e=cudaMemcpy(&q,dout,sizeof(q),cudaMemcpyDeviceToHost);
    if(e!=cudaSuccess)return int(e);
    for(int i=0;i<HS;i++)dh[i]=q.dh[i];
    for(int i=0;i<WS;i++)dw[i]=q.dw[i];
    *l=q.loss;*c=q.hits;
    return 0;
}
