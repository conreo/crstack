# Subscription lifecycle

Implement `subs/lifecycle.py`:

    apply_event(store, sub_id, event) -> str      # returns the new state

It loads the subscription from the store, applies one event, saves the record once
and returns the new state. `store` is a `subs.store.SubscriptionStore`.

A record is `{"id", "state", "failures", "version"}`. New subscriptions start as
`trialing` with `failures` 0.

## Transitions

| state    | event             | new state | failures      |
|----------|-------------------|-----------|---------------|
| trialing | payment_succeeded | active    | 0             |
| trialing | payment_failed    | past_due  | 1             |
| active   | payment_succeeded | active    | 0             |
| active   | payment_failed    | past_due  | 1             |
| past_due | payment_succeeded | active    | 0             |
| past_due | payment_failed    | past_due  | previous + 1  |
| any but canceled | cancel    | canceled  | unchanged     |

- The third consecutive `payment_failed` cancels the subscription: the record is saved as
  `canceled` with `failures` 3 and `"canceled"` is returned.
- `canceled` is final. Any event on a canceled subscription raises
  `lifecycle.InvalidTransition` and nothing is saved.
- An event name not listed above raises `ValueError` and nothing is saved.
- Store errors (`NotFound`, `StaleWrite`) are not caught or retried.

## Examples

- new subscription, `payment_failed` three times -> returns `past_due`, `past_due`, `canceled`;
  stored record ends as state `canceled`, failures 3, version 4.
- new subscription, events `payment_failed, payment_failed, payment_succeeded, payment_failed`
  -> ends `past_due` with failures 1, version 5.
- `active` subscription, `cancel` -> `canceled`; a following `payment_succeeded` raises `InvalidTransition`
  and the version does not change.
