import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from subs import lifecycle


class TransitionTableTest(unittest.TestCase):
    def test_every_transition_in_the_table(self):
        for (state, event), target in lifecycle.TRANSITIONS.items():
            self.assertEqual(lifecycle.next_state(state, event), target)


if __name__ == "__main__":
    unittest.main()
