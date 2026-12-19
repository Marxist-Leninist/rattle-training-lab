#include <cuda_runtime.h>
#define HD __device__
#include "head.h"
#include "translated_stages.inc"
// Only scheduling/FFI is written in CUDA. Output-head math is generated.
struct Input {double h[HS],w[WS];uint8_t y[CT];};
struct Output {double dh[HS],dw[WS],loss;uint64_t hits;};
static Input *di=nullptr;
static Output *dout=nullptr;
static Input *hi=nullptr;
static Output *hout=nullptr;
__global__ void head_kernel(const Input *p,Output *q){
    __shared__ double l[CT*VOCAB], e[CT*VOCAB], inv[CT], loss[CT], hit[CT];
    __shared__ size_t top[CT];
    __shared__ Input local;
    size_t a=threadIdx.x;
    for(size_t j=a;j<WS;j+=blockDim.x) local.w[j]=p->w[j];
    if(a<HS) local.h[a]=p->h[a];
    if(a<CT) local.y[a]=p->y[a];
    __syncthreads();
    for(size_t j=a;j<CT*VOCAB;j+=blockDim.x) _rt_logit(j,local.h,local.w,l);
    __syncthreads();
    if(a<CT) _rt_row_peak(a,l,top);
    __syncthreads();
    for(size_t j=a;j<CT*VOCAB;j+=blockDim.x) _rt_row_exp(j,l,top,e);
    __syncthreads();
    if(a<CT) _rt_row_norm(a,l,e,top,local.y,inv,loss,hit);
    __syncthreads();
    for(size_t j=a;j<WS;j+=blockDim.x) _rt_g_weight(j,local.h,local.y,e,inv,q->dw);
    if(a<HS) _rt_g_hidden(a,local.w,local.y,e,inv,q->dh);
    if(a==0){double s[2];_rt_stats(loss,hit,s);q->loss=s[0];q->hits=static_cast<uint64_t>(s[1]);}
}
extern "C" int rattle_head_stop(void){
    cudaError_t a=cudaSuccess,b=cudaSuccess;
    if(hi){a=cudaFreeHost(hi);hi=nullptr;di=nullptr;}
    if(hout){b=cudaFreeHost(hout);hout=nullptr;dout=nullptr;}
    return int(a!=cudaSuccess?a:b);
}
extern "C" int rattle_head_start(void){
    if(di&&dout) return 0;
    cudaError_t e=cudaSetDeviceFlags(cudaDeviceMapHost);
    if(e!=cudaSuccess) return int(e);
    e=cudaHostAlloc(&hi,sizeof(Input),cudaHostAllocMapped);
    if(e==cudaSuccess) e=cudaHostAlloc(&hout,sizeof(Output),cudaHostAllocMapped);
    if(e==cudaSuccess) e=cudaHostGetDevicePointer(&di,hi,0);
    if(e==cudaSuccess) e=cudaHostGetDevicePointer(&dout,hout,0);
    if(e!=cudaSuccess) rattle_head_stop();
    return int(e);
}
extern "C" int rattle_head_step(const double*h,const double*w,const uint8_t*y,double*dh,double*dw,double*l,uint64_t*c){
    if(!di||!dout) return int(cudaErrorNotReady);
    for(int i=0;i<HS;i++) hi->h[i]=h[i];
    for(int i=0;i<WS;i++) hi->w[i]=w[i];
    for(int i=0;i<CT;i++) hi->y[i]=y[i];
    head_kernel<<<1,256>>>(di,dout);
    cudaError_t e=cudaGetLastError();
    if(e==cudaSuccess) e=cudaStreamSynchronize(0);
    if(e!=cudaSuccess) return int(e);
    for(int i=0;i<HS;i++) dh[i]=hout->dh[i];
    for(int i=0;i<WS;i++) dw[i]=hout->dw[i];
    *l=hout->loss; *c=hout->hits;
    return 0;
}
