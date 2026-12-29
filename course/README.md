# Course: build a world where AI models compete

Six notebooks, from a first AI reply to a world of your own. You need basic Python and a Google account.

| Lesson | You learn to | Open |
|---|---|---|
| 1. Your first AI player | Run an open model and get answers a program can use | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/01_your_first_ai_player.ipynb) |
| 2. Build the world | Make fair rules, a shared resource and a scripted bot (no GPU needed) | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/02_build_the_world.ipynb) |
| 3. Give AI the controls | Write the prompt, handle bad moves, watch a replay | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/03_give_ai_the_controls.ipynb) |
| 4. Models compete | Run several open models together and study what they do | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/04_models_compete.ipynb) |
| 5. A fair tournament | Tell skill from luck with many games | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/05_fair_tournament.ipynb) |
| 6. Design your own world | Build a town council, then your own idea | [![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/dgupta1983/Agent_to_Agent/blob/main/course/06_design_your_own_world.ipynb) |

## Teach it

`slides/` has a PDF slide deck for each lesson. The [teaching guide](slides/TEACHING_GUIDE.md) says
what to explain on every slide, with questions and activities.

| Lesson | Slides |
|---|---|
| 1. Your first AI player | [PDF](slides/01_your_first_ai_player.pdf) |
| 2. Build the world | [PDF](slides/02_build_the_world.pdf) |
| 3. Give AI the controls | [PDF](slides/03_give_ai_the_controls.pdf) |
| 4. Models compete | [PDF](slides/04_models_compete.pdf) |
| 5. A fair tournament | [PDF](slides/05_fair_tournament.pdf) |
| 6. Design your own world | [PDF](slides/06_design_your_own_world.pdf) |

## Open a lesson in Google Colab

1. Click a lesson's **Open In Colab** button above. Each lesson works on its own.
2. To keep your changes, choose **File > Save a copy in Drive**.
3. Choose **Runtime > Change runtime type > T4 GPU** (not needed for lesson 2).
4. Run the cells from top to bottom with Shift+Enter.

Colab deletes models and saved games when a session ends, so download anything you want to keep.
Free GPUs are limited and not always available. Lesson 5 takes the longest: start with few games.

## Run on your own computer

The notebooks also run in Jupyter if Ollama is open. With 8 GB of memory, change `MODELS` to a
single small model such as `["llama3.2:3b"]`.

## Good to know

Each notebook carries its own copy of the game, so later changes to `farm.py` in the main folder
don't reach the notebooks.
