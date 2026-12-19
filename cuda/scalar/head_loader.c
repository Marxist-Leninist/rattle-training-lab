#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
static void *lib;
typedef int (*simple_fn)(void);
typedef int (*step_fn)(const double*,const double*,const uint8_t*,double*,double*,double*,uint64_t*);
static simple_fn stop_fn;
static step_fn step;
int rattle_head_start(void){
    const char *path=getenv("RATTLE_HEAD_LIB");
    if(!path||path[0]!='/'){fprintf(stderr,"RATTLE_HEAD_LIB must be an absolute path\n");return -100;}
    lib=dlopen(path,RTLD_NOW|RTLD_LOCAL);
    if(!lib){fprintf(stderr,"head backend load failed: %s\n",dlerror());return -101;}
    simple_fn start=(simple_fn)dlsym(lib,"rattle_head_start");
    stop_fn=(simple_fn)dlsym(lib,"rattle_head_stop");
    step=(step_fn)dlsym(lib,"rattle_head_step");
    if(!start||!stop_fn||!step){dlclose(lib);lib=NULL;stop_fn=NULL;step=NULL;return -102;}
    const int rc=start(); if(rc){dlclose(lib);lib=NULL;stop_fn=NULL;step=NULL;}
    return rc;
}
int rattle_head_step(const double*h,const double*w,const uint8_t*y,double*dh,double*dw,double*l,uint64_t*c){
    return step?step(h,w,y,dh,dw,l,c):-103;
}
int rattle_head_stop(void){
    if(!lib)return 0;
    int rc=stop_fn();dlclose(lib);lib=NULL;stop_fn=NULL;step=NULL;
    return rc;
}
