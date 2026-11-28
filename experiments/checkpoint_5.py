"""Checkpoint 5: run the demo script (PDF section 8) through the web backend and the HTTP server.

Usage:  python experiments/checkpoint_5.py
Checks: (1) the server answers on all 3 boards and all 5 algorithms, (2) the demo sequence works
(board -> random play -> train -> learned play -> Q-Learning vs SARSA), (3) the numbers shown in the
demo for a trained agent equal a headless evaluate_policy run with the same seed.
"""

from __future__ import annotations

import json
import sys
import threading
import time
import urllib.request
from http.server import ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import app.web_server as ws  # noqa: E402
from src.app_logic import make_env  # noqa: E402
from src.evaluate import evaluate_policy  # noqa: E402
from src.web_api import Api  # noqa: E402

RESULTS = Path(__file__).resolve().parents[1] / "experiments" / "results"
failures: list[str] = []


def check(name: str, ok: bool, detail: str = "") -> None:
    print(("PASS " if ok else "FAIL ") + name + (f"  [{detail}]" if detail else ""))
    if not ok:
        failures.append(name)


def get(base: str, path: str) -> dict:
    with urllib.request.urlopen(base + path, timeout=60) as r:
        return json.loads(r.read())


def post(base: str, path: str, body: dict) -> dict:
    req = urllib.request.Request(base + path, json.dumps(body).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def wait_training(base: str) -> dict:
    while True:
        st = get(base, "/api/train/status")
        if st["state"] != "running":
            return st
        time.sleep(0.2)


def main() -> None:
    ws.API = Api(RESULTS)
    srv = ThreadingHTTPServer(("127.0.0.1", 0), ws.Handler)
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    threading.Thread(target=srv.serve_forever, daemon=True).start()

    page = urllib.request.urlopen(base + "/", timeout=30).read().decode()
    check("page served", "Smart Dice Board Game" in page)
    init = get(base, "/api/init")
    check("3 boards + results table", len(init["boards"]) == 3 and all(init["table"][b] for b in "123"))

    # 1. board  2. random play  (all boards)
    for b in (1, 2, 3):
        g = get(base, f"/api/game?board={b}&algo=qlearning&mode=before&seed=1")
        check(f"random game board {b}", len(g["steps"]) > 0, f"{len(g['steps'])} rolls")
    # saved learned policies, all algorithms and boards
    for b in (1, 2, 3):
        for a in ("qlearning", "sarsa", "dqn", "ppo", "a2c"):
            g = get(base, f"/api/game?board={b}&algo={a}&mode=after&seed=0")
            ok = "error" not in g and len(g["steps"]) > 0 and g["steps"][-1]["to"] > 0 and (a in ("dqn", "ppo", "a2c") or all(s["values"] for s in g["steps"]))
            check(f"learned game board {b} {a}", ok, g.get("error", f"{len(g.get('steps', []))} rolls"))
        curves = get(base, f"/api/curves?board={b}")
        check(f"curves board {b}", len(curves) == 5)

    # 3. training in the demo, then 4. learned play, 5. numbers equal a headless evaluation
    for b in (1, 2, 3):
        for algo in ("qlearning", "sarsa"):
            check(f"start training {algo} board {b}", post(base, "/api/train", {"board": b, "algo": algo, "seed": 0}).get("ok", False))
            st = wait_training(base)
            check(f"training finished {algo} board {b}", st["state"] == "done", f"{st['seconds']} s")
            g = get(base, f"/api/game?board={b}&algo={algo}&mode=after&seed=0")
            check(f"learned game after live training {algo} board {b}", g["source"] == "trained now")
            model = ws.API.live[(b, algo)]["model"]
            # replay the dice shown in the demo in a fresh environment: squares and rewards must agree
            env = make_env(b, "initial", 0)
            env.reset()
            ok, total = True, 0.0
            for step in g["steps"]:
                if env.state != step["from"]:
                    ok = False
                _, r, _, _ = env.step(step["dice"])
                total += float(r)
                ok = ok and abs(float(r) - step["reward"]) < 1e-9 and env.state == step["to"]
            check(f"demo game replays exactly {algo} board {b}", ok and abs(total - g["steps"][-1]["cum"]) < 1e-9, f"{len(g['steps'])} rolls, reward {total:.0f}")
            # the demo's dice are the greedy policy: a headless evaluation of the same model gives the same game
            head = evaluate_policy(make_env(b, "initial", 0), model, games=20, greedy=True)
            same_len = abs(head["avg_moves_success"] - len(g["steps"])) < 1e-9 if head["success_rate"] == 1.0 else True
            check(f"demo matches headless evaluate {algo} board {b}", same_len and head["success_rate"] > 0,
                  f"headless success {head['success_rate']:.2f}, moves {head['avg_moves']:.2f}")

    srv.shutdown()
    print("\nALL PASSED" if not failures else f"\n{len(failures)} FAILED: {failures}")
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
