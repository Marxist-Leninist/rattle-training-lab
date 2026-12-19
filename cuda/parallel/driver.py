"""Fixed-size differential check of the same exported C ABI, plus sync timings."""
import argparse,ctypes as C,hashlib,json,statistics,time,struct
ap=argparse.ArgumentParser();ap.add_argument('reference');ap.add_argument('candidate');ap.add_argument('--calls',type=int,default=128)
z=ap.parse_args()
p=C.POINTER(C.c_double); pb=C.POINTER(C.c_uint8); cnt=C.POINTER(C.c_uint64)
class Backend:
 def __init__(self,path):
  self.dll=C.CDLL(path);self.fn=self.dll.rattle_head_step
  self.fn.argtypes=[p,p,pb,p,p,p,cnt];self.fn.restype=C.c_int
  assert self.dll.rattle_head_start()==0,path
  self.h=(C.c_double*32)();self.w=(C.c_double*1024)();self.y=(C.c_uint8*8)()
  self.dh=(C.c_double*32)();self.dw=(C.c_double*1024)()
  self.out=C.c_double();self.hits=C.c_uint64()
 def call(self):
  rc=self.fn(self.h,self.w,self.y,self.dh,self.dw,C.byref(self.out),C.byref(self.hits))
  assert rc==0,rc
 def result(self):return bytes(self.dh)+bytes(self.dw)+struct.pack('<dQ',self.out.value,self.hits.value)
 def close(self):assert self.dll.rattle_head_stop()==0
a=Backend(z.reference);b=Backend(z.candidate);seed=39219;times=[];r=hashlib.sha256();loss=0
def rand():
 global seed
 seed=(seed*6364136223846793005+1442695040888963407)&((1<<64)-1)
 return ((seed>>32)/4294967296.-.5)*2.
for n in range(128):
 scale=(n%9)/2.
 h=[rand()*scale for _ in range(32)];w=[rand()*scale*.25 for _ in range(1024)]; y=[int(rand()*127+128) for _ in range(8)]
 for k in (a,b):k.h[:]=h;k.w[:]=w;k.y[:]=y;k.call()
 actual=b.result();expected=a.result()
 assert actual==expected,(n,max(abs(x-y) for x,y in zip(struct.unpack('<1057dQ',actual)[:-1],struct.unpack('<1057dQ',expected)[:-1])))
 loss+=b.out.value;r.update(actual)
for n in range(z.calls):
 t=time.perf_counter_ns();b.call();times.append(time.perf_counter_ns()-t)
a.close();b.close()
print(json.dumps({'parity_cases':128,'cells':128*1058,'float_bitwise_exact':True,'loss_checksum_bits':struct.unpack('<Q',struct.pack('<d',loss))[0],'output_sha256':r.hexdigest(),'sync_backend_calls':z.calls,'wall_median_us':statistics.median(times)/1000.,'wall_min_us':min(times)/1000.,'wall_max_us':max(times)/1000.},indent=2))
