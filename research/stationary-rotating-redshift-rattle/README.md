# A redshift bound for stationary rotating backgrounds

Assume signature (-,+,+,+), c=1, and a fixed future-directed timelike Killing field K on every measured ray. No hypersurface-orthogonality assumption is imposed; rotation and frame dragging are permitted. Each vacuum geometric-optics photon follows an affine null geodesic; the model prescribes endpoints on specific emitter and receiver worldlines and caps their local speeds relative to the normalized Killing observers. Set N=sqrt(-K·K), U=K/N, and impose N_obs/N_emit ≤ A. This is a Killing norm, not necessarily the ADM lapse of a chosen slicing.

For a photon with tangent k, E=-K·k is positive and conserved, by the Killing equation. Locally write k=(E/N)(U+n), where n is a unit spatial direction in the rest frame of U. An actual endpoint velocity u=γ(U+v) measures ω=-u·k=(E/N)γ(1-v·n). Thus 1+z=ω_emit/ω_obs=(N_obs/N_emit) D_emit/D_obs, with D=γ(1-v·n). For |v|≤b<1, D lies between sqrt((1-b)/(1+b)) and its reciprocal, by Cauchy–Schwarz and monotonicity of these bounds with speed. Therefore

- Both endpoints may move: 1+z ≤ A(1+b)/(1-b).
- Either endpoint is Killing-stationary: 1+z ≤ A sqrt((1+b)/(1-b)).

Given a screened lower R, the minimum admissible cap is max(0,(R-A)/(R+A)) or max(0,(R²-A²)/(R²+A²)), respectively. For fixed b the corresponding minimum lapse cap is R(1-b)/(1+b) or R sqrt((1-b)/(1+b)). The inequalities alone are sharp as pointwise envelopes, e.g. for A=1 both collinear Doppler limits can be attained in Minkowski space, but they need not be attainable in an individual metric with its specified galaxy dynamics.

## Data and reproducibility

Original author data: https://github.com/PantheonPlusSH0ES/DataRelease
Raw input: https://raw.githubusercontent.com/PantheonPlusSH0ES/DataRelease/main/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/Pantheon%2BSH0ES.dat
SHA256 1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8.
Download under the name Pantheon+SH0ES.dat, verify hash, and run python flatten.py then ./catalog_probe pantheon.tsv. Data not redistributed. All 1,701 rows are included. Each row uses R=1+min(zHEL-k*errHEL, zCMB-k*errCMB), with k=0,2,5,10; zHEL is directly heliocentric and the CMB correction is a sensitivity comparison on the same spectra, not independent data. The pairwise minimum is a conservative screen relative to either of those two choices, not a confidence statement or full systematic model. No Hubble-flow-corrected redshifts are used. Duplicate light curves are not independent. The aggregate report includes the strongest publicly named row and exact rejection counts, not the full table.

At k=5 the strongest R=3.16 (Colfax); at k=10 it is still 3.06. For A=1 and k=5 the necessary speed cap is at least 27/52 (~0.519c) with both endpoints moving and 2808/3433 (~0.818c) with one Killing-stationary. For A=1.1 and b=.1, 366 rows exceed the two-endpoint cap, 688 exceed the one-stationary cap. These restrictions are conditional on the stipulated endpoints and geometric optics. If A or b is unbounded there is no such exclusion. No bound on vorticity, detection of topology, or general exclusion of closed timelike curves follows.

## Relation to known physics

[Perlick's original review, §§4.1, 4.5, eqs. 36 and 68](https://doi.org/10.12942/lrr-2004-9) gives the general frequency ratio, stationary redshift potential and accounts for endpoints not aligned with the symmetry. [Gödel 1949](https://doi.org/10.1103/RevModPhys.21.447) explicitly notes the zero-redshift prediction in his constant-norm comoving solution (A=1,b=0). We claim no novelty of the mathematical redshift relation; the conditional exclusion grid is the specific worked data exercise. Analytic physical derivation is distinct from the AnTT proof of the integer algebra and the native executable used for catalog screening. Compiler pinned 3237c1496bb7566637d2bacf51c67d8c984d4e56; local scripts refer to the configured isolated toolchain.
