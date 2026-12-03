# frame-syndication — RSS 2.0 primitives by generality

Non-normative. `docs/follow-agent-contract.md` and `fol/rules.fol` govern on any
conflict. Pinned source: RSS 2.0, https://www.rssboard.org/rss-specification
(Harvard Law RSS 2.0, 2003-07-15; elements below are unchanged since RSS 0.92).

Rank 1 constrains every byte a lane writes. Rank 5 constrains only who reads it.

| Rank | RSS primitive | diogenes counterpart | Constrains | Status |
|---|---|---|---|---|
| 1 | `enclosure` (url, length, type) | `Enclosure.ref` = (digest, length) in the cold CAS | where heavy bytes may live | taken, R1 |
| 2 | `channel`, capped near 150 KB for reader interoperability | `HotChannel`, `CAP_BYTES = 150*1024` | how much hot state a lane holds | taken, R2, R3 |
| 3 | `guid` with `isPermaLink=false` | `Item.guid` = content hash; `GuidCursor` | what a pull may return | taken, R4 |
| 4 | `lastBuildDate`, `ttl` | `Header`, `HeartbeatPoller` | when a poll writes anything | taken, R5, R6 |
| 5 | `category` | `CategoryRouter` | which items a role ingests | taken, R7 |
| — | XML and HTML `description` | `to_rss`, a printout | nothing; it restates the channel | declined, R8 |
| — | mutable items | `git/1` archive is append-only and content-addressed | — | declined, R3 |
| — | `pubDate` as causal order | `cites` plus `rank` | — | declined, R8 |

## What was reduced out

Four candidate rules do not stand on their own. `M.set_idemp` (union commutes,
associates, is idempotent) is a tautology of `D.set` and `D.seteq`. `M.no_inline_patch`
follows from `D.heavy` and `R1`. `M.no_empty_commit` follows from `R5`. `M.xml_not_authority`
follows from `D.view` and `R8`. They are named in `fol/rules.fol` so they are not re-derived.
