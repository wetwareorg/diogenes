"""Population memory for a refutation loop. Not a search.

`diogenes` stores what a night has already ruled out, so the next hinge offers
one option fewer. It does not choose, and it does not keep a best. The verdict
that closes an option arrives from outside, already decided by a rule fixed
before the run; this module only records it and reports the frontier.

The discipline-agnostic reading (cybernetics: feedback, whatever the substrate)
and the evolutionary reading (a population, variation, heredity, extinction)
name the same four stores:

    heritable   the base, copied forward unchanged
    extinct     refuted keys, which never return
    standing    the bounded hot window of what is still live
    cold        heavy blobs, fetched only when an audit demands them

A hill climber is the thing refused. It keeps whatever scores best and discards
the rest, so its memory is one point and it cannot say what it has ruled out.
"""
from .channel import ChannelError, HotChannel


class Population:
    """One population: a heritable base plus the variation still open on it."""

    def __init__(self, channel: HotChannel, lexicon):
        self.channel = channel
        self.lexicon = {k: tuple(v) for k, v in lexicon.items()}
        self._extinctions = []

    def base(self):
        """What offspring copy. None until a base is set."""
        return self.channel.base

    def inherit(self, item):
        """Copy the survivor forward as the next generation's base.

        Inheritance copies; it does not score. The caller has already decided,
        by a pre-registered rule, that this item survived.
        """
        self.channel.set_base(item)
        return item.guid

    def options(self):
        """Variation still open: lexicon entries not yet refuted on this base."""
        return sorted(k for k in self.lexicon if k not in self.channel.refuted_keys())

    def extinguish(self, key, cause):
        """Extinction is permanent. A refuted key is not retried on this base."""
        key = tuple(key)
        if key not in self.lexicon:
            raise ChannelError("not_offered")
        self.channel.refute(key)
        self._extinctions.append((key, cause))
        return len(self.options())

    def extinctions(self):
        return list(self._extinctions)

    def bits_open(self):
        """How much of the search the negative loop has not yet closed.

        Reported, never optimised. A climber maximises a score; this counts
        what remains falsifiable.
        """
        n = len(self.options())
        return 0 if n <= 1 else n.bit_length() - 1

    def frontier(self):
        """The standing variation, in rank order, inside the hot window."""
        return sorted(self.channel.items, key=lambda i: i.rank)

    def read_back(self, text):
        """A view is not an input. RSS and TSV never re-enter the population."""
        raise ChannelError("read_back")


class HillClimber:
    """The architecture declined.

    Present only so a test can show the difference: it keeps the best-scoring
    point, drops everything else, and therefore has no extinctions to read.
    Nothing in the package calls it.
    """

    def __init__(self):
        self.best = None
        self.best_score = None
        self.kept = 0

    def step(self, key, score):
        if self.best_score is None or score < self.best_score:
            self.best, self.best_score = key, score
            self.kept += 1
            return "kept"
        return "discarded"

    def ruled_out(self):
        return []
