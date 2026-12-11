"""The two guards in front of FRIDAY's model: a limit for each visitor, and the spend cap.

Fill in the TODOs, one at a time, and run the tests after each one: a red test names the TODO it is waiting for.

Up to 40 questions can run at the same moment (FastAPI runs each plain `def` route in its own worker thread), so
both guards keep their numbers behind a threading.Lock. Without the lock, two threads can both read "1 question
left" before either writes, and both get in (week 26, deck 3, note "The crowd arrives all at once").
"""
import math
import threading

HOUR = 3600  # seconds


class Visitors:
    """At most `per_hour` questions from each visitor in any hour: a window that slides with the clock."""

    def __init__(self, per_hour):
        self.per_hour = per_hour
        self.asked = {}               # visitor -> the times (in seconds) of their questions in the last hour
        self.lock = threading.Lock()

    def take(self, visitor, now):
        """0 when this visitor may ask now (and the question is counted), else the whole seconds to wait (1 or more)."""
        # TODO 2 (deck s5-w19-d4, predict "limit-key": count per visitor, and fill "door-in-fastapi": 429 says how
        #   long to wait; deck s7-w26-d3, note "The crowd arrives all at once": the lock): do all of this inside
        #   `with self.lock:`, so checking and counting happen as one step.
        #   1. Keep only this visitor's times from the last hour: [t for t in self.asked.get(visitor, []) if t > now - HOUR]
        #   2. If they already have per_hour of them, return how long until the oldest one leaves the hour:
        #      max(1, math.ceil(oldest + HOUR - now)).
        #   3. Otherwise add now to their list, save the list in self.asked[visitor], and return 0.
        return 0


class SpendCap:
    """The spend cap, checked before every model call, and still safe when many calls run at once.

    Money is counted in whole micro-dollars (millionths of a dollar), like week 16's meter (deck s4-w16-d3,
    fill "price-row"), so thousands of tiny costs add up exactly and the cap is never passed by a rounding error.
    """

    def __init__(self, cap_micro, spent_micro=0):
        self.cap = cap_micro
        self.spent = spent_micro      # paid so far: read from the log at start-up, so a restart can't reset the cap
        self.held = 0                 # set aside for calls that are still running
        self.lock = threading.Lock()

    def hold(self, most_micro):
        """Before a model call: True, with most_micro set aside, when the call can't take spending past the cap."""
        # TODO 3 (deck s7-w26-d3, spot "cap-spot": check the cap BEFORE the model is called, and
        #   note "The crowd arrives all at once"): inside `with self.lock:`, return False when
        #   self.spent + self.held + most_micro is more than self.cap. Otherwise add most_micro to self.held and
        #   return True. Setting the most a call can cost aside first is what keeps twenty calls at once, each
        #   checking before any of them has paid, from passing the cap together.
        return True

    def settle(self, held_micro, cost_micro):
        """After the call, whether it worked or not: give back what was set aside, and add what it really cost."""
        # TODO 4 (deck s7-w26-d3, note "The crowd arrives all at once", like TODO 3): inside `with self.lock:`, take
        #   held_micro away from self.held, and add cost_micro to self.spent.
        pass
