"""Independent exact integer/rational cross-check for the native demonstration."""
from fractions import Fraction
from pathlib import Path
import re
import subprocess,sys

root=Path(__file__).parent.resolve();pick=root/'fixtures';bin=Path(sys.argv[1]).resolve()
def read(name):return [tuple(map(int,l.split())) for l in (pick/name).read_text().splitlines()]
def fitter(prefix):
    cmd=[str(bin),'fit',str(pick/(prefix+'.train.tsv')),str(pick/(prefix+'.holdout.tsv')),'6']
    out=subprocess.check_output(cmd,text=True)
    d=int(re.search(r'degree=(\d+)',out)[1])
    a=read(prefix+'.train.tsv')[:d+1]
    for x,y in read(prefix+'.holdout.tsv'):
        val=0
        for i,(xi,yi) in enumerate(a):
            prod=Fraction(1)
            for j,(xj,yj) in enumerate(a):
                if i!=j:prod*=Fraction(x-xj,xi-xj)
            val+=yi*prod
        assert val==y
for prefix in ('square','gap13','stride2'):fitter(prefix)
for a,b,y,n in ((1,15,4,10000),(2,3,2,110),(-3,-4,20,50),(0,7,4,10)):
    z=y
    for k in range(n): z=a*z+b
    out=subprocess.check_output([str(bin),'affine',str(a),str(b),str(y),str(n)],text=True)
    expected=int(re.search(r'last_value=(-?\d+)',out)[1])
    assert z==expected
print('Cross-check: rational Lagrange oracle for 13 heldouts and arbitrary-integer recurrence oracle for 4 endpoint cases passed.')
