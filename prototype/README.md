# Prototype: profile nesting benchmark (synthetic data)

`python3 -I profile_nesting_benchmark.py` runs in under a second with the standard library only.

## The one point it proves

A nesting benchmark can split a fabricator's profile (beam and section) waste into two separate levers, using data its ERP already holds (part lists, stock lengths, offcut register):

1. **Algorithm and stock-length gain**: nest each project better on its own (scenario A to B).
2. **Cross-project pooling gain**: let a project use offcuts left by other projects (scenario B to C). Where material cost is loaded per project, this lever also needs a Finance rule for moving an offcut's cost between projects.

Which lever is bigger decides who has to act. The first is a software change. The second needs a Finance decision. If you only measure total waste, you can't tell them apart.

It also shows how much a headline "waste %" depends on its definition. On the same nests, counting offcuts in stock as waste gives about 12-13%. Counting only kerf and scrap gives about 2%. So the first question to ask about any reported waste figure is how it was measured.

## Result (seed 7; 8 projects x 12 section sizes)

| Scenario | Bought (t) | Waste % (offcuts count as waste) | Waste % (kerf + scrap only) |
|---|---|---|---|
| A: per project, first-fit decreasing, 12 m bars only | 255.7 | 12.9% | 2.1% |
| B: per project, multi-start, bars right-sized to 6 m or 12 m | 244.5 | 8.9% | 2.2% |
| C: B plus using offcuts from earlier projects | 235.2 | 5.3% | 2.4% |

Across 10 random seeds, A to B saved 2.7-4.4% of steel bought and B to C saved 3.2-4.8%.

## What it does not prove

- **The size of either lever at any real fabricator.** The part lists are invented.
- **That an optimiser beats experienced nesters.** Scenario A is a simple heuristic standing in for "today". Real manual nesters may well beat it; a real test compares against actual production nests.
- **Gains under real shop conditions.** It nests each project's full part list at once, with hindsight nesters never have, and ignores the end losses (clamp length, end trims) on CNC saw/drill lines. Both make the gains look bigger than they are. A real benchmark should replay nests batch by batch, as drawings are released, with end losses included, and report the full-list figure only as an upper bound.
- **Anything about plate (2D) nesting.** That is best left to a commercial nesting engine.

The waste % on the kerf + scrap basis rises slightly in C. Using offcuts creates shorter remainders, and some of those fall under the 1 m scrap threshold. That trade-off is real, which is why a pilot should be judged on new steel bought per net tonne, with a cap on offcut-stock growth.
