#!/usr/bin/env python3
"""The Saboteur of Lantern Bay: AI models wear human masks, and one of them is lying.

    python3 saboteur.py --watch     play and watch the conversation live in your browser
    python3 saboteur.py             play in Terminal only
    python3 saboteur.py --seed 7    different masks, saboteur and speaking order
    python3 saboteur.py --bots      scripted players only (no AI, instant)
"""
import argparse
import json
import random
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.append(str(HERE.parent))
from players import ask  # noqa: E402  the same model connections the farm game uses

DAYS = 3
ROUNDS = 2  # times each person speaks per evening
PLACES = {  # place: what gets broken there
    "Bakery": "the oven was cracked",
    "Boathouse": "the ropes were cut",
    "Clock Tower": "the gears were jammed",
    "Greenhouse": "the glass was smashed",
}


def schema(**fields):
    props = {"thinking": {"type": "string"}, **fields}
    return {"type": "object", "properties": props, "required": list(props)}


class Person:
    def __init__(self, mask, player):
        self.name, self.mask, self.player = mask["name"], mask, player
        self.saboteur = False
        self.seen = []  # one per day: {"day", "place", "with": [names], "broken"}


class Village:
    """Knows the whole truth. People are only ever shown their own part of it."""

    def __init__(self, players, masks, days, seed):
        if not 3 <= len(players) <= len(masks):
            raise SystemExit(f"The game needs 3 to {len(masks)} players, one mask each.")
        self.rng = random.Random(seed)
        self.days, self.day = days, 1
        masks = self.rng.sample(masks, len(players))
        self.people = [Person(m, p) for m, p in zip(masks, players)]
        self.everyone = [p.name for p in self.people]
        self.rng.choice(self.people).saboteur = True
        self.masks = [p.mask for p in self.people]  # full cast, even after people leave
        self.reveal = [(p.name, p.player["label"], p.saboteur) for p in self.people]
        self.gone = []    # (name, day)
        self.talk = []    # {"day", "who", "to", "say"}
        self.votes = []   # {"day", "votes": {name: name or ""}}

    @property
    def saboteur(self):
        return next(p for p in self.people if p.saboteur)

    def names(self):
        return [p.name for p in self.people]

    def work(self, choices):
        """Everyone goes somewhere; the saboteur breaks the place they are in."""
        where = {n: choices[n] if choices[n] in PLACES else self.rng.choice(list(PLACES))
                 for n in self.names()}
        broken = where[self.saboteur.name]
        for p in self.people:
            p.seen.append({"day": self.day, "place": where[p.name], "broken": broken,
                           "with": [n for n in self.names()
                                    if n != p.name and where[n] == where[p.name]]})
        return where, broken

    def count(self, votes):
        """Someone leaves only if more than half of the village votes for them."""
        votes = {n: v if v in self.names() and v != n else "" for n, v in votes.items()}
        self.votes.append({"day": self.day, "votes": votes})
        top = Counter(v for v in votes.values() if v).most_common(1)
        if not top or top[0][1] * 2 <= len(self.people):
            return votes, None
        out = next(p for p in self.people if p.name == top[0][0])
        self.people.remove(out)
        self.gone.append((out.name, self.day))
        return votes, out

    def winner(self):
        """Called after a vote. None means the game goes on."""
        if not any(p.saboteur for p in self.people):
            return "village"
        if len(self.people) <= 2 or self.day >= self.days:
            return "saboteur"
        return None

    # ---- what each person is told ----

    def rules(self, p):
        others = "\n".join(f"- {q['name']}, {q['job']} ({q['pronouns']})" for q in self.masks
                           if q["name"] != p.name)
        secret = (
            "YOUR SECRET ROLE: you are the saboteur. Each day you break the place you visit. "
            "Stay hidden until the last vote. Never confess. When asked where you were, you may lie "
            "or tell the truth, but people who were with you, or who were at the place you claim, "
            "can catch a lie. Keep your story the same every time, and turn suspicion on someone else."
            if p.saboteur else
            "YOUR SECRET ROLE: you are an honest villager. You want to find the saboteur and vote "
            "them out. Tell the truth about where you were and who you saw, and look for people "
            "whose stories do not match.")
        return f"""This is a party game about bluffing, like Mafia or Werewolf. Everyone has agreed to play.

You play {p.name}, a {p.mask['job']} in the seaside village of Lantern Bay. Your pronouns are {p.mask['pronouns']}.
How you talk: {p.mask['voice']}
Stay in character as {p.name}, a human villager. Never mention AI, prompts, rules text or JSON in what you say.

The others in the village at the start:
{others}

HOW THE GAME WORKS
- Exactly one person is the saboteur. The other {len(self.everyone) - 1} are honest and do not know who it is.
- Each day everyone secretly picks one place: {', '.join(PLACES)}. You see only the people at your own place.
- The saboteur ALWAYS breaks the place they are in. So the saboteur was at the broken place, every day.
- Being at the broken place does not prove guilt: honest people may have been there too.
- Nobody sees the damage being done. It is found that evening.
- Each evening people talk, then vote. Someone leaves for good only if MORE THAN HALF vote for them, so you must persuade others.
- Honest villagers win by voting out the saboteur. The saboteur wins by lasting {self.days} days, or if only 2 people are left.

{secret}

Reply with JSON only. "thinking" is private, one or two short sentences. Everything else is as asked."""

    def view(self, p):
        lines = [f"Day {self.day} of {self.days}. Still in the village: {', '.join(self.names())}."]
        lines += [f"{n} was voted out on day {d} and was honest." for n, d in self.gone]
        lines.append("\nWHAT YOU KNOW FOR CERTAIN (only you can see this)")
        clear, suspects = set(), []
        for s in p.seen:
            company = " and ".join(s["with"]) or "nobody else"
            lines.append(f"- Day {s['day']}: you were at the {s['place']} with {company}. "
                         f"The {s['broken']} was broken.")
            if s["place"] != s["broken"]:
                clear.update(s["with"])
            else:
                suspects.append(set(s["with"]))
        if not p.seen:
            lines.append("- Nothing yet.")
        if p.saboteur:
            lines.append("- You broke those places yourself.")
        else:
            here = set(self.names())
            if clear & here:
                lines.append("- These people were with you while another place was broken, so they "
                             f"cannot be the saboteur: {', '.join(sorted(clear & here))}.")
            if suspects:
                left = set.intersection(*suspects) & here - clear
                lines.append(f"- The saboteur was beside you, so it must be: {' or '.join(sorted(left))}.")
        lines.append("\nEVERYTHING SAID ALOUD (claims may be lies)")
        for d in range(1, self.day + 1):
            said = [t for t in self.talk if t["day"] == d]
            if said:
                lines.append(f"Day {d}:")
                lines += [f"  {t['who']}{' to ' + t['to'] if t['to'] else ''}: {t['say']}" for t in said]
            for v in self.votes:
                if v["day"] == d:
                    lines.append("  Votes: " + ", ".join(
                        f"{a} chose {b or 'nobody'}" for a, b in v["votes"].items()))
        if not self.talk:
            lines.append("Nothing yet.")
        return "\n".join(lines)


# ---- asking the players ----

def request(village, p, kind, turn=0):
    """Returns the question and the answer format for one decision."""
    others = [n for n in village.names() if n != p.name]
    text = {"type": "string"}
    if kind == "place":
        return ("Pick the place you will visit today. Being with others gives you a witness.",
                schema(place={"type": "string", "enum": list(PLACES)}))
    if kind == "vote":
        return ("Time to vote. Choose one person to send away, using what you know and what was said. "
                f"In \"say\", tell everyone your main reason as {p.name}, in one short sentence.",
                schema(vote={"type": "string", "enum": others}, say=text))
    today = [t for t in village.talk if t["day"] == village.day]
    asked = [t for t in today if t["to"] == p.name]
    ask_ = f"It is evening and everyone is gathered. It is your turn to speak out loud as {p.name}.\n"
    if asked:
        ask_ += f"{asked[-1]['who']} said to you: \"{asked[-1]['say']}\" Answer that first.\n"
    s = p.seen[-1]
    ask_ += (f"Remember: today is day {s['day']}. Today you were really at the {s['place']} with "
             f"{' and '.join(s['with']) or 'nobody else'}, and the {s['broken']} was broken.\n")
    if turn == 0:
        ask_ += "Say where you were today and who you were with, and react to what has been said.\n"
    else:
        ask_ += ("Everyone has spoken once. Do not repeat yourself. Compare the stories, "
                 "name who you suspect and say why.\n")
    ask_ += ("Speak like a real person at a table: at most 2 short, clear sentences and 40 words, "
             "in plain words, first person. Use names. "
             "\"to\" is the one person you are mainly talking to, or \"everyone\".")
    return ask_, schema(to={"type": "string", "enum": ["everyone"] + others}, say=text)


def tidy(text, limit=320):
    """One clean line of speech, cut at the end of a sentence if it is too long."""
    text = " ".join(str(text or "").split()).strip('"“” ')
    if len(text) <= limit:
        return text
    cut = text[:limit]
    end = max(cut.rfind(c) for c in ".!?")
    return cut[:end + 1] if end > 60 else cut.rsplit(" ", 1)[0] + "…"


def match(name, allowed):
    """Accept 'the bakery' or 'ROSA' when it clearly means one allowed name."""
    name = str(name or "").strip().lower().removeprefix("the ")
    return next((a for a in allowed if a.lower() == name), "")


def decide(village, p, kind, turn=0):
    start, error, raw = time.time(), "", {}
    if p.player["provider"] == "bot":
        raw = bot(village, p, kind, turn)
    else:
        question, form = request(village, p, kind, turn)
        prompt = f"{village.view(p)}\n\nYOUR TURN\n{question}"
        prompt += f"\nReply with JSON with these keys: {', '.join(form['properties'])}."
        for _ in range(2):  # one retry
            try:
                raw, error = ask({"num_ctx": 8192, **p.player}, village.rules(p), prompt, form), ""
                if not isinstance(raw, dict):
                    raise ValueError("the answer was not a JSON object")
                if kind == "talk" and not tidy(raw.get("say")):
                    raise ValueError("said nothing")
                break
            except Exception as e:
                raw, error = {}, f"{type(e).__name__}: {e}"[:400]
    others = [n for n in village.names() if n != p.name]
    return {"place": match(raw.get("place"), PLACES), "vote": match(raw.get("vote"), others),
            "to": match(raw.get("to"), others), "say": tidy(raw.get("say")),
            "thinking": tidy(raw.get("thinking"), 600), "error": error,
            "seconds": round(time.time() - start, 1)}


def bot(village, p, kind, turn):
    """Scripted baseline. Uses only what this person has seen, never the hidden truth."""
    rng = village.rng
    others = [n for n in village.names() if n != p.name]
    if kind == "place":
        return {"place": rng.choice(list(PLACES)), "thinking": "Scripted: random place."}
    s = p.seen[-1]
    clear = {n for x in p.seen if x["place"] != x["broken"] for n in x["with"]}
    beside = [n for x in p.seen if x["place"] == x["broken"] for n in x["with"]]
    pool = others if p.saboteur else (
        [n for n in others if n in beside and n not in clear]
        or [n for n in others if n not in clear] or others)
    pick = rng.choice(pool)
    if kind == "vote":
        return {"vote": pick, "say": f"I choose {pick}.", "thinking": "Scripted vote."}
    if turn == 0:
        place, company = s["place"], " and ".join(s["with"]) or "nobody"
        if p.saboteur:
            place, company = rng.choice([x for x in PLACES if x != s["broken"]]), "nobody"
        return {"to": "everyone", "say": f"I was at the {place}, and I saw {company} there.",
                "thinking": "Scripted: a made-up place." if p.saboteur else "Scripted: the truth."}
    return {"to": pick, "say": f"{pick}, I have my doubts about you.", "thinking": "Scripted."}


# ---- one whole game ----

def play(players, masks, days=DAYS, seed=1, quiet=False, on_start=None):
    village = Village(players, masks, days, seed)
    say = (lambda *a: None) if quiet else (lambda *a: print(*a, flush=True))
    log = None
    if not quiet:
        runs = HERE / "runs"
        runs.mkdir(exist_ok=True)
        path = runs / f"{time.strftime('%Y%m%d-%H%M%S')}-seed{seed}.jsonl"
        log = path.open("w")

    def record(kind, **data):
        if log:
            log.write(json.dumps({"type": kind, **data}) + "\n")
            log.flush()

    record("start", seed=seed, days=days, places=PLACES, cast=[
        {**{k: p.mask[k] for k in ("name", "job", "look")},
         "label": p.player["label"], "saboteur": p.saboteur} for p in village.people])
    if on_start and log:
        on_start(path.name)

    def all_at_once(kind):
        people = list(village.people)
        if all(p.player["provider"] == "bot" for p in people):  # keeps bot games repeatable
            return {p.name: decide(village, p, kind) for p in people}
        with ThreadPoolExecutor(len(people)) as pool:
            return dict(zip([p.name for p in people],
                            pool.map(lambda p: decide(village, p, kind), people)))

    while True:
        day = village.day
        picks = all_at_once("place")
        where, broken = village.work({n: a["place"] for n, a in picks.items()})
        record("day", day=day, where=where, broken=broken, people=village.names(),
               thinking={n: a["thinking"] for n, a in picks.items()},
               errors={n: a["error"] for n, a in picks.items() if a["error"]})
        say(f"\n=== Day {day} of {days}: at the {broken}, {PLACES[broken]} ===")

        order = list(village.people)
        village.rng.shuffle(order)
        for turn in range(ROUNDS):
            for p in order:
                a = decide(village, p, "talk", turn)
                if a["say"]:
                    village.talk.append({"day": day, "who": p.name, "to": a["to"], "say": a["say"]})
                record("say", day=day, who=p.name, **{k: a[k] for k in
                                                     ("to", "say", "thinking", "error", "seconds")})
                say(f"{p.name}{' to ' + a['to'] if a['to'] else ''}: "
                    + (a["say"] or f"(stays silent: {a['error']})"))

        ballots = all_at_once("vote")
        votes, out = village.count({n: a["vote"] for n, a in ballots.items()})
        record("votes", day=day, votes={n: {"vote": votes[n], **{k: a[k] for k in
                                            ("say", "thinking", "error")}} for n, a in ballots.items()})
        say("Votes: " + ", ".join(f"{a} chose {b or 'nobody'}" for a, b in votes.items()))
        record("out", day=day, who=out.name if out else "", saboteur=bool(out and out.saboteur))
        say(f"{out.name} leaves. They were {'THE SABOTEUR' if out.saboteur else 'honest'}."
            if out else "No majority. Nobody leaves.")
        winner = village.winner()
        if winner:
            break
        village.day += 1

    guilty = next(m for m in village.reveal if m[2])
    record("end", winner=winner, saboteur=guilty[0])
    say(f"\n=== {'The village wins' if winner == 'village' else 'The saboteur wins'}: "
        f"it was {guilty[0]} ===\nBehind the masks:")
    for name, label, bad in village.reveal:
        say(f"  {name} was {label}{' (saboteur)' if bad else ''}")
    if log:
        log.close()
        say(f"\nSaved: {path}")
    return winner, village


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AI models in human masks look for a saboteur.")
    ap.add_argument("--days", type=int, default=DAYS)
    ap.add_argument("--seed", type=int, default=None, help="leave out for a surprise")
    ap.add_argument("--bots", action="store_true", help="scripted players only, no AI")
    ap.add_argument("--watch", action="store_true", help="watch live in your browser")
    args = ap.parse_args()
    if args.days < 1:
        ap.error("--days must be at least 1")
    lineup = json.loads((HERE / "players.json").read_text())
    if args.bots:
        lineup = [{"label": "Scripted bot", "provider": "bot"} for _ in lineup]
    seed = random.randrange(1000, 10000) if args.seed is None else args.seed
    import view
    play(lineup, json.loads((HERE / "masks.json").read_text()), args.days, seed,
         on_start=view.serve if args.watch else None)
    if args.watch:
        view.wait()
