# Native Rattle closed-form workbench, first prototype

Scope: benign finite integer sequences on a fixed positive-step grid, or declared integer affine recurrences. There is no implication that fitting a finite sequence determines its future, solves an arbitrary recurrence, or proves an open problem.

## Fit a candidate and try to falsify it
Run `closed_forms fit train.tsv holdout.tsv 5`. Files have one row of two signed decimal integers (x, y); lines beginning with # are ignored. The training grid must be strictly increasing with constant step. Heldout indices must be distinct and not in training. Training max rows and holdout max rows are each 10,000; degree cap is 8. The final difference row must have at least three equal values. This intentionally rejects fits supported only by a single interpolation residue.

The representation is a Newton series on the observed integer grid, with ordinary generalized integer binomials:
[
t=(x-x_0)/s,quad P(x)=\sum_{j=0}^{d} \Delta^j y_0 \binom{t}{j}.
]
It supports heldout integer grid locations before or after training (negative t included). It reports each disproving observation with input, expected value and prediction. An off-grid query or arithmetic overflow fails; the code does not fall back to floating point. Even perfect heldout agreement prints `proof=false`. Fit arithmetic costs O(mD) plus straightforward holdout uniqueness/membership checks and O(D) per prediction. The model uses checked i128; an intermediate overflow is rejected even when an alternative algebraic expression might avoid it.

## Prove a narrowly specified recurrence, separately
`closed_forms affine A B Y0 N` compares the conventional formula for y[k+1]=A*y[k]+B against the independently iterated recurrence at every index 0 through N. This is an exact finite cross-check, bounded to N≤10,000 and checked i128 arithmetic. For A≠1 the conventional formula is A^k*y0+B*(A^k−1)/(A−1), with exact integer division and a=0 separately. A positive agreement alone is reported as `machine_proof=false`.

A separate AnTT artefact checks the base identity and one-step equality `(origin + offset) + delta = origin + (offset + delta)`, including absence of u64 overflow provided each input is ≤10^18. When A=1, B and Y0 are nonnegative, B≤10^18 and the endpoint is ≤10^18, the CLI identifies the supported recurrence-proof domain. Connect the checked invariant to the formula by external induction: initially offset=0 and y[0]=Y0; if offset=kB at index k, the step increments the offset by B and the same value is (k+1)B. Uniqueness follows by induction because every next term is fixed by the recurrence. All intermediate offsets and values are within the stated bounds in this nonnegative case. The arithmetic step and base were machine checked; the prose induction, parser, CLI execution and its linkage to the theorem were not independently machine-proved. This is not a proof for all integer A/B or for an arbitrary sequence identified by fitting.

## Actual examples
- Classical squares: 8 fit examples; 5 separate points recovered (including x=0 before training and x=100 well after it). Degree 2 with Newton coefficients (1,3,2) at x0=1.
- Measured Černý cycle-plus-gap family at fixed n=13: only coprime/synchronizing native BFS records; train d=1..7, test d=8..12. Degree 1 Newton coefficients (144,−11), i.e. 155−11d. The workbench does not claim it has proved the automata formula; that requires a separate proof of why shortest reset depth obeys it.
- Deliberately perturbed squared sequence: identical training samples; validation finds exactly x=10 expected 101 vs predicted 100 and fails. Finite training data alone cannot decide which family is intended.
- Step-2 signed-index quadratic: 3 separate outcomes cross-checked, including one preceding the training grid.
- Declared affine recurrences: 10,001 bounded unit-multiplier positions verified; additional positive multiplier, negative multiplier, and zero multiplier cross-checks; deliberate overflow rejected.

Rebuild with native Rattle revision 3237c1496bb7566637d2bacf51c67d8c984d4e56, O3 and standard library. Run `./tests.sh /path/to/closed_forms` and `python oracle.py /path/to/closed_forms`. Fixtures ship ready to run. `fixtures.py` optionally regenerates them from the sibling native gap-run ledger, recording SHA-256. The accepted checked-core artefact is `affine_cert.theorem` from `affine_cert.rt` and `Lib.antt`. No service, package installation or publishing.

### Machine interface
Use fit-json and affine-json with the same arguments for exactly one structured line on stdout. Schema rattle.closed_form.v1 uses decimal strings for signed i128 quantities (coordinates, weights/coefficients, values and predictions) and JSON numbers only for bounded counts/degree. A heldout failure still returns the model with all cases and exits 1; an off-grid/overflow prediction is null. Input errors emit schema/status/proof=false and exit 1. The proof flag on the single supported affine case refers to the separate bounded arithmetic certificate plus the stated induction, not a formally verified CLI. Run verify-json.py for seven protocol tests.
