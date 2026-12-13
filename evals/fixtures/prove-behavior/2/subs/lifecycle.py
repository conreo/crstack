"""Subscription state transitions. See SPEC.md."""

TRANSITIONS = {}


class InvalidTransition(Exception):
    pass


def apply_event(store, sub_id, event):
    raise NotImplementedError
