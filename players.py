"""Connects each kind of AI model to the game. Every function returns the move as a dict."""
import json
import os
import re
import subprocess
import tempfile
import urllib.request

TIMEOUT = 120  # seconds per move

# The command-line tools run in an empty folder so models can't see your files.
_EMPTY = tempfile.mkdtemp(prefix="farm-")


# The Claude and Gemini tools may tell the model whose account it is, so no address reaches a saved game.
_EMAIL = re.compile(r"[\w.%+-]+@[\w-]+(?:\.[\w-]+)+")


def _private(x):
    if isinstance(x, str):
        return _EMAIL.sub("[email removed]", x)
    if isinstance(x, dict):
        return {k: _private(v) for k, v in x.items()}
    return [_private(v) for v in x] if isinstance(x, list) else x


def _run(cmd, stdin=""):
    # Drop API keys so the Claude and Gemini tools use your subscriptions, not paid API billing.
    env = {k: v for k, v in os.environ.items()
           if k not in ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY")}
    p = subprocess.run(cmd, input=stdin, capture_output=True, text=True,
                       timeout=TIMEOUT, cwd=_EMPTY, env=env)
    if p.returncode:
        raise RuntimeError((p.stderr or p.stdout).strip()[-400:] or f"exit code {p.returncode}")
    return json.loads(p.stdout)


def _parse(text):
    """Pull the JSON object out of a reply, even if there is text around it."""
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"no JSON in reply: {text[:150]!r}")
    return _private(json.loads(text[start:end + 1]))


def claude(player, rules, view, schema):
    out = _run(["claude", "-p", "--model", player["model"], "--system-prompt", rules,
                "--tools", "", "--strict-mcp-config", "--setting-sources", "",
                "--no-session-persistence", "--output-format", "json"], stdin=view)
    if out.get("is_error"):
        raise RuntimeError(str(out.get("result"))[:400])
    return _parse(out["result"])


def gemini(player, rules, view, schema):
    out = _run(["agy", "-p", f"{rules}\n\n{view}", "--model", player["model"],
                "--mode", "plan", "--sandbox", "--disable-slash-commands",
                "--output-format", "json", "--json-schema", json.dumps(schema)])
    if out.get("status") != "SUCCESS":
        raise RuntimeError(str(out.get("error") or out.get("status"))[:400])
    return _private(out.get("structured_output") or _parse(out["response"]))


def ollama(player, rules, view, schema):
    body = {"model": player["model"], "stream": False, "think": False, "format": schema,
            "messages": [{"role": "system", "content": rules},
                         {"role": "user", "content": view}],
            "options": {"num_ctx": player.get("num_ctx", 4096), "num_predict": 700}, "keep_alive": "10m"}
    req = urllib.request.Request("http://localhost:11434/api/chat", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=TIMEOUT) as r:
        return _parse(json.load(r)["message"]["content"])


PROVIDERS = {"claude": claude, "gemini": gemini, "ollama": ollama}


def ask(player, rules, view, schema):
    return PROVIDERS[player["provider"]](player, rules, view, schema)
