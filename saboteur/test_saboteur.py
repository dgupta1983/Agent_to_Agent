"""Rule checks with no AI involved:  python3 test_saboteur.py"""
import json
import tempfile
from collections import Counter
from pathlib import Path

import saboteur
import view
from saboteur import PLACES, Village, cast_list, match, play, tidy

HERE = Path(__file__).parent
MASKS = json.loads((HERE / "masks.json").read_text())
BOTS = [{"label": "SECRET-MODEL", "provider": "bot"} for _ in range(6)]


def refused(entries):
    try:
        cast_list(entries)
    except SystemExit:
        return True


# One AI plays at most two villagers, however the file is written.
AI = {"label": "A", "provider": "x", "model": "m"}
assert len(cast_list([{**AI, "villagers": 2}, {**AI, "model": "n"}])) == 3
assert refused([{**AI, "villagers": 3}]) and refused([{**AI, "villagers": 0}])
assert refused([{**AI, "villagers": 2}, {**AI, "label": "B"}]) and refused([AI, AI, AI])
assert 3 <= len(cast_list(json.loads((HERE / "players.json").read_text()))) <= len(MASKS)

# Whole games: they always end, roles never change, and the winner is right.
wins, by_number = Counter(), {}
for seed in range(3000):
    winner, v = play(BOTS, MASKS, saboteur.DAYS, seed, quiet=True)
    bad = [p for p in v.cast if p.saboteur]
    out = [p for p, _ in v.gone]
    assert v.day <= saboteur.DAYS
    assert (winner == "peace") == (not bad)
    assert (winner == "village") == (bool(bad) and all(p in out for p in bad))
    wins[winner] += 1
    by_number.setdefault(len(bad), Counter())[winner] += 1
a, b = (play(BOTS, MASKS, 4, 9, quiet=True)[1] for _ in range(2))
assert a.talk == b.talk and a.votes == b.votes, "same seed must give the same bot game"
try:
    a.set_roles({})
    raise AssertionError("roles were changed during a game")
except RuntimeError:
    pass

# Nobody is told a secret, and every "for certain" hint is true, with any number of saboteurs.
for seed in range(600):
    v = Village(BOTS, MASKS, 4, seed)
    v.set_roles({n: i < 1 + seed % 6 for i, n in enumerate(v.rng.sample(v.names(), 6))})
    guilty = {p.name for p in v.saboteurs()}
    for v.day in range(1, 5):
        where, broken = v.work({n: v.rng.choice(list(PLACES)) for n in v.names()})
        assert set(broken) == {where[n] for n in v.names() if n in guilty}
        for p in v.people:
            assert "SECRET-MODEL" not in v.view(p) + v.rules(p), "the AI behind a mask leaked"
            assert ("cannot change: SABOTEUR" in v.rules(p)) == p.saboteur
            for line in v.view(p).splitlines():
                named = {n for n in v.everyone if n in line}
                if "cannot be saboteurs" in line:
                    assert not named & guilty
                if "it must be" in line:
                    assert named and named <= guilty
                if "At least one of these" in line:
                    assert named & guilty
        if len(v.people) > 2:  # send someone away each day, so hints also hold after that
            gone = v.rng.choice(v.names())
            v.count({n: gone for n in v.names()})
            if not v.saboteurs():
                break

# Votes: ties, self-votes, unknown names, and more than half.
v = Village(BOTS, MASKS, 4, 1)
a, b, c, d, e, f = v.names()
assert v.count({a: b, b: a})[1] is None
assert v.count({a: a, b: "nobody", c: ""})[1] is None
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
print("\nall checks passed; bot games:", dict(wins))
for n in sorted(by_number):
    print(f"  {n} saboteurs: {dict(by_number[n])}")
