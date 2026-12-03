# frame-architecture — two readings, one mechanism, and the climber declined

Non-normative. `docs/follow-agent-contract.md` and `fol/rules.fol` govern on any
conflict. Two outside descriptions are indexed here the way `frame-syndication.md`
indexes RSS: by what they force the store to remember, not by their subject matter.

## What is taken

Cybernetics is the study of circular causal processes — feedback — and is
explicitly transdisciplinary: the same diagram describes a ship, an organism, or
a research night ([Cybernetics](https://en.wikipedia.org/wiki/Cybernetics)). Its
constraint on `diogenes` is that the store names no discipline. It holds keys,
verdicts, and hashes. It does not hold a loss, a fitness, a reward, or a score,
so the same frontier serves a training run, a circuit, or a sequence.

Evolution is change in the frequency of heritable variants, driven by variation,
differential survival, and heredity
([Evolution](https://en.wikipedia.org/wiki/Evolution)). Its constraint is that a
population remembers more than its winner: variants arise, some leave no
offspring, and what persists is copied forward.

| Reading | Term | diogenes object | Rule |
|---|---|---|---|
| cybernetics | negative feedback | a refuted key leaves the hinge | R9 |
| cybernetics | positive feedback | a survivor is copied forward as the next base | `inherit` |
| cybernetics | requisite variety | the frontier must hold every option not yet closed | R2 |
| evolution | heredity | `base`, copied, not rescored | `inherit` |
| evolution | extinction | `refuted`, permanent on this base, still readable | R9 |
| evolution | standing variation | the hot window | R2, R3 |

## What is returned: the hill climber

Both readings reject the same architecture. A hill climber keeps whatever scores
best and discards the rest, so after each step its memory is one point.

That fails both ways. As feedback it is positive only: it amplifies whatever
came out lowest, including noise, and it has no negative loop because it kept
nothing to refute against. As evolution it has differential survival but no
extinction record and no heredity of anything but the winner, so it cannot say
which variants were eliminated or why.

`diogenes` therefore stores the complement. The frontier holds the options still
open; the refuted set holds the ones closed; the base holds the one copied
forward. `HillClimber` is implemented in `diogenes/population.py` solely so the
difference is testable: `ruled_out()` returns nothing, because a climber has
nothing to report. No caller in the package uses it (R10).

## What neither reading may do

A score may guide what is tried next. It may not decide what is kept. Keeping is
the rule's work, fixed before the run. A store that accepted a score and
returned a keep-or-discard would be the climber again, under a new name.
