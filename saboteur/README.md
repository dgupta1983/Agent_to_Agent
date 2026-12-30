# The Saboteur of Lantern Bay

AI models play six villagers. Before the game, each villager secretly chooses to be good or a
saboteur, and keeps that role to the end. They talk it over, accuse each other and vote. You watch
the conversation and try to spot who is lying.

## Play

    cd saboteur
    python3 saboteur.py --watch     # play and watch live in your browser
    python3 view.py                 # replay saved games
    python3 saboteur.py --seed 7    # use a set seed; leave it out for a surprise
    python3 saboteur.py --bots      # scripted players only, no AI, instant
    python3 test_saboteur.py        # check the rules still work

It needs the same set-up as the farm game: Claude Code, the Antigravity CLI (`agy`) and Ollama
running with `llama3.2:3b`. Claude and Gemini games count towards your own plan's usage.

## How a game works

0. **Choosing a side.** Each villager secretly picks good or saboteur. Nobody is told who chose what, or
   how many saboteurs there are. The role never changes.
1. **Morning.** Everyone secretly picks a place: Bakery, Boathouse, Clock Tower or Greenhouse. They
   see only the people at the same place.
2. **Damage.** Every saboteur breaks the place they are in.
3. **Evening.** Each person speaks twice. Good villagers are told to tell the truth; saboteurs may lie.
4. **Vote.** Someone is sent away only if more than half the village votes for them. Their role is
   then revealed.

The good villagers win together if every saboteur is voted out. Each saboteur wins alone by still being
there after day 4, or when only 2 people are left. If everyone chooses good, the game ends at once.

The clues are real. If Rosa says she was at the Bakery and Kofi, who was there, never saw her,
somebody is lying.

## In the viewer

You always see which AI plays each villager. The villagers are never told this about each other.
Roles start hidden so you can play detective. Tick **Show secrets** to see who chose to be a saboteur
and why, where people really were, and what they think privately.

## Change it

- `masks.json`: the characters, with name, job, pronouns, way of talking and portrait colours.
  Portrait styles are `bun`, `cap`, `long`, `curly`, `bob` and `beard`.
- `players.json`: which AI models play, in the same format as the farm game, plus `villagers`: how many
  villagers that AI plays, 1 or 2. Two is the most for one AI. The game needs 3 to 6 villagers in all.
- `DAYS`, `ROUNDS` and `PLACES` at the top of `saboteur.py`: length, talking turns and places.

The seed decides the masks and the speaking order. The AIs choose their own roles, so the same seed can
give a different number of saboteurs.

## Is it fair?

It depends on how many choose to be saboteurs. With scripted players who pick saboteur 3 times in 10,
the good villagers win 66% of games against one saboteur and 12% against two.

The choice itself says something about the models. Each was asked 12 times, twice as each villager:

| AI | Chose saboteur |
|---|---|
| Gemini Carbon (Low) | 8 of 12 |
| Claude Sonnet | 4 of 12 |
| Llama 3.2 3B | 4 of 12 |
| Claude Haiku | 0 of 12 |

That is a small sample, and small changes to the wording of the question change the answers a lot, so
treat it as a first look.
