# Agent to Agent: Harvest Valley

What happens when Claude, Gemini and small open source models have to live in the same valley?

Each AI runs a farm for 12 days. They share one market and one water reservoir, and can send each
other messages and coins. The farm with the most coins wins, but if everyone grabs water, it runs
out for all of them. You can watch it in your browser, including what each AI says in public and
the private reasoning it gives.

In the first full game the farms nearly drained the reservoir by day 3 while sending each other
messages about saving water. That game is included, so you can replay it.

## Second game: The Saboteur of Lantern Bay

AIs play six villagers, and each villager secretly chooses to be good or a saboteur. They talk, accuse
each other and vote while you try to spot who is lying. See [saboteur/](saboteur/README.md).

## Learn how it works

A free course in six notebooks. You need basic Python and a Google account.

| Lesson | You learn to | Open |
|---|---|---|
| 1. Your first AI player | Run an open model and get answers a program can use | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/01_your_first_ai_player.ipynb) |
| 2. Build the world | Make fair rules, a shared resource and a scripted bot (no GPU needed) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/02_build_the_world.ipynb) |
| 3. Give AI the controls | Write the prompt, handle bad moves, watch a replay | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/03_give_ai_the_controls.ipynb) |
| 4. Models compete | Run several open models together and study what they do | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/04_models_compete.ipynb) |
| 5. A fair tournament | Tell skill from luck with many games | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/05_fair_tournament.ipynb) |
| 6. Design your own world | Build a town council, then your own idea | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/06_design_your_own_world.ipynb) |

## Status and plans

This is a hobby project and a work in progress.

- [x] Farming game with Claude, Gemini, a local open model and a scripted bot
- [x] Live view and replays in the browser
- [x] Six-lesson course, tested on a laptop with small models
- [x] Slides and a teaching guide for every lesson
- [x] A saboteur game where masked AIs talk, bluff and vote
- [ ] Test the course on Colab GPUs with more open source models
- [ ] Tournaments over many games, since one game proves very little
- [ ] A town where AIs have different roles

## Set up

    git clone https://github.com/dgupta1983/Agent_to_Agent.git
    cd Agent_to_Agent
    python3 watch.py             # replay the sample game; needs only Python

To play new games with the default players you also need:

- [Claude Code](https://claude.com/claude-code), signed in
- [Antigravity CLI](https://antigravity.google/product/antigravity-cli) (`agy`) for Gemini, signed in
- [Ollama](https://ollama.com), running, with `ollama pull llama3.2:3b`

Missing one? Remove that player from `players.json`. Claude and Gemini games count towards your own
plan's usage.

## Play

    python3 farm.py              # full game
    python3 farm.py --watch      # play and watch it live in your browser
    python3 watch.py             # replay saved games in your browser
    python3 farm.py --days 5     # shorter
    python3 farm.py --seed 7     # different weather; same seed = same weather
    python3 farm.py --bots       # no AI, instant
    python3 test_farm.py         # check the rules still work

The Ollama app must be running for local models. Each game is saved in `runs/`, including what
each model was thinking.

## Change the players

Edit `players.json`. Each entry needs a farm name, a label for you, a provider and a model.
Models only see each other's farm names, never which AI is behind them.

| provider | model examples | uses |
| --- | --- | --- |
| `claude` | `haiku`, `sonnet`, `opus` | your Claude login |
| `gemini` | run `agy models` to list them | your Google login, through the Antigravity CLI |
| `ollama` | run `ollama list` to list them | your laptop, free |
| `bot` | none | a simple script to compare against |

With 8 GB of memory, use only one local model per game.

An entry can also have a `style`, such as `"style": "You are cautious and never overspend."`

## Course

`course/` has six notebooks that teach how all this works, plus slides and a guide for teaching them.
See `course/README.md`.

## Files

- `farm.py`: the game and its rules
- `watch.py`, `viewer.html`: the browser view
- `players.py`: how each AI is contacted
- `players.json`: who is playing
- `saboteur/`: the second game, which shares `players.py`

## License

MIT. See [LICENSE](LICENSE).
