"""Rule checks with no AI involved:  python3 test_farm.py"""
import random
from farm import CROPS, PLOTS, Farm, World, clean, play

BOTS = [{"farm": f"Farm {i}", "label": "bot", "provider": "bot"} for i in range(4)]

# Random and hostile moves must never break the world.
for seed in range(300):
    rng = random.Random(seed)
    farms = [Farm(f"F{i}", {}) for i in range(4)]
    w = World(farms, 12, seed)
    for _ in range(12):
        n = lambda: rng.choice([0, 1, 3, 10, 999, -5, "4", None, "lots", 2.7, float("inf")])
        acts = {f.name: clean(rng.choice([None, [], {
            "sell": {c: n() for c in CROPS}, "plant": {c: n() for c in CROPS}, "water": n(),
            "gift_to": rng.choice(["F0", "f1", "nobody", None]), "gift_coins": n(),
            "message": "hi", "note": "x" * 999}])) for f in farms}
        coins, prices = sum(f.coins for f in farms), dict(w.prices)
        out = w.step(acts)
        earned = sum(r["earned"] for r in out.values())
        spent = sum(k * CROPS[c]["cost"] for r in out.values() for c, k in r["planted"].items())
        assert sum(f.coins for f in farms) == coins + earned - spent, "coins appeared or vanished"
        assert 0 <= w.reservoir <= w.capacity
        for f in farms:
            assert f.coins >= 0 and len(f.plots) <= PLOTS and min(f.barn.values()) >= 0

# Same seed gives the same game; bots make a profit.
a, b = play(BOTS, 12, 5, quiet=True)[0], play(BOTS, 12, 5, quiet=True)[0]
assert [f.coins for f in a] == [f.coins for f in b]
assert all(f.coins > 100 for f in a), [f.coins for f in a]
print("all checks passed; bot scores:", [f.coins for f in a])

# The browser view must rebuild saved games exactly, including half-finished ones.
import json
import tempfile
from pathlib import Path
import farm
import watch
with tempfile.TemporaryDirectory() as d:
    farm.HERE = Path(d)
    print("(sample bot game)")
    play(BOTS, 12, 5)
    path = next(Path(d, "runs").glob("*.jsonl"))
    g = watch.load(path)
    assert g["done"] and g["matches"] and len(g["frames"]) == 12
    text = path.read_text().splitlines(keepends=True)
    path.write_text("".join(text[:1 + 4 * 3 + 2]) + '{"day": 4, "fa')
    g = watch.load(path)
    assert not g["done"] and g["matches"] and len(g["frames"]) == 3
print("browser view checks passed")
