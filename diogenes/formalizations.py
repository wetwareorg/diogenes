"""Code formalizations, cited from GitHub and restated so diogenes reads none of
them at run time. Each one is pinned to a commit. What is taken is the rule the
code enforces; the search that wraps it is declined.

Pins
    Valdecy/pyMetaheuristic @ e44662c328e4
        pymetaheuristic/src/engines/hc.py
        HCEngine: has_population=False, family="trajectory". One point, no memory.
    UPocek/NatureInspiredAlgorithms @ 0a3f91005d30
        stochastic/tabu_search.py :: is_tabu
        immune/negative_selection_algorithm.py :: matches
    Jason2Brownlee/CleverAlgorithms @ 9b8bc4dee7fc
        src/algorithms/stochastic/tabu_search.rb :: is_tabu?

Taken
    is_tabu(permutation, tabu_list) forbids an edge for as long as the list holds
    it, and generate_candidate rejects a move the list names. That is R9: a
    refuted key is not offered again, and it is remembered. The difference is
    tenure. A tabu list expires, because its only job is to stop a trajectory
    repeating itself. An extinction does not expire, because a refutation is a
    result, not a move.

    matches(vector, self_dataset, minimum_distance) keeps the self set and
    generates only what fails to match it. That is the complement diogenes
    already stores: the frontier is what remains after the refuted set is
    removed, and the refuted set is the part a reader can ask about.

Declined
    HCEngine keeps no population and no candidates, so it cannot say what it has
    ruled out. R10 names that failure.

    tabu_search and search keep a best and replace it whenever a candidate costs
    less. The forbidden list only steers the walk; the keep-or-discard is still a
    climber's. diogenes records a verdict it did not make. It does not compare
    costs, so neither function is called.
"""
PINS = {
    "hc": "https://github.com/Valdecy/pyMetaheuristic/blob/e44662c328e40431a5ec52c7ffa3dd5547e655ed/pymetaheuristic/src/engines/hc.py",
    "tabu": "https://github.com/UPocek/NatureInspiredAlgorithms/blob/0a3f91005d30ad0fdaaf081496da3830b7767183/stochastic/tabu_search.py",
    "detectors": "https://github.com/UPocek/NatureInspiredAlgorithms/blob/0a3f91005d30ad0fdaaf081496da3830b7767183/immune/negative_selection_algorithm.py",
    "tabu_rb": "https://github.com/Jason2Brownlee/CleverAlgorithms/blob/9b8bc4dee7fcc6e54538238393d59756907052bd/src/algorithms/stochastic/tabu_search.rb",
}


def is_tabu(permutation, tabu_list):
    """Restated from tabu_search.py. True when a forbidden edge is present."""
    edges = {(permutation[i], permutation[(i + 1) % len(permutation)]) for i in range(len(permutation))}
    return any(tuple(forbidden) in edges for forbidden in tabu_list)


def matches(vector, dataset, minimum_distance, distance):
    """Restated from negative_selection_algorithm.py. True on any near neighbour."""
    return any(distance(vector, pattern) <= minimum_distance for pattern in dataset)
