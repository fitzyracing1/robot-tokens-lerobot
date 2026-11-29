"""Wrap a policy's select_action so each call spends tokens first."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Callable, Optional

from robot_tokens import SpendDenied, Wallet
from robot_tokens.amount import AmountLike
from robot_tokens.prices import PriceList

DENY_RAISE = "raise"
DENY_SKIP = "skip"


class BudgetedPolicy:
    """A wrapper around any policy that exposes ``select_action``.

    Before each action the wrapper quotes and spends ``quantity_per_action``
    of ``good`` (default: 1 second of ``compute``). If the wallet cannot
    afford it, ``on_deny="raise"`` raises ``SpendDenied`` and the inner
    policy is not called; ``on_deny="skip"`` returns ``None`` instead.

    The real LeRobot stack is not required. Tests use a tiny fake policy
    with the same ``select_action`` / ``reset`` surface.
    """

    def __init__(
        self,
        policy: Any,
        wallet: Wallet,
        *,
        good: str = "compute",
        quantity_per_action: AmountLike = 1,
        prices: Optional[PriceList] = None,
        on_deny: str = DENY_RAISE,
        reason: str = "lerobot action",
        on_skip: Optional[Callable[[SpendDenied], None]] = None,
    ) -> None:
        if on_deny not in (DENY_RAISE, DENY_SKIP):
            raise ValueError("on_deny must be 'raise' or 'skip'")
        self.policy = policy
        self.wallet = wallet
        self.good = good
        self.quantity_per_action = quantity_per_action
        self.prices = prices
        self.on_deny = on_deny
        self.reason = reason
        self.on_skip = on_skip
        self.actions_taken = 0
        self.tokens_spent = Decimal(0)

    def select_action(self, batch: Any = None, **kwargs: Any) -> Any:
        try:
            cost = self.wallet.spend(
                self.good,
                self.quantity_per_action,
                prices=self.prices,
                reason=self.reason,
            )
        except SpendDenied as exc:
            if self.on_deny == DENY_RAISE:
                raise
            if self.on_skip is not None:
                self.on_skip(exc)
            return None
        action = self.policy.select_action(batch, **kwargs)
        self.actions_taken += 1
        self.tokens_spent += cost
        return action

    def reset(self, *args: Any, **kwargs: Any) -> Any:
        reset = getattr(self.policy, "reset", None)
        if reset is None:
            return None
        return reset(*args, **kwargs)

    def can_act(self) -> bool:
        return self.wallet.can_afford(
            self.good, self.quantity_per_action, prices=self.prices
        )
