# Closed-Form Lab

One small package with a human GUI, a native Rattle CLI and a read-only MCP adapter for agents. It proposes exact formulas for narrow classes, checks holdouts, displays counterexamples and distinguishes tested claims from checked proof lemmas. It is not a universal math solver.

### People

Open `web/index.html` directly in a browser. Enter separate fitting and holdout rows, or load an example. The offline GUI checks degrees 0–2 using exact rationals, even at irregular coordinates. Nothing is sent anywhere. The website serves this same file. A fit with every holdout passing still is **not a proof**.

### Command line and MCP

The release ZIP includes the tested Linux x86-64-v3 native executable. For another compatible build, use the [pinned Rattle revision](https://github.com/anthropics/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56), then run `bash build.sh` with `RATTLE_BIN` and the inner `RATTLE_SRC` folder set.

```sh
./closed_forms affine-json 1 3 2 100
python3 closed_form_mcp.py
```

The same local service offers the human page at `http://127.0.0.1:18981/` and JSON-RPC MCP at `/mcp`. The Python adapter uses the standard library and starts only the package's native binary. It accepts only bounded decimal inputs, never evaluates text, never takes a user file path, and binds to loopback unless an explicit private bind and narrow allowlist are supplied.

- `closed_form_fit`: accepts integer training rows on an equally spaced grid and separate integer holdouts on that same grid. Native degree is 0–8, with at least three equal highest-order differences. Returns exact decimal strings, Newton-form coefficients, and discrepancies. It never gives a proof badge for a fitted curve.
- `closed_form_affine`: finite independent iteration checks of the declared recurrence `y[k+1] = a*y[k]+b`. A separate AnTT artifact checks the base and arithmetic step for a bounded nonnegative `a=1` case. The mathematical induction is explained alongside the checked lemmas. The binary, parser and general solving logic are not proved.

The browser's irregular rational-coordinate fit is an extra local feature; it is not a claim that SG's native integer-grid fit accepts the same input domain. The provided integer-grid examples use the same exact semantics across all entry points. See the [native notes](native/README.md), [proof source](native/affine_cert.rt), and [test fixtures](native/fixtures/).

Ideas for later work: more checked recurrence families, proof-certificate compatibility, exact solver reproducibility, and immutable evidence updates. This clean source package contains no private deployment configuration, credentials or customer data.

## Version 0.2: prove from a stated rule

The GUI's **Prove from a rule** card is separate from the fitting controls.
Assume (y(0)=y_0), (d(0)=d_0), (y(n+1)=y(n)+d(n)), and (d(n+1)=d(n)+c).
Then (d(n)=d_0+nc) and
(y(n)=y_0+nd_0+c,n(n-1)/2).
At the base case the triangular coefficient is zero. At the next step it grows by (n), exactly matching the additional term in the next difference. This is a conditional mathematical proof, not a claim that some observed sequence satisfies the rule.

The provided AnTT source and release certificate cover the normalized arithmetic identities in a bounded nonnegative machine domain. Rattle separately iterates both recurrence variables and compares them to the formula. The GUI shows the argument and accuracy of its integer arithmetic; it does not run the prover or certify an arbitrary observed sequence. There is no new general-purpose 'proof solver' label.

- `closed_form_quadratic`: derive and check the formula against the recurrence rule, report exact endpoint and proof scope.
- `closed_form_check_quadratic_rule`: test held-out values against a declared rule and return counterexamples. A match is consistency, not proof that the observations follow that rule everywhere.

```sh
./closed_forms quadratic-json 0 1 2 10000
./closed_forms quadratic-check-json 0 1 2 native/observations-contradict.tsv
```

The examples derive squares and then reject an altered observation, where (y(10)=101) conflicts with the derived 100.

## Version 0.2.1: smallest supplied counterexample

Fit results now identify the smallest numeric index among mismatching supplied holdouts, with exact observed value, prediction and signed residual (observed minus predicted). The GUI shows it and the MCP fit response adds `smallest_counterexample` (null when no supplied holdout disagrees). All original native rows retain input order; the CLI continues to return those exact rows. This is not an exhaustive search outside the supplied holdouts and it does not change proof status or supported arithmetic domains. Run `python3 tests/counterexample.py` after building the native CLI, with Node installed, for shared numeric-order, negative-index, large-integer and browser rational checks.

## Version 0.2.2: check declared-rule observations locally

The offline rule card now checks integer observations against the declared
quadratic recurrence, without fitting them or sending them to a server.
The native rule-check CLI remains unchanged. The MCP response and offline GUI
both identify the smallest supplied numeric index that disagrees, including
exact observed, predicted and signed residual decimal strings. Both keep
`proof: false` for this observation comparison: agreement is consistency,
not proof that an external sequence obeys the rule. All observations retain
their supplied order. The shared domain is 1–128 unique indices 0–10,000
and signed values (including declared parameters) of at most 30 decimal digits.

## Version 0.2.3: finite-observation ambiguity witness

When all supplied observations match the declared quadratic, the new
`closed_form_ambiguity` MCP operation and the offline observation card construct
a distinct polynomial (Q(n)+\prod_i(n-i)), where the indices are exactly the
supplied unique observation indices. The added term is zero at every observed
index and nonzero at the smallest nonnegative unobserved index. Both predicted
values and their difference are exact decimal integers. If a supplied observation
contradicts the declared rule, no matching-data witness is returned.

This is a concrete mathematical explanation of finite-data underdetermination,
not evidence either polynomial governs an unknown sequence. The native Rattle
CLI remains unchanged: it checks the declared observations and independently
predicts the witness index; the finite product and alternative prediction are
computed with exact Python/JavaScript integer arithmetic, not a new AnTT theorem
or a proof of the parser. All existing proof flags and input limits remain.
Run `python3 tests/ambiguity.py` after building the native binary; Node is used
for the offline GUI arithmetic parity check.
