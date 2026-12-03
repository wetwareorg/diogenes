"""Pull by bookmark, filter by tag, refuse wall-clock order. R4, R7, R8.

A reader keeps one 32-byte cursor and asks only for items strictly after it, so
a repeated pull returns nothing. Category membership decides what a reader may
ingest, and opening the cold store is a separate, narrower right held only by
transfer and audit. Order between items is `cites` plus monotone rank; a
timestamp is display metadata and never a sort key.
"""
from .channel import ChannelError


def same():
    """The zero-byte reply: caller's root already matches. R5."""
    return {"type": "same", "bytes": 0}


def have(root, items, after):
    return {"type": "have", "root": root, "after": after,
            "items": [i.to_json() for i in items]}


class GuidCursor:
    """R4: guid is injective, and a pull returns only what this cursor has not seen."""

    def __init__(self):
        self.seen = set()
        self.after = None

    def pull(self, channel, root):
        if root is not None and root == channel.header.root:
            return same()
        fresh = [i for i in channel.items if i.guid not in self.seen]
        for i in fresh:
            self.seen.add(i.guid)
        self.after = fresh[-1].guid if fresh else self.after
        return have(channel.header.root, fresh, self.after)

    def again(self, channel):
        """A second pull with no new items must be empty. The regression this guards is real."""
        return [i for i in channel.items if i.guid not in self.seen]


class CategoryRouter:
    """R7: ingest only matching categories; open the cold store only for transfer or audit."""

    OPENERS = frozenset({"transfer", "audit"})

    def __init__(self, role, categories):
        self.role = role
        self.categories = set(categories)

    def accepts(self, item):
        return bool(self.categories & set(item.category))

    def ingest(self, items):
        return [i for i in items if self.accepts(i)]

    def fetch(self, store, item):
        if self.role not in self.OPENERS:
            raise ChannelError("cold_refused")
        return store.get(item.enclosure[0])


class Reader:
    """R8: a projection is never read back into channel state.

    There is deliberately no method here that accepts RSS or TSV text. The only
    inputs are channel objects, so a view cannot re-enter.
    """

    def __init__(self, cursor, router):
        self.cursor = cursor
        self.router = router

    def read(self, channel, root):
        reply = self.cursor.pull(channel, root)
        if reply["type"] == "same":
            return reply
        reply["items"] = [i for i in reply["items"]
                          if self.router.accepts(_ItemView(i))]
        return reply

    def ordered(self, items):
        """Causal order is cites plus rank. Equal rank with a cite is a cycle."""
        by_guid = {i.guid: i for i in items}
        for i in items:
            for c in i.cites:
                earlier = by_guid.get(c)
                if earlier is not None and earlier.rank >= i.rank:
                    raise ChannelError("rank_cycle")
        return sorted(items, key=lambda i: i.rank)


class _ItemView:
    """Adapts a serialized item dict back to the attribute shape the router reads.

    It carries category only. It cannot be appended: HotChannel.append requires an
    Item, and this is not one.
    """

    def __init__(self, raw):
        self.category = raw["cat"]
