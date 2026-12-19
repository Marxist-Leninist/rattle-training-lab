#ifndef RATTLE_TRAIN_HEAD_H
#define RATTLE_TRAIN_HEAD_H
#include <stdint.h>
#ifdef __cplusplus
extern "C" {
#endif
// Fixed model ABI: 8×4 hidden, 4×256 weights, 8 targets, 4×256 and 8×4 grads.
int rattle_head_start(void);
int rattle_head_step(const double*, const double*, const uint8_t*, double*, double*, double*, uint64_t*);
int rattle_head_stop(void);
#ifdef __cplusplus
}
#endif
#define CT 8
#define WIDTH 4
#define VOCAB 256
#define HS (CT*WIDTH)
#define WS (WIDTH*VOCAB)
static HD double hexp(double x) {
    double s=x/16., y=1., k=1.;
    for (int i=1;i<21;i++){ k*=s/(double)i; y+=k; }
    for(int i=0;i<4;i++) y*=y;
    return y;
}
static HD double hln(double x) {
    double r=x, shift=0.;
    while(r>2.){r*=.5;shift+=.6931471805599453;}
    double z=(r-1.)/(r+1.), p=z, s=0.;
    for(int j=0;j<16;j++){s+=p/(double)(2*j+1);p*=z*z;}
    return shift+2.*s;
}
static HD void head_ref(const double *h, const double *w, const uint8_t *y, double *dh, double *dw, double *loss, uint64_t *hits) {
    *hits=0; *loss=0.;
    for(int i=0;i<HS;i++) dh[i]=0.;
    for(int i=0;i<WS;i++) dw[i]=0.;
    for(int t=0;t<CT;t++){
        double a[VOCAB],m[VOCAB],z=0.; int top=0;
        for(int j=0;j<VOCAB;j++){
            double s=0.;
            for(int i=0;i<WIDTH;i++) s+=h[t*WIDTH+i]*w[i*VOCAB+j];
            a[j]=s; if(s>a[top]) top=j;
        }
        if(top==y[t]) (*hits)++;
        for(int j=0;j<VOCAB;j++){m[j]=hexp(a[j]-a[top]);z+=m[j];}
        (*loss)+=hln(z)-(a[y[t]]-a[top]);
        const double inv=1./z;
        for(int j=0;j<VOCAB;j++){
            const double d=(m[j]*inv-(j==y[t]?1.:0.))*(1./CT);
            for(int i=0;i<WIDTH;i++){
                const int k=i*VOCAB+j;
                dw[k]+=d*h[t*WIDTH+i]; dh[t*WIDTH+i]+=d*w[k];
            }
        }
    }
    *loss/=CT;
}
#endif
