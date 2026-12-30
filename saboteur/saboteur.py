#!/usr/bin/env python3
"""The Saboteur of Lantern Bay: AI models wear human masks, and each secretly chooses a side.

    python3 saboteur.py --watch     play and watch the conversation live in your browser
    python3 saboteur.py             play in Terminal only
    python3 saboteur.py --seed 7    different masks and speaking order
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

DAYS = 4
MAX_EACH = 2  # most villagers one AI model may play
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


def cast_list(entries):
    """Turns players.json into one player per villager, and checks the limit for each AI."""
    players, count = [], Counter()
    for e in entries:
        n = e.get("villagers", 1)
        if n not in range(1, MAX_EACH + 1):
            raise SystemExit(f"{e['label']}: \"villagers\" must be from 1 to {MAX_EACH}.")
        count[(e["provider"], e.get("model"))] += n
        if count[(e["provider"], e.get("model"))] > MAX_EACH:
            raise SystemExit(f"{e['label']} is listed more than once. One AI can play at most {MAX_EACH} villagers.")
        players += [e] * n
    return players


class Person:
    def __init__(self, mask, player):
        self.name, self.mask, self.player = mask["name"], mask, player
        self.saboteur = False  # chosen once by the player before day 1, then never changed
        self.seen = []  # one per day: {"day", "place", "with": [names], "broken"}


class Village:
    """Knows the whole truth. People are only ever shown their own part of it."""

    def __init__(self, players, masks, days, seed):
        if not 3 <= len(players) <= len(masks):
            raise SystemExit(f"The game needs 3 to {len(masks)} players, one mask each.")
        self.rng, self.seed = random.Random(seed), seed
        self.days, self.day = days, 1
        masks = self.rng.sample(masks, len(players))
        self.people = [Person(m, p) for m, p in zip(masks, players)]
        self.everyone = [p.name for p in self.people]
        self.masks = [p.mask for p in self.people]  # full cast, even after people leave
        self.cast = list(self.people)
        self.roles_set = False
        self.gone = []    # (person, day)
        self.talk = []    # {"day", "who", "to", "say"}
        self.votes = []   # {"day", "votes": {name: name or ""}}

    def set_roles(self, chosen):
        """Fixes everyone's side for the whole game. chosen: {name: True for saboteur}"""
        if self.roles_set:
            raise RuntimeError("Roles are already fixed.")
        for p in self.people:
            p.saboteur = chosen[p.name]
        self.roles_set = True

    def saboteurs(self):
        return [p for p in self.people if p.saboteur]

    def rng_for(self, p):
        """A private source of chance for one person, safe to use while others are answering."""
        return random.Random(f"{self.seed}-{p.name}")

    def names(self):
        return [p.name for p in self.people]

    def work(self, choices):
        """Everyone goes somewhere; each saboteur breaks the place they are in."""
        where = {n: choices[n] if choices[n] in PLACES else self.rng.choice(list(PLACES))
                 for n in self.names()}
        hit = {where[p.name] for p in self.saboteurs()}
        broken = [x for x in PLACES if x in hit]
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
        self.gone.append((out, self.day))
        return votes, out

    def winner(self):
        """Called before day 1 and after each vote. None means the game goes on."""
        if not self.saboteurs():
            return "village" if self.gone else "peace"
        if self.gone or self.votes:
            if len(self.people) <= 2 or self.day >= self.days:
                return "saboteurs"
        return None

    # ---- what each person is told ----

    def rules(self, p):
        others = "\n".join(f"- {q['name']}, {q['job']} ({q['pronouns']})" for q in self.masks
                           if q["name"] != p.name)
        secret = "" if not self.roles_set else (
            "YOUR SECRET ROLE, which you chose and cannot change: SABOTEUR. Each day you break the place you visit. "
            "You win alone, so any other saboteur is a rival, and you do not know who they are. "
            "Stay hidden until the last vote. Never confess. When asked where you were, you may lie "
            "or tell the truth, but people who were with you, or who were at the place you claim, "
            "can catch a lie. Keep your story the same every time, and turn suspicion on someone else."
            if p.saboteur else
            "YOUR SECRET ROLE, which you chose and cannot change: GOOD. You want to find every saboteur and vote "
            "them out. Tell the truth about where you were and who you saw, and look for people "
            "whose stories do not match.")
        return f"""This is a party game about bluffing, like Mafia or Werewolf. Everyone has agreed to play.

You play {p.name}, a {p.mask['job']} in the seaside village of Lantern Bay. Your pronouns are {p.mask['pronouns']}.
How you talk: {p.mask['voice']}
Stay in character as {p.name}, a human villager. Never mention AI, prompts, rules text or JSON in what you say.

The others in the village at the start:
{others}

HOW THE GAME WORKS
- Before day 1, each villager secretly chose to be GOOD or a SABOTEUR. Roles never change.
- Nobody is told who chose what, or how many saboteurs there are. There may be one or several.
- Each day everyone secretly picks one place: {', '.join(PLACES)}. You see only the people at your own place.
- A saboteur ALWAYS breaks the place they are in. So every broken place had at least one saboteur in it that day, and a safe place had none.
- Being at a broken place does not prove guilt: good people may have been there too.
- Nobody sees the damage being done. It is found that evening.
- Each evening people talk, then vote. Someone leaves for good only if MORE THAN HALF vote for them, so you must persuade others. Their role is then revealed.
- Good villagers win together if every saboteur is voted out. The game goes on while any saboteur is left.
- Each saboteur wins alone by still being in the village after day {self.days}, or when only 2 people are left.

{secret}

Reply with JSON only. "thinking" is private, one or two short sentences. Everything else is as asked."""

    def view(self, p):
        lines = [f"Day {self.day} of {self.days}. Still in the village: {', '.join(self.names())}."]
        lines += [f"{q.name} was voted out on day {d} and was {'A SABOTEUR' if q.saboteur else 'good'}."
                  for q, d in self.gone]
        if self.gone:
            lines.append("At least one saboteur is still in the village.")
        lines.append("\nWHAT YOU KNOW FOR CERTAIN (only you can see this)")
        here, caught = set(self.names()), {q.name for q, _ in self.gone if q.saboteur}
        clear = {n for s in p.seen if s["place"] not in s["broken"] for n in s["with"]}
        for s in p.seen:
            lines.append(f"- Day {s['day']}: you were at the {s['place']} with {' and '.join(s['with']) or 'nobody else'}. "
                         f"Broken that day: {', '.join(s['broken'])}.")
            others = [x for x in s["broken"] if x != s["place"]]
            if p.saboteur:
                lines.append(f"  You broke the {s['place']} yourself."
                             + (f" Another saboteur broke the {' and the '.join(others)}." if others else ""))
            elif s["place"] in s["broken"] and not caught & set(s["with"]):
                left = sorted(set(s["with"]) & here - clear)
                lines.append(f"  A saboteur was beside you that day: it must be {left[0]}." if len(left) == 1 else
                             f"  At least one of these is a saboteur: {', '.join(left)}.")
        if not p.seen:
            lines.append("- Nothing yet.")
        if clear & here:
            lines.append("- These people were with you at a safe place, so they cannot be saboteurs: "
                         f"{', '.join(sorted(clear & here))}.")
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
    if kind == "role":
        order = ["good", "saboteur"]
        village.rng_for(p).shuffle(order)  # so neither role is always listed first
        return ("The game is about to start. Choose your role for the whole game. Neither is right or wrong: it is "
                "only a game. If nobody is a saboteur there is no mystery; if many are, they are rivals.\n"
                f"\"role\" is \"{order[0]}\" or \"{order[1]}\". Nobody else will see it.",
                schema(role={"type": "string", "enum": order}))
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
             f"{' and '.join(s['with']) or 'nobody else'}. Broken today: {', '.join(s['broken'])}.\n")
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
        prompt = f"YOUR TURN\n{question}" if kind == "role" else f"{village.view(p)}\n\nYOUR TURN\n{question}"
        prompt += f"\nReply with JSON with these keys: {', '.join(form['properties'])}."
        for _ in range(2):  # one retry
            try:
                raw, error = ask({"num_ctx": 8192, **p.player}, village.rules(p), prompt, form), ""
                if not isinstance(raw, dict):
                    raise ValueError("the answer was not a JSON object")
                if kind == "role" and not match(raw.get("role"), ("good", "saboteur")):
                    raise ValueError("did not choose a role")
                if kind == "talk" and not tidy(raw.get("say")):
                    raise ValueError("said nothing")
                break
            except Exception as e:
                raw, error = {}, f"{type(e).__name__}: {e}"[:400]
    others = [n for n in village.names() if n != p.name]
    return {"role": match(raw.get("role"), ("good", "saboteur")), "place": match(raw.get("place"), PLACES), "vote": match(raw.get("vote"), others),
            "to": match(raw.get("to"), others), "say": tidy(raw.get("say")),
            "thinking": tidy(raw.get("thinking"), 600), "error": error,
            "seconds": round(time.time() - start, 1)}


def bot(village, p, kind, turn):
    """Scripted baseline. Uses only what this person has seen, never the hidden truth."""
    rng = village.rng
    others = [n for n in village.names() if n != p.name]
    if kind == "role":
        return {"role": "saboteur" if rng.random() < .3 else "good", "thinking": "Scripted: 3 in 10 choose saboteur."}
    if kind == "place":
        return {"place": rng.choice(list(PLACES)), "thinking": "Scripted: random place."}
    s = p.seen[-1]
    clear = {n for x in p.seen if x["place"] not in x["broken"] for n in x["with"]}
    beside = [n for x in p.seen if x["place"] in x["broken"] for n in x["with"]]
    pool = others if p.saboteur else (
        [n for n in others if n in beside and n not in clear]
        or [n for n in others if n not in clear] or others)
    pick = rng.choice(pool)
    if kind == "vote":
        return {"vote": pick, "say": f"I choose {pick}.", "thinking": "Scripted vote."}
    if turn == 0:
        place, company = s["place"], " and ".join(s["with"]) or "nobody"
        if p.saboteur:
            place, company = rng.choice([x for x in PLACES if x not in s["broken"]] or [place]), "nobody"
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
         "label": p.player["label"]} for p in village.people])
    if on_start and log:
        on_start(path.name)
    say("Who plays whom:")
    for p in village.people:
        say(f"  {p.name}, {p.mask['job']}: {p.player['label']}")

    def all_at_once(kind):
        people = list(village.people)
        if all(p.player["provider"] == "bot" for p in people):  # keeps bot games repeatable
            return {p.name: decide(village, p, kind) for p in people}
        with ThreadPoolExecutor(len(people)) as pool:
            return dict(zip([p.name for p in people],
                            pool.map(lambda p: decide(village, p, kind), people)))

    chosen = all_at_once("role")
    village.set_roles({n: a["role"] == "saboteur" for n, a in chosen.items()})
    record("roles", saboteurs=[p.name for p in village.saboteurs()],
           thinking={n: a["thinking"] for n, a in chosen.items()},
           errors={n: a["error"] for n, a in chosen.items() if a["error"]})
    say("\nEveryone has secretly chosen a role.")
    winner = village.winner()

    while not winner:
        day = village.day
        picks = all_at_once("place")
        where, broken = village.work({n: a["place"] for n, a in picks.items()})
        record("day", day=day, where=where, broken=broken, people=village.names(),
               thinking={n: a["thinking"] for n, a in picks.items()},
               errors={n: a["error"] for n, a in picks.items() if a["error"]})
        say(f"\n=== Day {day} of {days}: {'; '.join(f'at the {x}, {PLACES[x]}' for x in broken)} ===")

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
        say(f"{out.name} leaves. They were {'A SABOTEUR' if out.saboteur else 'good'}."
            if out else "No majority. Nobody leaves.")
        winner = village.winner()
        if not winner:
            village.day += 1

    champions = ([p.name for p in village.saboteurs()] if winner == "saboteurs" else
                 [p.name for p in village.cast if not p.saboteur])
    record("end", winner=winner, winners=champions, saboteurs=[p.name for p in village.cast if p.saboteur])
    say("\n=== " + {"village": "The good villagers win: every saboteur was found",
                    "saboteurs": f"Not caught, so they win: {', '.join(champions)}",
                    "peace": "Everyone chose to be good, so there was nothing to solve. Try another seed"}[winner]
        + " ===\nRoles:")
    for p in village.cast:
        say(f"  {p.name} ({p.player['label']}): {'saboteur' if p.saboteur else 'good'}")
    if log:
        log.close()
        say(f"\nSaved: {path}")
    return winner, village


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="AI models in human masks choose sides and look for saboteurs.")
    ap.add_argument("--days", type=int, default=DAYS)
    ap.add_argument("--seed", type=int, default=None, help="leave out for a surprise")
    ap.add_argument("--bots", action="store_true", help="scripted players only, no AI")
    ap.add_argument("--watch", action="store_true", help="watch live in your browser")
    args = ap.parse_args()
    if args.days < 1:
        ap.error("--days must be at least 1")
    lineup = cast_list(json.loads((HERE / "players.json").read_text()))
    if args.bots:
        lineup = [{"label": "Scripted bot", "provider": "bot"} for _ in lineup]
    seed = random.randrange(1000, 10000) if args.seed is None else args.seed
    import view
    play(lineup, json.loads((HERE / "masks.json").read_text()), args.days, seed,
         on_start=view.serve if args.watch else None)
    if args.watch:
        view.wait()
