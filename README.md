# robot-tokens-lerobot

A [robot-tokens](https://github.com/fitzyracing1/robot-tokens) wrapper that
budgets a [LeRobot](https://github.com/huggingface/lerobot)-style policy.
Each `select_action` call spends tokens (default: one second of `compute`)
before the inner policy runs. If the wallet cannot afford the action, the
wrapper raises `SpendDenied` or returns `None`.

This is an unofficial adapter. It is not part of LeRobot or Hugging Face,
and nothing here is submitted to those projects. Tests use a fake policy
with the same `select_action` / `reset` surface; CI does not install LeRobot.

## Install

```bash
pip install git+https://github.com/fitzyracing1/robot-tokens-lerobot.git@feat/initial
```

Until the implementation PR is merged, install from the `feat/initial` branch
as shown. Depends on [robot-tokens](https://github.com/fitzyracing1/robot-tokens).

## Usage

```python
from robot_tokens import Wallet
from robot_tokens_lerobot import BudgetedPolicy

wallet = Wallet(balance=100, cap=40)
policy = BudgetedPolicy(inner_policy, wallet, good="compute", quantity_per_action=1)
action = policy.select_action(batch)
```

Set `on_deny="skip"` to get `None` instead of an exception when the budget
is gone.

## License

MIT. Copyright (c) 2026 Joshua Almeida
