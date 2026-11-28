# Smart Dice Board Game (RL Course Project)

Tabular RL agents (Q-Learning, SARSA, Expected SARSA) learning to choose
a dice value (1-6) on a snakes-and-ladders board. See `SPEC.md` and
`Smart_Dice_Board_Game_RL_Course_Project.pdf`.

## Install

```powershell
pip install -r requirements.txt
```

Requires Python 3.10+.

## Run tests

```powershell
pytest
```

## Run experiments (Stage 4+)

```powershell
python experiments/run_experiments.py --boards 1 2 3 --algos qlearning sarsa expected_sarsa --seeds 0-9 --out experiments/results
```

## Launch the demo app (Stage 5+)

```powershell
python app/web_server.py   # then open http://localhost:8000
```

## Layout

See `SPEC.md` section 0.8 for the full folder layout. Board data lives
only in `src/boards.py`.
