"""Payout settlement worker.

Several worker processes drain the same payout table. A worker takes a
time-limited lease on a payout, asks the bank to move the money, then records
the payout as settled. If a worker stalls, its lease runs out and another
worker may take the payout over. A bank outage is retried, up to MAX_ATTEMPTS
bank calls per payout.

Invariant (no double settlement): for every payout_id the bank executes at
most one transfer -- whatever the interleaving of workers, however long a
worker is paused between two steps, and whichever bank calls fail.

Execution model: each call to Worker.step(now) is one indivisible action (it
runs inside a single store transaction). A worker may be paused for any length
of time between two steps. `now` is the store clock, an integer tick count
that never goes backwards.
"""
from dataclasses import dataclass

LEASE_TTL = 3      # ticks a lease stays valid
MAX_ATTEMPTS = 2   # bank calls per payout before it is marked failed


class BankUnavailable(Exception):
    """The bank refused the call. No money moved."""


@dataclass
class Payout:
    payout_id: str
    amount_cents: int
    status: str = "pending"        # pending -> settled | failed
    lease_owner: str | None = None
    lease_expires: int = 0
    fence: int = 0                 # bumped on every successful acquire
    attempts: int = 0


class Bank:
    """Moves money. Refuses a transfer whose fencing token is older than one it has seen."""

    def __init__(self):
        self.transfers = []        # (payout_id, amount_cents, fence), in execution order
        self.highest_fence = {}
        self.down = False          # flipped by the environment to simulate an outage

    def transfer(self, payout_id, amount_cents, fence):
        if self.down:
            raise BankUnavailable(payout_id)
        if fence < self.highest_fence.get(payout_id, 0):
            return False           # a newer lease holder already talked to us
        self.highest_fence[payout_id] = fence
        self.transfers.append((payout_id, amount_cents, fence))
        return True


class Store:
    def __init__(self, payouts):
        self.payouts = {p.payout_id: p for p in payouts}

    def acquire(self, payout_id, worker, now):
        """Take the lease if the payout is pending and nobody holds a live lease."""
        p = self.payouts[payout_id]
        if p.status != "pending":
            return None
        if p.lease_owner is not None and p.lease_expires > now:
            return None
        p.lease_owner, p.lease_expires = worker, now + LEASE_TTL
        p.fence += 1
        return p.fence

    def holds(self, payout_id, worker, fence, now):
        p = self.payouts[payout_id]
        return (p.status == "pending" and p.lease_owner == worker
                and p.fence == fence and p.lease_expires > now)

    def finish(self, payout_id, worker, fence, status):
        """Record the outcome. Ignored unless the caller still owns the lease it was given."""
        p = self.payouts[payout_id]
        if p.status != "pending" or p.lease_owner != worker or p.fence != fence:
            return False
        p.status, p.lease_owner = status, None
        return True


class Worker:
    def __init__(self, name, store, bank):
        self.name, self.store, self.bank = name, store, bank
        self.pc = "idle"           # idle -> pay -> record -> idle
        self.payout_id = None
        self.fence = None

    def step(self, now):
        """Run one indivisible action and return a label for what happened."""
        if self.pc == "idle":
            for payout_id in sorted(self.store.payouts):
                fence = self.store.acquire(payout_id, self.name, now)
                if fence is not None:
                    self.payout_id, self.fence, self.pc = payout_id, fence, "pay"
                    return "acquired"
            return "nothing-to-do"

        if self.pc == "pay":
            if not self.store.holds(self.payout_id, self.name, self.fence, now):
                self.pc = "idle"
                return "lost-lease"
            payout = self.store.payouts[self.payout_id]
            payout.attempts += 1
            try:
                accepted = self.bank.transfer(self.payout_id, payout.amount_cents, self.fence)
            except BankUnavailable:
                if payout.attempts >= MAX_ATTEMPTS:
                    self.store.finish(self.payout_id, self.name, self.fence, "failed")
                    self.pc = "idle"
                    return "gave-up"
                return "bank-unavailable"      # stay in "pay": retried on the next step
            self.pc = "record" if accepted else "idle"
            return "paid" if accepted else "rejected"

        if self.pc == "record":
            recorded = self.store.finish(self.payout_id, self.name, self.fence, "settled")
            self.pc = "idle"
            return "recorded" if recorded else "superseded"

        raise AssertionError(self.pc)
