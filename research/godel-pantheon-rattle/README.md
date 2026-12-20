# Reproducibility note: the original Gödel background against Pantheon+

This tests the original, stationary homogeneous 1949 solution as a description of our universe with galaxies and observation endpoints comoving with its rigid dust, photons following null geodesics, and ordinary measured spectral shifts. It does not test all closed timelike curves, unseen regions or topology, expanding rotating variants, or arbitrary non-comoving matter.

In Gödel's coordinates (original Eq. (1)), the metric is independent of t=x0 and g_tt is constant and positive in the author's (+---) convention. The dust has u proportional to ∂t with constant normalization. Hence u is a unit timelike Killing field: ∇_(a u_b)=0. Its trace gives ∇·u=0; rotation is compatible with no expansion. Since the geodesic tangent k is parallel transported, k^a ∇_a(u_b k^b)=k^a k^b ∇_a u_b=0 by symmetry. With either choice of signature-dependent sign for frequency, emitter-to-receiver frequency ratio is 1, hence z=0. Gödel explicitly noted the zero-redshift prediction on p. 450. Stationarity alone would not suffice: static clocks at unequal potentials or endpoints moving relative to ∂t can shift frequency.

Primary original paper: https://journals.aps.org/rmp/abstract/10.1103/RevModPhys.21.447
Full scan: https://swx.sinp.msu.ru/panov/Lib/Papers/GR/Goedel-1949.pdf
Data and column definitions: https://github.com/PantheonPlusSH0ES/DataRelease and https://doi.org/10.3847/1538-4357/ac8e04
Downloaded public author file: https://raw.githubusercontent.com/PantheonPlusSH0ES/DataRelease/main/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/Pantheon%2BSH0ES.dat

Python only extracts columns and encodes six decimal redshift/error fields into exact integer 10^-9 units. Native Rattle scans all rows and counts separately raw heliocentric and CMB-frame values together using both tests; zHD and its error travel in the input but are not used for cuts. CMB correction is a sensitivity check, not an independent measurement. The threshold is descriptive and not a combined sigma or model fit; repeat measurements, catalog selection, peculiar velocities, and correlated systematics are not modelled by the reported-error filter. The 1543 unique literal CID strings are this exact table's identifiers, not a claim about the 1550 unique objects cited in the full Scolnic et al. light-curve release. 955 rows on 955 distinct CID strings exceed 0.1 in both fields even after subtracting five times the listed error.

## Reproduce the audit

Get the author’s table from the linked public release. It is not redistributed here.

```sh
curl -fL 'https://raw.githubusercontent.com/PantheonPlusSH0ES/DataRelease/main/Pantheon%2B_Data/4_DISTANCES_AND_COVAR/Pantheon%2BSH0ES.dat' -o 'Pantheon+SH0ES.dat'
printf '%s  %s\n' '1cb0fc379ef066afdc2ffd1857681cc478024570d8a3eba284fb645775198cf8' 'Pantheon+SH0ES.dat' | sha256sum -c
python3 flatten.py
RATTLE_BIN=/path/to/rattle RATTLE_SRC=/path/to/inner/rattle bash build.sh
./catalog_probe pantheon.tsv
```
Use the Rattle compiler and matching standard library at revision
`3237c1496bb7566637d2bacf51c67d8c984d4e56`. The empirical program is native
and is not mechanically proved. The analytic derivation above is separate.
The output in `results.log` records the exact checked run. This is a replication
and a documented software check, not a new discovery that Gödel's model is stationary.

