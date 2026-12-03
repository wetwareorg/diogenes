> **DEPRECATED & ARCHIVED.** This repository is deprecated as part of the wetware stack convergence onto the 7-repo **Reactor Networking Protocol** (`P == NP`, HOTL): [`catalog`](https://github.com/wetwareorg/catalog) · [`web`](https://github.com/wetwareorg/web) · [`helix`](https://github.com/wetwareorg/helix) · [`janeway`](https://github.com/wetwareorg/janeway) · [`popper`](https://github.com/wetwareorg/popper) · [`procedure`](https://github.com/wetwareorg/procedure) · [`research`](https://github.com/wetwareorg/research).
>
> Superseded by [`wetwareorg/popper`](https://github.com/wetwareorg/popper) (auto-research loop) and [`wetwareorg/research`](https://github.com/wetwareorg/research).

# diogenes — agentic hoarding heuristic for auto-science

`diogenes` is the minimal-footprint iterative store for overnight auto-research
swarms. It keeps a bounded hot frontier (`<=150 KB`) and a cold content-addressed
archive, so a lane that has run ten experiments and a lane that has run ten
thousand read the same amount of state.

It assimilates five pull-based [RSS 2.0](https://www.rssboard.org/rss-specification)
primitives — `enclosure`, rolling `channel`, `guid`, `lastBuildDate`/`ttl`,
`category` — onto [wetwareorg/popper](https://github.com/wetwareorg/popper),
`git/1` ([wetwareorg/catalog](https://github.com/wetwareorg/catalog)), and
`msg/1` ([wetwareorg/helix](https://github.com/wetwareorg/helix)).

## What it refuses to keep hot

A raw `popper` trace spends ~86% of its bytes on material that is either
regenerable (`engine(constraint, key)`, `seed(r, i)`) or prose. `diogenes` keeps
only the ticket: which knob was turned, what it scored, and a hash pointing at
the heavy blob in cold storage.

| Store | Bytes / verdict | 10,000 verdicts | Working set |
|---|---|---|---|
| `popper` `traces/nov25.jsonl` baseline | 3,330 | 31.9 MB | unbounded |
| `diogenes` hot item (JSON) | 309 | 2.95 MB + cold CAS | `<=150 KB` / channel |
| `diogenes` `git/1` step | 108 | 1.03 MB + cold CAS | `<=150 KB` / channel |

## The rules

Eight closed formulas, one home each, in [`fol/rules.fol`](fol/rules.fol).
`python -m diogenes.fol` checks the grammar; `fol/check.py` (needs `z3-solver`)
proves none is a tautology or a redundancy and that the set is satisfiable.

| Rule | Says |
|---|---|
| `R1.enclosure` | a heavy blob is never inline; a reference names its cold hash and length |
| `R2.bound` | a hot channel is `<=150 KB` and always holds its base and refuted keys |
| `R3.evict` | an item that rolls off the window is anchored in `git/1` first |
| `R4.guid_pull` | a `guid` is injective; a pull returns only unseen items |
| `R5.hb_zero` | an unchanged-root heartbeat appends nothing and updates a header in place |
| `R6.hb_zombie` | `k` missed ticks mark a lane stalled and reassignable |
| `R7.cat_fetch` | a reader ingests only its categories; only transfer and audit open the cold store |
| `R8.order_ro` | order is `cites` plus rank, and a view is never read back |

## Layout

```
diogenes/
  channel.py     HotChannel, Item            (R1-R3)
  sync.py        GuidCursor, CategoryRouter  (R4, R7, R8)
  heartbeat.py   HeartbeatPoller, Watchdog   (R5, R6)
  views.py       feed.rss, results.tsv       (R8)
  fol/           rules.fol, check.py
docs/
  follow-agent-contract.md
  frame-syndication.md
tests/
```

## Build issues

- [#1](https://github.com/wetwareorg/diogenes/issues/1) spec, ruleset, verifier
- [#2](https://github.com/wetwareorg/diogenes/issues/2) hot channel and cold CAS
- [#3](https://github.com/wetwareorg/diogenes/issues/3) guid cursor and category routing
- [#4](https://github.com/wetwareorg/diogenes/issues/4) constant heartbeat
- [#5](https://github.com/wetwareorg/diogenes/issues/5) read-only views and CI
