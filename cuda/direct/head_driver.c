#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <dlfcn.h>

typedef uint64_t Ptr;
typedef void *Handle;
static void *library;
static Handle context,mod,forward,dx,dw;
static Ptr gx,gw,gz,gd,gdx,gdw;
static int (*init)(unsigned);
static int (*getdev)(int*,int);
static int (*ctxnew)(Handle*,unsigned,int);
static int (*ctxdone)(Handle);
static int (*loadmod)(Handle*,const char*);
static int (*unloadmod)(Handle);
static int (*getfn)(Handle*,Handle,const char*);
static int (*alloc)(Ptr*,size_t);
static int (*release)(Ptr);
static int (*htod)(Ptr,const void*,size_t);
static int (*dtoh)(void*,Ptr,size_t);
static int (*launch)(Handle,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,unsigned,Handle,void**,void**);
enum {X=32,W=1024,Z=2048};
#define TRY(c) do { int v=(c); if (v) return v; } while (0)
#define CLEAN(c) do { int v=(c); if (!rc && v) rc=v; } while (0)
int rattle_head_stop(void) {
    int rc=0;
    if (context) {
        Ptr list[]={gx,gw,gz,gd,gdx,gdw};
        for (size_t i=0;i<sizeof(list)/sizeof(*list);i++) if(list[i]) CLEAN(release(list[i]));
        if(mod) CLEAN(unloadmod(mod));
        CLEAN(ctxdone(context));
    }
    context=mod=forward=dx=dw=NULL;gx=gw=gz=gd=gdx=gdw=0;
    if(library){dlclose(library);library=NULL;}
    return rc;
}
static int setup(const char *path) {
    library=dlopen("libcuda.so.1",RTLD_NOW|RTLD_LOCAL);
    if(!library){fprintf(stderr,"CUDA driver missing: %s\n",dlerror());return -11;}
#define BIND(f,n) do { *(void**)(&f)=dlsym(library,n);if(!f){fprintf(stderr,"missing CUDA Driver symbol: %s\n",n);return -12;} } while(0)
    BIND(init,"cuInit");BIND(getdev,"cuDeviceGet");BIND(ctxnew,"cuCtxCreate_v2"); BIND(ctxdone,"cuCtxDestroy_v2");
    BIND(loadmod,"cuModuleLoad");BIND(unloadmod,"cuModuleUnload");BIND(getfn,"cuModuleGetFunction");
    BIND(alloc,"cuMemAlloc_v2");BIND(release,"cuMemFree_v2");BIND(htod,"cuMemcpyHtoD_v2");BIND(dtoh,"cuMemcpyDtoH_v2");BIND(launch,"cuLaunchKernel");
#undef BIND
    int device=-1;
    TRY(init(0)); TRY(getdev(&device,0)); TRY(ctxnew(&context,0,device));
    TRY(loadmod(&mod,path));
    TRY(getfn(&forward,mod,"affine_fwd"));
    TRY(getfn(&dx,mod,"affine_dx"));
    TRY(getfn(&dw,mod,"affine_dw"));
    TRY(alloc(&gx,X*sizeof(double))); TRY(alloc(&gw,W*sizeof(double))); TRY(alloc(&gz,Z*sizeof(double)));
    TRY(alloc(&gd,Z*sizeof(double))); TRY(alloc(&gdx,X*sizeof(double))); TRY(alloc(&gdw,W*sizeof(double)));
    return 0;
}
int rattle_head_start(void) {
    const char *path=getenv("RATTLE_HEAD_CUBIN");
    if(!path || path[0]!='/'){fprintf(stderr,"RATTLE_HEAD_CUBIN must be an absolute binary path\n");return -10;}
    const int rc=setup(path);if(rc)rattle_head_stop();return rc;
}
static double hexp(double x){
    double s=x/16.,y=1.,k=1.;
    for(int i=1;i<21;i++){k*=s/(double)i;y+=k;}
    for(int i=0;i<4;i++)y*=y;
    return y;
}
static double hln(double x){
    double shift=0.;
    while(x>2.){x*=.5;shift+=.6931471805599453;}
    double z=(x-1.)/(x+1.),p=z,s=0.;
    for(int j=0;j<16;j++){s+=p/(double)(2*j+1);p*=z*z;}
    return shift+2.*s;
}
static void cpu_ce(const double *z,const uint8_t *y,double *d,double*loss,uint64_t*hits){
    *loss=0.;*hits=0;
    for(int t=0;t<8;t++){
        int top=0;double den=0.;const double *row=z+256*t;double *g=d+256*t;
        for(int j=1;j<256;j++)if(row[j]>row[top])top=j;
        for(int j=0;j<256;j++){g[j]=hexp(row[j]-row[top]);den+=g[j];}
        *hits+=top==y[t];
        *loss+=hln(den)-(row[y[t]]-row[top]);
        const double inv=1./den;
        for(int j=0;j<256;j++)g[j]=(g[j]*inv-(j==y[t]?1.:0.))*.125;
    }
    *loss*=.125;
}
static int run(Handle f,Ptr a,Ptr b,Ptr c,unsigned n){
    void *args[]={&a,&b,&c};
    return launch(f,(n+127)/128,1,1,128,1,1,0,NULL,args,NULL);
}
int rattle_head_step(const double*x,const double*w,const uint8_t*y,double*hx,double*hw,double*loss,uint64_t*hits) {
    if(!mod)return -13;
    double logits[Z],adjoint[Z];
    TRY(htod(gx,x,X*sizeof(double))); TRY(htod(gw,w,W*sizeof(double)));
    TRY(run(forward,gx,gw,gz,Z)); TRY(dtoh(logits,gz,sizeof(logits)));
    cpu_ce(logits,y,adjoint,loss,hits);
    TRY(htod(gd,adjoint,sizeof(adjoint)));
    TRY(run(dx,gd,gw,gdx,X)); TRY(run(dw,gx,gd,gdw,W));
    TRY(dtoh(hx,gdx,X*sizeof(double))); TRY(dtoh(hw,gdw,W*sizeof(double)));
    return 0;
}
