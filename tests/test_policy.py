from decimal import Decimal

import pytest
from robot_tokens import SpendDenied, Wallet

from robot_tokens_lerobot import BudgetedPolicy


class FakePolicy:
    def __init__(self) -> None:
        self.calls = []
        self.resets = 0

    def select_action(self, batch, **kwargs):
        self.calls.append((batch, kwargs))
        return {"action": [1.0, 0.0]}

    def reset(self):
        self.resets += 1
        self.calls.clear()
        return "reset"


def test_budgeted_policy_spends_and_delegates():
    policy = FakePolicy()
    wrapper = BudgetedPolicy(policy, Wallet(balance=25), quantity_per_action=1)
    assert wrapper.can_act() is True
    action = wrapper.select_action({"obs": 1}, leftover=True)
    assert action == {"action": [1.0, 0.0]}
    assert policy.calls == [({"obs": 1}, {"leftover": True})]
    assert wrapper.actions_taken == 1
    assert wrapper.tokens_spent == Decimal(10)
    assert wrapper.wallet.balance == Decimal(15)
    wrapper.reset()
    assert policy.resets == 1
    assert policy.calls == []


def test_budgeted_policy_raises_when_broke():
    policy = FakePolicy()
    wrapper = BudgetedPolicy(policy, Wallet(balance=5))  # compute costs 10
    with pytest.raises(SpendDenied):
        wrapper.select_action({})
    assert policy.calls == []
    assert wrapper.actions_taken == 0


def test_budgeted_policy_can_skip_instead_of_raising():
    skipped = []
    policy = FakePolicy()
    wrapper = BudgetedPolicy(
        policy,
        Wallet(balance=5),
        on_deny="skip",
        on_skip=skipped.append,
    )
    assert wrapper.select_action({}) is None
    assert policy.calls == []
    assert len(skipped) == 1
    assert skipped[0].code == "insufficient_balance"


def test_invalid_on_deny():
    with pytest.raises(ValueError):
        BudgetedPolicy(FakePolicy(), Wallet(1), on_deny="halt")
