"""Rule checks with no AI involved:  python3 test_saboteur.py"""
import json
import tempfile
from collections import Counter
from pathlib import Path

import saboteur
import view
from saboteur import PLACES, Village, match, play, tidy

MASKS = json.loads((Path(__file__).parent / "masks.json").read_text())
BOTS = [{"label": "SECRET-MODEL", "provider": "bot"} for _ in range(6)]

# Whole games: they always end, exactly one person is guilty, and the winner is right.
wins = Counter()
for seed in range(2000):
    winner, v = play(BOTS, MASKS, saboteur.DAYS, seed, quiet=True)
    wins[winner] += 1
    bad = [n for n, _, s in v.reveal if s]
    assert len(bad) == 1 and v.day <= 4
    assert (winner == "village") == (bad[0] in [n for n, _ in v.gone])
a, b = (play(BOTS, MASKS, 4, 9, quiet=True)[1] for _ in range(2))
assert a.talk == b.talk and a.votes == b.votes, "same seed must give the same bot game"

# Nobody is told a secret, and every "for certain" hint is true.
for seed in range(300):
    v = Village(BOTS, MASKS, 4, seed)
    guilty = v.saboteur.name
    for v.day in range(1, 5):
        where, broken = v.work({n: v.rng.choice(list(PLACES)) for n in v.names()})
        assert where[guilty] == broken
        for p in v.people:
            text = v.view(p) + v.rules(p)
            assert "SECRET-MODEL" not in text, "the AI behind a mask leaked"
            assert ("you are the saboteur" in v.rules(p)) == p.saboteur
            for line in v.view(p).splitlines():
                if "cannot be the saboteur" in line:
                    assert guilty not in line
                if "it must be" in line:
                    assert guilty in line

# Votes: ties, self-votes and unknown names.
v = Village(BOTS, MASKS, 4, 1)
a, b, c, *_ = v.names()
assert v.count({a: b, b: a})[1] is None
assert v.count({a: a, b: "nobody", c: ""})[1] is None
d, e, f = _
assert v.count({a: c, b: c, d: c, e: a, f: a})[1] is None, "3 of 6 is not more than half"
assert v.count({a: c, b: c, d: c, e: c, f: a})[1].name == c and c not in v.names()

# Messy model answers.
assert match("The BAKERY ", PLACES) == "Bakery" and match(None, PLACES) == "" and match("Moon", PLACES) == ""
assert tidy(' "Hello\n there." ') == "Hello there." and len(tidy("word " * 500)) <= 321

# Saved games can be read back, even half-written.
with tempfile.TemporaryDirectory() as d:
    saboteur.HERE = Path(d)
    play(BOTS, MASKS, 4, 3)
    path = next(Path(d, "runs").glob("*.jsonl"))
    assert view.load(path)["done"]
    path.write_text(path.read_text()[:-20])
    assert not view.load(path)["done"]
print("\nall checks passed; bot games won:", dict(wins))
