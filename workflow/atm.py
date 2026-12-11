"""Chain of Responsibility: each tray hands out what it can and passes the rest to the next tray."""

from __future__ import annotations


class AtmError(Exception):
    pass


class InsufficientFundsError(AtmError):
    """The ATM holds less money than requested."""


class CannotDispenseError(AtmError):
    """There is enough money, but the amount cannot be made from the notes left."""


class Tray:
    """One handler of the chain: notes of a single denomination."""

    def __init__(self, denomination: int, count: int):
        if denomination <= 0 or count < 0:
            raise ValueError("denomination must be positive and count non-negative")
        self.denomination = denomination
        self.count = count
        self.next: Tray | None = None

    def set_next(self, tray: Tray) -> Tray:
        """Link the next handler and return it (so that a.set_next(b).set_next(c) works)."""
        self.next = tray
        return tray

    def plan(self, amount: int) -> dict[int, int]:
        """Return {denomination: notes} for ``amount`` without touching the counts.

        Take as many notes as possible from this tray and pass the rest to ``self.next``;
        if the rest of the chain fails, try again with fewer notes of our own.
        Raise CannotDispenseError if the chain cannot make the amount.
        """
        if amount == 0:
            return {}
        most = min(self.count, amount // self.denomination)
        for used in range(most, -1, -1):
            rest = amount - used * self.denomination
            own = {self.denomination: used} if used else {}
            if rest == 0:
                return own
            if self.next is None:
                break  # fewer notes would only leave more to pay
            try:
                return own | self.next.plan(rest)
            except CannotDispenseError:
                continue
        raise CannotDispenseError(f"cannot make {amount} from the notes left")


class ATM:
    """Builds the chain of trays, largest denomination first.

    withdraw() is all or nothing: on any error no note leaves the ATM.
    """

    def __init__(self, cash: dict[int, int]):
        self._trays = [Tray(d, cash[d]) for d in sorted(cash, reverse=True)]
        for tray, following in zip(self._trays, self._trays[1:]):
            tray.set_next(following)

    @property
    def balance(self) -> int:
        return sum(tray.denomination * tray.count for tray in self._trays)

    def notes(self) -> dict[int, int]:
        return {tray.denomination: tray.count for tray in self._trays}

    def withdraw(self, amount: int) -> dict[int, int]:
        if amount <= 0:
            raise ValueError("amount must be positive")
        if amount > self.balance:
            raise InsufficientFundsError(f"requested {amount}, but the ATM holds {self.balance}")
        # amount <= balance, so there is at least one tray; plan() changes nothing if it fails
        plan = self._trays[0].plan(amount)
        for tray in self._trays:
            tray.count -= plan.get(tray.denomination, 0)
        return plan
