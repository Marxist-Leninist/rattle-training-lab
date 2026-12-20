from decimal import Decimal
from pathlib import Path
lines=Path('Pantheon+SH0ES.dat').read_text().splitlines()
header=lines[0].split()
keys='CID zHEL zHELERR zCMB zCMBERR zHD zHDERR'.split()
indices=[header.index(k) for k in keys]
def encode(s):
    d=Decimal(s)*10**9
    assert d==int(d)
    return str(int(d))
with open('pantheon.tsv','w') as out:
    print('\t'.join(keys),file=out)
    for line in lines[1:]:
        fields=line.split()
        if not fields: continue
        assert len(fields)==len(header)
        cid,*z=(fields[i] for i in indices)
        print(cid,*map(encode,z),sep='\t',file=out)
