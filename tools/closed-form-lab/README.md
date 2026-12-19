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
