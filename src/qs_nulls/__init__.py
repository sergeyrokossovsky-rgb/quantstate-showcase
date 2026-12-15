"""qs_nulls - is an "effect" more than the mechanism that produced it? (portfolio sample)

A state label (balance, trend, ...) is computed from recent prices, and the outcome window starts right after it. Part
of any measured effect is therefore baked in by construction. The fair comparison is not "label vs no label" but
"label vs the same labelling machine run on prices that have no structure beyond what the machine itself creates".

This module builds such nulls by resampling the price path inside each session (stationary bootstrap, block length
L; L = 1 is a plain permutation), recomputing the label and the outcome, and comparing the observed effect with the
null distribution. Several L are tried and combined with an intersection-union test (the effect must beat ALL of
them), and a family of hypotheses is corrected with Holm.

Author: Sergei Rokossovskii (QuantState LLC). This sample contains no proprietary trading logic or data.
"""
from .nulls import stationary_bootstrap_index, resample_within_groups, null_distribution, empirical_p, iut_pvalue, holm

__all__ = ["stationary_bootstrap_index", "resample_within_groups", "null_distribution", "empirical_p", "iut_pvalue", "holm"]
__version__ = "1.0.0"
