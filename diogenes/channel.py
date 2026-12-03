"""Hot channel and cold enclosure store. R1, R2, R3.

A hot channel is a bounded frontier: one pinned base, the set of keys already
refuted on it, and the newest W items, together never over CAP_BYTES. Anything
heavier than an item (a patch, prose, a replay segment) lives in the cold store
and is named from the item by hash and length. An item that rolls off the
window is written to the git/1 archive before it leaves, so eviction never
loses a root.
"""
import hashlib
import json

CAP_BYTES = 150 * 1024


class Refusal(str):
    """A refusal code. Callers branch on it; it is never an exception message."""


class ChannelError(Exception):
    def __init__(self, code):
        super().__init__(code)
        self.code = Refusal(code)


class Enclosure:
    """A cold blob. Identity is its content hash; the store never sees bytes twice."""

    def __init__(self, blob: bytes, kind: str):
        if kind not in ("patch", "note", "replay"):
            raise ChannelError("bad_kind")
        self.blob = blob
        self.kind = kind
        self.digest = hashlib.blake2s(blob).hexdigest()
        self.length = len(blob)

    def ref(self):
        return (self.digest, self.length)


class Item:
    """The hot ticket: key, measured values, and a claim check for the cold blob.

    `guid` is the content hash, so two equal items are one item (R4's injectivity
    starts here). `rank` is the writer's monotone counter, never a wall clock.
    """

    def __init__(self, key, values, enclosure, rank, category, cites=()):
        self.key = tuple(key)
        self.values = tuple(values)
        self.enclosure = enclosure.ref()
        self.rank = rank
        self.category = tuple(category)
        self.cites = tuple(cites)
        self.guid = self._hash()

    def _hash(self):
        body = json.dumps(
            {"key": self.key, "values": self.values, "enc": self.enclosure,
             "rank": self.rank, "cat": self.category, "cites": self.cites},
            separators=(",", ":"), sort_keys=True,
        )
        return hashlib.blake2s(body.encode()).hexdigest()

    def to_json(self):
        return {
            "guid": self.guid, "cat": list(self.category), "rank": self.rank,
            "key": list(self.key), "val": list(self.values),
            "enc": list(self.enclosure), "cites": list(self.cites),
        }

    def wire_bytes(self):
        return len(json.dumps(self.to_json(), separators=(",", ":")).encode())


class Header:
    """Fixed-size channel head. Overwritten in place; never appended. R5."""

    def __init__(self, root, ttl, last_build=0, u=0, auc=0.0):
        self.root = root
        self.ttl = ttl
        self.last_build = last_build
        self.u = u
        self.auc = auc

    def to_json(self):
        return {"root": self.root, "ttl": self.ttl, "lastBuildDate": self.last_build,
                "U": self.u, "AUC": self.auc}


class Store:
    """Cold content-addressed store plus the git/1 archive of evicted items.

    The archive is append-only and content-addressed: re-archiving an item is a
    no-op, which is what makes eviction idempotent.
    """

    def __init__(self):
        self._blobs = {}
        self._archive = {}

    def put(self, enclosure):
        self._blobs.setdefault(enclosure.digest, enclosure)
        return enclosure.ref()

    def get(self, digest):
        try:
            return self._blobs[digest]
        except KeyError:
            raise ChannelError("missing_enclosure")

    def archive(self, item):
        self._archive.setdefault(item.guid, item)
        return item.guid

    def archived(self, guid):
        return guid in self._archive

    def root_of(self, guids):
        body = "".join(sorted(guids)).encode()
        return hashlib.blake2s(b"git1-root\0" + body).hexdigest()


class HotChannel:
    """R1: no inline heavy blob. R2: size bound, base, refuted keys. R3: evict to git/1."""

    def __init__(self, name, store, cap=CAP_BYTES, ttl=330):
        self.name = name
        self.store = store
        self.cap = cap
        self.header = Header(root=None, ttl=ttl)
        self.base = None
        self.refuted = set()
        self.items = []

    def set_base(self, item):
        self.base = item
        self._recompute()

    def refute(self, key):
        self.refuted.add(tuple(key))

    def refuted_keys(self):
        return set(self.refuted)

    def append(self, item, enclosure):
        if enclosure.ref() != item.enclosure:
            raise ChannelError("enclosure_mismatch")
        self.store.put(enclosure)
        self.items.append(item)
        self._recompute()
        return item.guid

    def _size(self):
        head = len(json.dumps(self.header.to_json(), separators=(",", ":")).encode())
        base = self.base.wire_bytes() if self.base else 0
        keys = len(json.dumps(sorted(self.refuted), separators=(",", ":")).encode())
        return head + base + keys + sum(i.wire_bytes() for i in self.items)

    def _recompute(self):
        self.header.root = self.store.root_of(
            ([self.base.guid] if self.base else []) + [i.guid for i in self.items]
        )
        while self.items and self._size() > self.cap:
            self.store.archive(self.items.pop(0))  # R3: anchored before it leaves
        if self._size() > self.cap:
            raise ChannelError("over_cap")  # base alone exceeds the frontier

    def size(self):
        return self._size()

    def evicted(self):
        return [g for g in self.store._archive if self.store.archived(g)]
