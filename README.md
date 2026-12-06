# Profile Nesting Benchmark: FDE Take-Home Prototype

A small, self-contained prototype written for a Forward Deployed Engineer take-home case study about steel fabrication. It benchmarks profile (beam and section) nesting on **synthetic data** to show how a material-waste benchmark separates two different levers, and how much a headline "waste %" depends on its definition.

**Author:** Praneeth Bothumanchi

> The case study, the client note and the client's discovery material are confidential. They are shared with reviewers privately and are **not** in this repository. Everything here uses invented data.

## Contents

| Path | What it is |
|---|---|
| [`prototype/profile_nesting_benchmark.py`](prototype/profile_nesting_benchmark.py) | The benchmark (Python 3 standard library only) |
| [`prototype/README.md`](prototype/README.md) | What it proves, results, and what it does not prove |

## Run it

Nothing to install. Runs in under a second.

```bash
cd prototype
python3 -I profile_nesting_benchmark.py
```

Expected headline output (seed 7):

```
Tonnes bought for the same parts:  A 255.7  B 244.5  C 235.2
Algorithm + stock-length gain (A->B): 4.4% less steel bought
Cross-project pooling gain    (B->C): 3.8% less steel bought
```

- **A to B**: nesting each project better on its own (algorithm plus right-sizing bars to 6 m or 12 m).
- **B to C**: letting projects reuse offcuts left by earlier projects.
- The two waste % columns show the same nests at about 13% or about 2% waste, depending on whether offcuts in stock count as waste.

## Reproduce the 10-seed range

The prototype README quotes A to B at 2.7-4.4% and B to C at 3.2-4.8% across seeds 1-10. To check that without editing the file:

```bash
cd prototype
for s in 1 2 3 4 5 6 7 8 9 10; do
  sed "s/^SEED = 7$/SEED = $s/" profile_nesting_benchmark.py | python3 -I - | grep -o "gain.*bought" | tr '\n' ' '; echo " (seed $s)"
done
```

## Limits

The data is synthetic. It demonstrates the method, not the size of the opportunity anywhere real. It also nests full part lists with hindsight and ignores saw/drill-line end losses, so both gains are overstated. See [`prototype/README.md`](prototype/README.md) for details.

## Tools used

Python 3 (standard library). Drafting and review assisted by Claude Code (Claude Opus 5.5).
