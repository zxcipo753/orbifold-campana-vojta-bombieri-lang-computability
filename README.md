# High-Dimensional Orbifold Campana–Vojta Inequalities, Strong Orbifold Bombieri–Lang, and Exact Computability of the Intrinsic Exceptional Locus

[Peiwei Wu](https://orcid.org/0009-0008-3096-1669) and [Qian Peng](https://orcid.org/0009-0009-2486-2485)  
Correspondence to [Qian Peng](mailto:qianpeng@student.unimelb.edu.au)  
Preprint · December 13, 2026 · v1.0.0 · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

[Read the paper](main.pdf) · [LaTeX source](main.tex) · [Citation metadata](CITATION.cff) · [Finite checks](verify.py)

## Mathematical scope

For a smooth projective pair with simple normal crossings write $\Delta=\sum_i(1-c_i)D_i$ and $P=K_X+\Delta$. A single contact of order three passes a mark of multiplicity $5/2$ even though extracting a fifth root ramifies. Tangency of order two induces multiplicity $5/4$ on a curve, or two under the least-integer convention. Six tangents to a conic give opposite signs for the two induced canonical degrees.

**Theorem I** treats the componentwise and weak contact rules and their rounded forms. If $P$ is big, the union $\mathcal E_R$ of positive-dimensional subvarieties off the marks with non-big induced class on a prepared resolution is proper and closed, even before adjoining the marks. Its formation commutes with algebraically closed extension. Write $E_R=D\cup\mathcal E_R$. There is a single $b>0$ such that $K_V+B-bf^*H$ is pseudoeffective for every admissible map generically finite onto a positive-dimensional image meeting $X\setminus E_R$.

**Theorem II** computes a proper closed superset of $E_R$ and a positive slope on its complement. Computing the exact locus in dimensions at most $n$ is uniformly Turing equivalent to deciding log bigness in positive dimensions below $n$. The reverse reduction uses one double cover with ample ambient log canonical class. The bigness queries use arbitrary rational coefficients for the rational rules and standard coefficients for the rounded rules. Log birationality gives nonuniform exact algorithms in each fixed dimension for the rounded rules and in each fixed dimension with a fixed denominator bound for the rational rules. No dimension-uniform birationality bound or undecidability result is claimed.

**Theorem III** gives an effective bounded-degree estimate off a computable proper cut. On the exact open, for $0<c<\tau_R$ and bounded point degree $[K(x):K]$, it gives

$$
c h_H(x)\le \frac{\log|\operatorname{Disc}L|}{[L:\mathbb Q]}
  +\sum_{w\notin S_L}\frac{\log\#\kappa(w)}{[L:\mathbb Q]}\bigl(1-R(a_w)\bigr)+O(1).
$$

The test field $L$ may strictly contain $K(x)$. The sum vanishes for passing points. The discriminant coefficient one is sharp over the full slope range. Equations of the exceptional set and a certified lower slope give effective bounds below that slope.

**Theorem IV** proves finiteness on the same open for every fixed finitely generated field of characteristic zero and fixed height-one model, including horizontal primes. The paper gives an algorithm for a field-dependent proper closed set containing all passing points and a finite list off any supplied closed superset of $E_R$. Exact filtering uses a specified normal affine good base with a projective target model. There is no uniform bound across varying rings. Darmon points are included by the componentwise test, without a separate minimal exceptional locus for divisibility.

## Inputs and scope of the deductions

The two preprints below are cited at `openai/math` commit `2c4c41b` ([PR #8](https://github.com/openai/math/pull/8)), December 11, 2026. The paper takes the indicated statements as inputs and gives no independent certification of their proofs or algorithms.

| Preprint | PDF Git blob SHA |
| --- | --- |
| OpenAI, Paper 9, [*The abc conjecture*](https://github.com/openai/math/blob/2c4c41b/preprints/The-abc-conjecture-December-11-2026/paper.pdf) | `9fbc934a8af2529c1290aea23c8103e26763cafd` |
| OpenAI, Paper 10, [*Vojta's conjecture and strong Bombieri–Lang*](https://github.com/openai/math/blob/2c4c41b/preprints/Vojtas-conjecture-and-strong-Bombieri-Lang-December-11-2026/paper.pdf) | `3cf4777b06cca5057dc087efd1c4cd64b55be1a0` |

| Input | Role |
| --- | --- |
| Classical results alone | Preparation and comparison, the fractional quotient lemma, the reverse double-cover test, the fixed-regime bigness criterion, positivity from several evaluations, and the examples. The quotient argument uses movable slopes, algebraic integrability and log weak positivity. |
| Geometric inputs | Paper 9, Lemma 3.4, and Paper 10, Lemmas 12.2–12.4, §14.2 (14.3), Lemmas 14.3–14.4, supply the jet and projection estimates in §§4–7. They enter the effective construction and forward reduction in §8. |
| Arithmetic inputs | Paper 10, Theorem A and Lemma 2.2, and Paper 9, Lemma 14.1, give the height input in §§9–10. The conclusions on the intrinsic open also use Theorem I. |
| Hypothesis RV | A separate relative truncated-height assumption, stated in §9.2. It is not a numbered theorem of Paper 10. Only the relative corollary (20) uses it. Theorems I–IV do not. |

The relative implication retains coefficient one on the ramification sum. It gives neither an effective relative constant nor uniformity as the target varies.

## Reproducing the paper and the finite checks

Build from the repository root with Tectonic. The bibliography is included in the source.

```sh
tectonic -X compile main.tex
```

The verifier uses the standard library of Python 3.9 or later and needs no external data. The default mode compares both computations. Each single mode constructs its own record.

```sh
export OMP_NUM_THREADS=1
python3 verify.py
python3 verify.py --mode full
python3 verify.py --mode primary
python3 verify.py --mode independent
```

The first line is compact, sorted ASCII JSON. The remaining lines report its byte count, SHA-256 digest, number of negative controls, and `PASS`.

| Input | Bytes | SHA-256 |
| --- | ---: | --- |
| `verify.py` | 29,804 | `8e224e4fe730d945e380837afe614266b930d4f0385fab4ceaa990572dcb05f0` |
| First line without newline | 3,288 | `a2d915a4b317e8945d9df52048001080ada373816e1877b40e5cf5911b63e310` |
| Complete standard output including final newline | 3,418 | `602d48a566f05c14410057a879236ce8338e45fcbbc3faa7e9d29d393f8f811c` |

Ten runs on Python 3.9.7 gave byte-identical output. In addition to the four commands above, the default run was repeated with `-W error -I -B`, `-O` and each of `PYTHONHASHSEED=1` and `PYTHONHASHSEED=42`. The independent mode was repeated with `-W error -I -B` and the primary mode with `-O`. Invalid `--mode bogus` exited with status 2, zero standard-output bytes and a diagnostic on standard error.

### What is checked

| Calculation | Finite sample and comparison |
| --- | --- |
| Contacts | 3,969 cases using rational minima and sums versus cleared ratios and least-multiplier search. The disjoint counts are 576 divisibility, 1,360 additional componentwise, 894 additional weak and 1,139 failing cases. |
| Preparation | Two searches for failures on 75 nodes, with 25 splits and 50 terminal charts. |
| Normalized Witt units and derivations | 3,328 powers via integer ghost inversion and the prime-field carry law. For 604 monomials, iterating the invariant derivation is compared with the vertical derivative. |
| Face costs and chart ranks | 240 costs by monomial and initial-order enumeration versus generating series. For 252 charts, prime-field row reduction after nonlinear substitution is compared with counting exponents by normal weight. An inseparable pivot changes the rank from 45 to 13 in a separate control. |
| Simplex moments | 84 moments by word expansion and the complete homogeneous symmetric polynomial recurrence. |
| Projective content | 1,188 cases comparing convolution and minimum coefficient valuation with gcds of residue evaluations in degrees below the prime. |
| Field towers and relative determinants | 720 tower cases by local sums and normalized residue counts. For 135 tame corrections, the ramification formula is compared with primitive lattice search. |
| Geometric examples | 165 tangent minors by direct determinants and the Vandermonde formula. For 210 ruled-surface double covers, intersection numbers are computed in the tautological and section–fibre bases. |
| Negative controls | All 98 distinct named controls pass. Each compares an accepted value with a rejected input or a mutated answer. The names occur in the JSON record. |

The two computations use exact integer and rational arithmetic. They share parameter ranges, elementary helpers, serialization and the named controls. An independent syntax-tree audit found zero floating-point or complex literals, true divisions, `try` blocks, assertions, forbidden imports or forbidden calls.

These finite checks do not formally verify the geometric or arithmetic theorems, asymptotic estimates or external inputs. The program does not implement the general resolution, incidence, Hilbert scheme or arithmetic enumeration algorithms.
