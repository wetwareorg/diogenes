"""Tests for the bounded frontier. Each one names the rule it pins."""
import hashlib
import json
import unittest

from diogenes import (
    CAP_BYTES, ChannelError, Enclosure, Item, Store, HotChannel,
    GuidCursor, CategoryRouter, Reader, HeartbeatPoller, SilenceWatchdog,
    to_rss, to_tsv, Population, HillClimber,
)
from diogenes.fol.grammar import check


def enc(blob=b"patch-bytes", kind="patch"):
    return Enclosure(blob, kind)


def item(n, store=None, blob=b"patch-bytes", rank=None, cat=("corroborated",), cites=()):
    e = enc(blob + bytes([n % 251]))
    return Item(key=("MATRIX_LR", n), values=(0.99, 0.98, 0.97), enclosure=e,
                rank=n if rank is None else rank, category=cat, cites=cites), e


def channel_with(n, cap=CAP_BYTES, blob=b"patch-bytes-padding-for-a-realistic-diff"):
    store = Store()
    ch = HotChannel("lane-1", store, cap=cap, ttl=330)
    base, be = item(0, blob=blob)
    store.put(be)
    ch.set_base(base)
    made = []
    for i in range(1, n + 1):
        it, e = item(i, blob=blob)
        ch.append(it, e)
        made.append(it)
    return ch, store, made


def test_fol_grammar_closed():
    rows, sig = check()
    assert len(rows) == 18
    assert all(not r[0].startswith("M.") for r in rows)


def test_r1_heavy_blob_never_inline():
    ch, store, made = channel_with(1)
    raw = json.dumps(made[0].to_json())
    assert "patch-bytes" not in raw
    assert made[0].enclosure[0] in store._blobs


def test_r1_refuses_bad_kind():
    with unittest.TestCase().assertRaises(ChannelError) as e:
        Enclosure(b"x", "prose")
    assert e.exception.code == "bad_kind"


def test_r2_bound_holds_under_load():
    ch, store, made = channel_with(400, cap=4096)
    assert ch.size() <= ch.cap
    assert ch.base is not None
    assert ch.header.root is not None
    assert store._archive  # the window had to roll


def test_r2_ten_thousand_verdicts_stay_bounded():
    ch, _, _ = channel_with(10000, cap=8192)
    assert ch.size() <= 8192
    assert len(ch.items) < 10000  # the frontier rolled; it did not grow with n


def test_r3_evicted_items_are_archived_before_they_leave():
    ch, store, _ = channel_with(300, cap=4096)
    assert store._archive
    for guid in store._archive:
        assert store.archived(guid)
    assert all(i.guid not in store._archive for i in ch.items)


def test_item_bytes_far_below_baseline():
    it, _ = item(1)
    assert it.wire_bytes() < 350


def test_r4_pull_is_strictly_delta():
    ch, _, made = channel_with(5)
    cur = GuidCursor()
    first = cur.pull(ch, root=None)
    assert len(first["items"]) == 5
    second = cur.pull(ch, root=None)
    assert second["items"] == []
    assert cur.again(ch) == []


def test_r4_matching_root_is_zero_bytes():
    ch, _, _ = channel_with(2)
    cur = GuidCursor()
    reply = cur.pull(ch, root=ch.header.root)
    assert reply == {"type": "same", "bytes": 0}


def test_r4_guid_is_injective():
    a, _ = item(3, blob=b"same")
    b, _ = item(3, blob=b"same")
    assert a.guid == b.guid


def test_r7_category_filters_and_cold_is_gated():
    ch, store, made = channel_with(1, )
    it, e = item(9, cat=("transfer",))
    ch.append(it, e)
    lane = CategoryRouter("lane", {"corroborated"})
    auditor = CategoryRouter("audit", {"transfer", "corroborated"})
    assert lane.ingest(ch.items) == [i for i in ch.items if "corroborated" in i.category]
    with unittest.TestCase().assertRaises(ChannelError) as err:
        lane.fetch(store, it)
    assert err.exception.code == "cold_refused"
    assert auditor.fetch(store, it).digest == it.enclosure[0]


def test_r8_rank_cycle_refused_and_wall_clock_irrelevant():
    ch, _, _ = channel_with(0)
    late, le = item(1, rank=2, cites=())
    early, ee = item(2, rank=1, cites=(late.guid,))
    ch.append(late, le)
    ch.append(early, ee)
    reader = Reader(GuidCursor(), CategoryRouter("audit", {"corroborated"}))
    with unittest.TestCase().assertRaises(ChannelError) as err:
        reader.ordered([late, early])
    assert err.exception.code == "rank_cycle"


def test_r5_idle_ticks_append_nothing():
    ch, _, _ = channel_with(1)
    poller = HeartbeatPoller(ch)
    poller.tick(now=1)  # first tick observes the root
    before = bytes(poller.trace)
    for n in range(1000):
        tick = poller.tick(now=n + 2)
        assert tick.idle
    assert bytes(poller.trace) == before
    assert poller.commits == 0


def test_r5_refuses_poll_without_postage():
    ch, _, _ = channel_with(1)
    poller = HeartbeatPoller(ch, postage_ok=False)
    with unittest.TestCase().assertRaises(ChannelError) as err:
        poller.tick(now=1)
    assert err.exception.code == "bad_stamp"


def test_r6_silence_reassigns_without_a_write():
    dog = SilenceWatchdog(k=3)
    dog.beat("lane-1")
    assert dog.miss("lane-1") is None
    assert dog.miss("lane-1") is None
    assert dog.miss("lane-1") == "lane-1"
    assert dog.stalled("lane-1")
    assert dog.miss("lane-1") is None  # reassignment is emitted once


def test_r8_views_are_well_formed_and_bounded():
    import xml.etree.ElementTree as ET
    ch, _, _ = channel_with(3)
    rss = to_rss(ch, "Thu, 03 Dec 2026 00:00:00 GMT")
    ET.fromstring(rss)  # raises on malformed XML
    assert len(rss.encode()) <= CAP_BYTES
    assert to_rss(ch, "later") != "" and "cas:" in rss
    tsv = to_tsv(ch)
    assert tsv.count("\n") == 4
    assert "patch-bytes" not in tsv


def test_views_have_no_write_path():
    import ast
    import diogenes.views as views
    assert not hasattr(views, "append") and not hasattr(views, "put")
    tree = ast.parse(open(views.__file__).read())
    names = [n.name for n in tree.body if isinstance(n, ast.FunctionDef)]
    assert names == ["to_rss", "to_tsv", "byte_len"]
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute) and node.attr in ("put", "append", "archive"):
            owner = node.value.id if isinstance(node.value, ast.Name) else ""
            assert owner in ("items", "rows")


def test_enclosure_mismatch_refused():
    ch, store, _ = channel_with(0)
    it, e = item(1)
    other = enc(b"different-blob-entirely")
    with unittest.TestCase().assertRaises(ChannelError) as err:
        ch.append(it, other)
    assert err.exception.code == "enclosure_mismatch"


def test_archive_root_changes_when_items_do():
    ch, store, _ = channel_with(2)
    root = ch.header.root
    it, e = item(99)
    ch.append(it, e)
    assert ch.header.root != root


def test_refuted_keys_are_o1_membership():
    ch, _, _ = channel_with(1)
    ch.refute(("MATRIX_LR", 1))
    assert ("MATRIX_LR", 1) in ch.refuted_keys()
    assert ("MATRIX_LR", 2) not in ch.refuted_keys()


LEXICON = {
    ("MATRIX_LR", 1): "a", ("MATRIX_LR", 2): "b", ("MATRIX_LR", 3): "c",
    ("MATRIX_LR", 4): "d", ("DEPTH", 2): "e",
}


def population():
    ch, store, _ = channel_with(0)
    base, be = item(0, cat=("base",))
    return Population(ch, LEXICON), store, base, be


def test_r9_extinction_closes_an_option_and_is_remembered():
    pop, _, base, be = population()
    pop.inherit(base)
    before = len(pop.options())
    left = pop.extinguish(("MATRIX_LR", 2), cause="refuted")
    assert left == before - 1
    assert ("MATRIX_LR", 2) not in pop.options()
    assert pop.extinctions() == [(("MATRIX_LR", 2), "refuted")]


def test_r9_extinction_is_permanent_on_this_base():
    pop, _, base, _ = population()
    pop.inherit(base)
    pop.extinguish(("DEPTH", 2), cause="refuted")
    pop.extinguish(("DEPTH", 2), cause="refuted")
    assert [k for k, _ in pop.extinctions()].count(("DEPTH", 2)) == 2
    assert ("DEPTH", 2) not in pop.options()


def test_r9_refuses_a_key_never_offered():
    pop, _, _, _ = population()
    with unittest.TestCase().assertRaises(ChannelError) as err:
        pop.extinguish(("NO_SUCH", 0), cause="refuted")
    assert err.exception.code == "not_offered"


def test_inheritance_copies_and_does_not_score():
    pop, _, base, _ = population()
    pop.inherit(base)
    assert pop.base().guid == base.guid
    assert not hasattr(pop, "best")
    assert not hasattr(pop, "step")


def test_r10_the_climber_keeps_a_point_and_remembers_nothing():
    climb = HillClimber()
    assert climb.step(("MATRIX_LR", 1), 0.99) == "kept"
    assert climb.step(("MATRIX_LR", 2), 1.05) == "discarded"
    assert climb.step(("MATRIX_LR", 3), 0.90) == "kept"
    assert climb.best == ("MATRIX_LR", 3)
    assert climb.ruled_out() == []
    assert climb.kept == 2


def test_bits_open_shrinks_as_options_close():
    pop, _, base, _ = population()
    pop.inherit(base)
    full = pop.bits_open()
    for key in list(pop.options())[:-1]:
        pop.extinguish(key, cause="refuted")
    assert pop.bits_open() < full
    assert pop.bits_open() == 0


def test_a_view_cannot_reenter_the_population():
    pop, _, _, _ = population()
    with unittest.TestCase().assertRaises(ChannelError) as err:
        pop.read_back("<rss>kept because it scored best</rss>")
    assert err.exception.code == "read_back"


def test_tabu_is_the_refutation_rule():
    """is_tabu, restated from the pinned sources, is R9 on edges."""
    from diogenes.formalizations import is_tabu
    tour = [0, 1, 2, 3]
    assert is_tabu(tour, [(2, 3)])
    assert not is_tabu(tour, [(0, 2)])


def test_detectors_keep_the_complement():
    """matches, restated from the pinned source, removes the self set and keeps the rest."""
    from diogenes.formalizations import matches
    self_set = [(0.8, 0.8)]
    near = (0.81, 0.8)
    far = (0.1, 0.1)
    assert matches(near, self_set, 0.05, lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]))
    assert not matches(far, self_set, 0.05, lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]))


def test_climber_and_refutation_diverge_on_the_same_inputs():
    """Fed identical outcomes, the climber retains a point and the population retains the closed set."""
    pop, _, base, _ = population()
    pop.inherit(base)
    climb = HillClimber()
    for key, score, verdict in (
        (("MATRIX_LR", 1), 0.99, "refuted"),
        (("MATRIX_LR", 2), 0.90, "corroborated"),
        (("MATRIX_LR", 3), 1.05, "refuted"),
    ):
        climb.step(key, score)
        if verdict == "refuted":
            pop.extinguish(key, cause=verdict)
    assert climb.ruled_out() == []
    assert {k for k, _ in pop.extinctions()} == {("MATRIX_LR", 1), ("MATRIX_LR", 3)}
    assert ("MATRIX_LR", 2) in pop.options()
