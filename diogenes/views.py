"""Read-only projections. R8: a view is never read back.

Both functions return text and take no store, so neither can write. The RSS
projection is a printout for a reader that speaks RSS 2.0; the TSV projection is
the popper results table. Neither is an input to anything in this package.
"""
from xml.sax.saxutils import escape


def to_rss(channel, now_rfc822):
    """RSS 2.0 view of one hot channel. Read-only by construction."""
    h = channel.header
    items = []
    for i in channel.items:
        cats = "".join(f"      <category>{escape(c)}</category>\n" for c in i.category)
        digest, length = i.enclosure
        items.append(
            "    <item>\n"
            f"      <guid isPermaLink=\"false\">{i.guid}</guid>\n"
            f"      <title>{escape(str(i.key))}</title>\n"
            f"{cats}"
            f"      <enclosure url=\"cas:{digest}\" length=\"{length}\" type=\"application/octet-stream\" />\n"
            "    </item>"
        )
    body = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<rss version=\"2.0\">\n"
        "  <channel>\n"
        f"    <title>{escape(channel.name)}</title>\n"
        f"    <lastBuildDate>{escape(str(now_rfc822))}</lastBuildDate>\n"
        f"    <ttl>{h.ttl}</ttl>\n"
        + "\n".join(items) + "\n"
        "  </channel>\n</rss>\n"
    )
    return body


def to_tsv(channel):
    """popper results.tsv projection: one row per hot item, no prose."""
    rows = ["guid\trank\tkey\tvalues\tcategory"]
    for i in channel.items:
        key = "|".join(str(p) for p in i.key)
        vals = "|".join(str(v) for v in i.values)
        cats = "|".join(i.category)
        rows.append(f"{i.guid}\t{i.rank}\t{key}\t{vals}\t{cats}")
    return "\n".join(rows) + "\n"


def byte_len(text):
    return len(text.encode())
