"""qs_pit - point-in-time checks for research pipelines (portfolio sample).

A feature computed at time t may only use data that existed at t. In production research every new feature, resample
and join goes through the same three checks before it is allowed into a study:

* truncation test  - recompute on history cut at t; the value at t must not change;
* future-perturbation test - scramble everything after t; the value at t must not change;
* planted leaks - known look-ahead mistakes must be caught by the two tests above (the detector is tested too).

Plus session-anchored bars with an explicit bar-close time, so "closed by t" is a comparison, not a convention.

Author: Sergei Rokossovskii (QuantState LLC). This sample contains no proprietary trading logic or data.
"""
from .checks import truncation_test, perturbation_test, planted_leaks
from .sessions import session_bars, closed_by

__all__ = ["truncation_test", "perturbation_test", "planted_leaks", "session_bars", "closed_by"]
__version__ = "1.0.0"
