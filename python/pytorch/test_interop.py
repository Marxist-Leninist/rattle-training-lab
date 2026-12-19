import argparse, json, tempfile, sys
from pathlib import Path
import torch
from rattle_head import HeadBackend, RattleHeadLoss

p=argparse.ArgumentParser()
p.add_argument("library",type=Path)
p.add_argument("--cuda-library",type=Path)
a=p.parse_args()
torch.set_num_threads(1)
torch.manual_seed(11)

def must_fail(f,typ,text):
    try:f()
    except typ as e:
        assert text in str(e),str(e)
    else:raise AssertionError("expected exception")

def create(device):
    h=(torch.randn(8,4,device=device,dtype=torch.float64)*0.18).requires_grad_()
    w=(torch.randn(4,256,device=device,dtype=torch.float64)*0.13).requires_grad_()
    y=torch.tensor([0,1,29,91,127,201,254,255],device=device,dtype=torch.long)
    return h,w,y

def compare(backend,device):
    h,w,y=create(device); crit=RattleHeadLoss(backend)
    loss=crit(h,w,y); ref=torch.nn.functional.cross_entropy(h@w,y)
    # A non-unit upstream derivative verifies the saved first-order adjoint's VJP scaling.
    gh,gw=torch.autograd.grad(loss*2.75,(h,w))
    rh,rw=torch.autograd.grad(ref*2.75,(h,w))
    diffs=[float((loss.detach()-ref.detach()).abs()),float((gh-rh).abs().max()),float((gw-rw).abs().max())]
    assert max(diffs)<1e-11,diffs
    assert loss.device == h.device and gh.device==h.device and gw.device==h.device
    assert torch.equal(crit(h,w,y.to(torch.uint8)),loss)
    assert backend.evaluate(h,w,y)[1] == int(((h@w).argmax(dim=1)==y).sum())
    return diffs

with HeadBackend(str(a.library)) as b, HeadBackend(str(a.library)) as sibling:
    d=compare(b,'cpu')
    h,w,y=create('cpu');crit=RattleHeadLoss(b)
    assert torch.autograd.gradcheck(crit,(h,w,y),eps=1e-6,atol=1e-6,rtol=1e-4)
    # Genuine optimizer interoperability: update a torch.nn.Parameter and decrease loss.
    weight=torch.nn.Parameter(w.detach().clone())
    opt=torch.optim.SGD([weight],lr=0.4)
    before=float(crit(h.detach(),weight,y).detach())
    for _ in range(6):
        opt.zero_grad(set_to_none=True)
        crit(h.detach(),weight,y).backward()
        opt.step()
    after=float(crit(h.detach(),weight,y).detach())
    assert after<before
    must_fail(lambda:crit(h.float(),w,y),TypeError,'float64')
    must_fail(lambda:crit(h[:7],w,y),ValueError,'shape')
    must_fail(lambda:crit(h.T.contiguous().T,w,y),ValueError,'contiguous')
    must_fail(lambda:crit(h,w,y-1),ValueError,'[0, 255]')
    must_fail(lambda:crit(h,w,y+1),ValueError,'[0, 255]')
    must_fail(lambda:crit(h,w,y.to(torch.int32)),TypeError,'torch.long')
    must_fail(lambda:crit(h,w,y.to('meta')),ValueError,'same device')
    must_fail(lambda:crit(h.to('meta'),w.to('meta'),y.to('meta')),ValueError,'unsupported input device')
    must_fail(lambda:crit(h*float('nan'),w,y),ValueError,'non-finite')
    must_fail(lambda:crit(h*10000,w,y),ValueError,'logit bound')
    # Reference-counted shared library: closing one adapter leaves another alive.
    b.close()
    must_fail(lambda:crit(h,w,y),RuntimeError,'closed')
    compare(sibling,'cpu')
    with torch.no_grad(): z=RattleHeadLoss(sibling)(h,w,y)
    assert z.shape==torch.Size([]) and not z.requires_grad

cuda={"torch_cuda_available":torch.cuda.is_available(),"tested":False}
if a.cuda_library:
    if not cuda["torch_cuda_available"]:raise SystemExit("CUDA tests requested, but torch.cuda.is_available() is false")
    with HeadBackend(str(a.cuda_library),kind='cuda') as plain:
        must_fail(lambda:RattleHeadLoss(plain)(*create('cuda:0')),ValueError,"allow_cuda_staging=True")
    with HeadBackend(str(a.cuda_library),kind='cuda',allow_cuda_staging=True) as full:
        cuda.update(tested=True,name=torch.cuda.get_device_name(0),max_abs_differences=compare(full,'cuda:0'))
print(json.dumps({"torch_version":torch.__version__,"CPU_loss_and_scaled_grad_max_abs":d,"gradcheck_passed":True,
        "SGD_6_steps_loss_before":before,"SGD_6_steps_loss_after":after,"negative_cases_passed":11,
        "device_policy":cuda},indent=2))
