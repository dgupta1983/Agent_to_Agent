# The Saboteur of Lantern Bay

Six AI models each wear the mask of a villager. One of them is secretly breaking things. They talk
it over, accuse each other and vote. You watch the conversation and try to spot the liar.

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

1. **Morning.** Everyone secretly picks a place: Bakery, Boathouse, Clock Tower or Greenhouse. They
   see only the people at the same place.
2. **Damage.** The saboteur always breaks the place they are in.
3. **Evening.** Each person speaks twice. Honest people are told to tell the truth; the saboteur may lie.
4. **Vote.** Someone is sent away only if more than half the village votes for them.

The village wins by sending the saboteur away. The saboteur wins by lasting 3 days, or if only 2
people are left.

The clues are real. If Rosa says she was at the Bakery and Kofi, who was there, never saw her,
somebody is lying.

## In the viewer

It starts with secrets hidden so you can play detective. Tick **Show secrets** to see where people
really were, what they think privately, who the saboteur is and which AI is behind each mask.

## Change it

- `masks.json`: the characters, with name, job, pronouns, way of talking and portrait colours.
  Portrait styles are `bun`, `cap`, `long`, `curly`, `bob` and `beard`.
- `players.json`: which AI models play (3 to 6), in the same format as the farm game.
- `DAYS`, `ROUNDS` and `PLACES` at the top of `saboteur.py`: length, talking turns and places.

The seed decides the masks, the saboteur and the speaking order. AI players can still answer
differently each time.

## Is it fair?

With scripted players the village wins 47% of 2,000 games. The first version sent away
whoever had the most votes and lasted 4 days; there the village won 97%, so both rules were changed.
A single game with AI players shows a good story, not which model is best.
