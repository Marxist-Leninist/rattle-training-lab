# Bounded independent reproduction of Rodaro–Venturi (arXiv:2612.02285v1)

Primary source: [1 Dec 2026 v1](https://arxiv.org/html/2612.02285v1). This preprint studies necessary structure of a hypothetical minimum-state counterexample, not an unconditional proof. Theorem A applies to strongly connected synchronizing automata whose reset-word Rees quotient has a unique nonzero 0-minimal ideal with nonzero square, and where some core idempotent's local group fixes a point of its image. Theorem C's bound n(n−1)^2/[r(r−1)^2] requires strongly connected *simple* automata, where former rank r is minimum nonreset transformation rank. Theorem D is c_all≤max{c_E2,1/8}, not c_all≤1/8; E2 is strongly connected simple former rank two with local group C2. Section 8 continues to leave quadratic Černý open in all three hypothetical structural classes.

## Central packing step (Lemma 5.2)
Independently derive it from Lemma 5.1's collapse/pair merge equivalence. For a shortest annihilating word of length L, the i-th nonzero image has the property that every pair within it has intrinsic shortest merge length precisely L−i. Upper bound: the remaining suffix annihilates, so merges any pair. Lower bound: a shorter pair merge would annihilate that core element, hence shorten the original word by keeping its prefix. The identical pair cannot have two different intrinsic lengths, so distinct images along the path share at most one point. Each image is inside a congruence class, consuming binom(r,2) of the available equivalent unordered pairs; their pair sets are disjoint. This gives L≤D_tau≤floor(P_tau/binom(r,2)); not a bound on arbitrary rank-r subsets without the core conditions.

## Native Rattle reproduction of Example 6.5 at b=4, s=2
`paper65_ef.rt` computes the exact transformation closure from a compact generating set of the wreath permutations and the distinguished balanced map. Separate subset BFS reset distances use the paper's alphabet, i.e. **every** wreath group element is a letter. Enumerates all state partitions, directly verifies every nonzero rank-two corner at each idempotent, and computes a modular lower bound for the augmentation representation span. Build with the recipe below, then run `./paper65_ef`; expected output is in `results.txt`. Compiled in Rattle, no formal proof of code.

- Actual monoid has 1,592 transformations: 1,152 wreath group permutations, 432 balanced rank-two transformations, eight constants. Twelve rank-two images. Congruences checked among 4,140 partitions: equality, the given blocks, universal relation only. All nonconstant maps fail to be constant on each full block; this verifies I(sigma)=Syn on this finite instance. All 144 rank-two idempotents have the asserted order-two local group.
- Computed augmentation-algebra span dimension 37 mod 101; an integer minor nonzero mod 101 is nonzero over the rationals/complex numbers. The upper bound is 36+1 because all generators preserve the six-dimensional within-block-sum-zero subspace U and the one-dimensional space W of block-constant augmentation vectors. Thus over C the generated algebra equals End(U) direct sum End(W), as stated in the paper for this instance.
- Additional exact threshold for the family as defined: 2 if the two image points a,c lie on the same side of the distinguished balanced split, else 3. A single rank-two letter cannot reset; a length-two word can reset only if it uses the unique nonpermutation letter twice, and that square is constant exactly in the former case. In the latter case a group letter can move both image points to the same side inside one block because each side has at least two points and full within-block permutations are available. The word t0 g t0 resets. Verified with separate BFS for the two representative choices at b=4,s=2.
- In the opposite-side instance the twelve core rank-two images have shortest pair merge length 1 or 2, consistent with Lemma 5.2's bound of 12 (former rank two, twelve equivalent pairs total).

No flaw was found in the audited steps. Bounded reproduction and checking these derivations do not certify every proof in the paper.

## Reproduce

On Linux x86-64, use the [pinned Rattle compiler source](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56) and its matching inner `rattle/` library. The preprint itself is linked, not redistributed. No private data or native binary is included.

```sh
export RATTLE_BIN=/path/to/rattle-compiler
export RATTLE_SRC=/path/to/upstream/checkout/rattle
bash build.sh
./paper65_ef > actual.txt
diff -u results.txt actual.txt
```
