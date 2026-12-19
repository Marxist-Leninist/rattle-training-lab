"""Basic compiler acceptance and safety rejection checks; no GPU required."""
from pathlib import Path
from lower import lower,Bad
s=Path(__file__).with_name("head_affine.rt").read_text()
out,b=lower(s)
assert b=={"affine_fwd":[32,1024,2048],"affine_dx":[2048,1024,32],"affine_dw":[32,2048,1024]}
for a,z in [('z[lane]=s','z[lane+1]=s'),('j*256+lane%256','j*256+lane%257'),('0..2048','0..2049'),('x[(lane/256)*4+j]','z[(lane/256)*4+j]'),('lane/256','lane/0'),('x[(lane/256)*4+j]','x[(lane/256)*4294967295+j]')]:
 try:lower(s.replace(a,z,1))
 except Bad:pass
 else:raise AssertionError('unsafe case accepted: '+z)
assert out==Path(__file__).with_name("affine.ptx").read_text()
print("3 fixed-shape accepted kernels; all 6 negative compiler checks rejected")
