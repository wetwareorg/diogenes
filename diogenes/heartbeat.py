"""Constant heartbeat. R5, R6.

A tick is a pull on a fixed period. When the root has not moved the reply is
`same`, nothing is appended, and no commit is counted: the only write is an
in-place overwrite of the channel header. Silence is counted in ticks, not in
bytes, and k missed ticks make a lane reassignable without touching its trace.
"""
from .sync import same


class Tick:
    def __init__(self, n, reply, appended, commits, reassigned=None):
        self.n = n
        self.reply = reply
        self.appended = appended
        self.commits = commits
        self.reassigned = reassigned

    @property
    def idle(self):
        return self.appended == 0 and self.commits == 0


class HeartbeatPoller:
    """R5: unchanged root -> 0 appended bytes, 0 counted commits, header in place."""

    def __init__(self, channel, ttl=None, postage_ok=True):
        self.channel = channel
        self.ttl = channel.header.ttl if ttl is None else ttl
        self.postage_ok = postage_ok
        self.root = None
        self.trace = bytearray()
        self.commits = 0
        self.ticks = 0

    def tick(self, now):
        if not self.postage_ok:
            from .channel import ChannelError
            raise ChannelError("bad_stamp")
        self.ticks += 1
        root = self.channel.header.root
        if root == self.root:
            self.channel.header.last_build = now  # in place; size is unchanged
            return Tick(self.ticks, same(), appended=0, commits=0)
        self.root = root
        return Tick(self.ticks, {"type": "have", "root": root}, appended=0, commits=0)


class SilenceWatchdog:
    """R6: k missed ticks -> stalled and reassignable, with nothing written."""

    def __init__(self, k):
        self.k = k
        self.silent = {}
        self.reassigned = []

    def beat(self, lane):
        self.silent[lane] = 0

    def miss(self, lane):
        self.silent[lane] = self.silent.get(lane, 0) + 1
        if self.silent[lane] >= self.k and lane not in self.reassigned:
            self.reassigned.append(lane)
            return lane
        return None

    def stalled(self, lane):
        return lane in self.reassigned
