# Pump.fun 6H Paper Bot — fresh-launch momentum
# (agent-fun/replay/v2). Entry point: the grader runs
# `python3 -P -s /bot/main.py`. Standard library only.
#
# See strategy.py for the mechanism: small equal tickets (0.01 SOL) on
# fresh organic launches that have already run 2.25-4x, hard stop -50%,
# half sold at +100%, trailing stop -20% from the peak once up 50%,
# hard time/stale limits, exit at once if the creator sells.

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)  # -P leaves the script dir off sys.path; add it back
sys.path.insert(0, os.path.join(_HERE, "vendor"))

import makefun_bot  # noqa: E402
from strategy import create_bot  # noqa: E402

makefun_bot.run(create_bot())
