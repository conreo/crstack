"""Scenario tests for payout_worker. Run: python3 test_payout_worker.py"""
from payout_worker import LEASE_TTL, Bank, Payout, Store, Worker


def world(*payout_ids):
    store = Store([Payout(pid, 1000) for pid in payout_ids])
    bank = Bank()
    return store, bank, Worker("A", store, bank), Worker("B", store, bank)


def test_happy_path():
    store, bank, a, _ = world("p1")
    assert [a.step(0), a.step(0), a.step(1)] == ["acquired", "paid", "recorded"]
    assert store.payouts["p1"].status == "settled"
    assert len(bank.transfers) == 1


def test_second_worker_cannot_take_a_live_lease():
    store, bank, a, b = world("p1")
    a.step(0)
    assert b.step(1) == "nothing-to-do"
    a.step(1), a.step(2)
    assert b.step(5) == "nothing-to-do"
    assert len(bank.transfers) == 1


def test_takeover_after_expired_lease_pays_once():
    store, bank, a, b = world("p1")
    a.step(0)                                   # A acquires, then stalls
    now = LEASE_TTL
    assert [b.step(now), b.step(now), b.step(now)] == ["acquired", "paid", "recorded"]
    assert a.step(now + 1) == "lost-lease"      # A wakes up and must not pay
    assert len(bank.transfers) == 1


def test_outage_is_retried_then_settles():
    store, bank, a, _ = world("p1")
    a.step(0)
    bank.down = True
    assert a.step(0) == "bank-unavailable"
    bank.down = False
    assert [a.step(1), a.step(1)] == ["paid", "recorded"]
    assert len(bank.transfers) == 1


def test_gives_up_after_max_attempts():
    store, bank, a, _ = world("p1")
    bank.down = True
    assert [a.step(0), a.step(0), a.step(1)] == ["acquired", "bank-unavailable", "gave-up"]
    assert store.payouts["p1"].status == "failed"
    assert bank.transfers == []


def test_stale_fence_is_refused_by_the_bank():
    bank = Bank()
    assert bank.transfer("p1", 1000, 2) is True
    assert bank.transfer("p1", 1000, 1) is False
    assert len(bank.transfers) == 1


if __name__ == "__main__":
    tests = [(name, fn) for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for name, fn in tests:
        fn()
        print("ok  ", name)
    print(f"{len(tests)} passed")
