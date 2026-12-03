# diogenes

The bounded frontier for an auto-research swarm. Read `docs/follow-agent-contract.md`
before `diogenes/`. The rules in `fol/rules.fol` govern on any conflict with prose.

## Rules, one home each

| Rule | Home | Enforced by |
|---|---|---|
| R1.enclosure | fol/rules.fol | `HotChannel.append` refuses an inline blob; `Enclosure.ref` is hash plus length |
| R2.bound | fol/rules.fol | `HotChannel._recompute` keeps `size <= cap` and always holds base and refuted keys |
| R3.evict | fol/rules.fol | an item is archived in `Store` before it leaves the window |
| R4.guid_pull | fol/rules.fol | `Item.guid` is a content hash; `GuidCursor.pull` returns unseen items only |
| R5.hb_zero | fol/rules.fol | `HeartbeatPoller.tick` appends nothing and counts no commit on an unchanged root |
| R6.hb_zombie | fol/rules.fol | `SilenceWatchdog.miss` reassigns after k silent ticks and writes nothing |
| R7.cat_fetch | fol/rules.fol | `CategoryRouter.fetch` refuses every role but transfer and audit |
| R8.order_ro | fol/rules.fol | `Reader.ordered` uses cites plus rank; `views.py` exposes no write |

## Refusals

`bad_kind`, `missing_enclosure`, `over_cap`, `enclosure_mismatch`, `cold_refused`,
`rank_cycle`, `bad_stamp`. A refusal is a code, not a repaired input.

## What is not here

No wall-clock ordering: `rank` is the writer's counter. No XML read path: `to_rss`
and `to_tsv` return text and take no store. No stamps in the archive: postage is
checked at the poll boundary and stays outside the channel bytes, matching `bit/1`.
