"""Outcome-blind row/cell sensitivity and separately scored correctness transitions.

Inputs must already use a single declared, validated equality representation.
Do not use correctness comparator as canonical equality (e.g. tolerances are
not transitive). Fixed target attributes only; no ids/provenance metadata.
For baseline/revised rows missing entirely, provide a schema-complete all-null
row only if the declared anchor alignment design justifies that representation.
"""
from collections import Counter
from dataclasses import dataclass
from typing import Mapping, Sequence, Hashable

@dataclass(frozen=True)
class ChangeCounts:
    dci: int
    anchored_changed_records: int
    sun_multiset_added_records: int

def sensitivity(before: Mapping[Hashable, Sequence[Hashable]],
                after: Mapping[Hashable, Sequence[Hashable]]) -> ChangeCounts:
    """Fixed anchor population. Sun comparator uses row CONTENT multisets."""
    if set(before)!=set(after):raise ValueError("Anchor population differs")
    b={k:tuple(v) for k,v in before.items()};a={k:tuple(v) for k,v in after.items()}
    widths={len(v) for v in (*b.values(),*a.values())}
    if len(widths)>1:raise ValueError("Inconsistent target-schema widths")
    dci=sum(x!=y for k in b for x,y in zip(b[k],a[k]))
    anchored=sum(b[k]!=a[k] for k in b)
    sun=sum((Counter(a.values())-Counter(b.values())).values())
    assert 0<=sun<=anchored<=dci
    return ChangeCounts(dci,anchored,sun)

def score_transitions(before, after, graded, correct_before, correct_after):
    """Gold-based diagnostic only. Each argument is keyed by (anchor,attribute).
    Before/after use same equality as sensitivity; correctness maps are booleans
    computed independently using pinned benchmark scorer.
    """
    keys=set(graded)
    if keys!=set(correct_before) or keys!=set(correct_after):
        raise ValueError("Correctness keys must equal fixed graded cell mask")
    if not keys or not keys<=set(before) or not keys<=set(after):
        raise ValueError("Missing graded cells or zero denominator")
    changed={k for k in keys if before[k]!=after[k]}
    losses={k for k in keys if correct_before[k] and not correct_after[k]}
    gains={k for k in keys if not correct_before[k] and correct_after[k]}
    if not (losses|gains)<=changed:
        raise AssertionError("Canonical equality not compatible with correctness comparator")
    nc=len(changed);l=len(losses);g=len(gains);n=len(keys)
    return {"graded_cells":n,"changed_graded_cells":nc,"losses":l,"gains":g,
            "changed_correct_to_correct":sum(correct_before[k] and correct_after[k] for k in changed),
            "changed_wrong_to_wrong":sum(not correct_before[k] and not correct_after[k] for k in changed),
            "signed_damage":(l-g)/n,"net_damage_per_changed_graded_cell":(l-g)/nc if nc else None,
            "loss_rate_per_changed_graded_cell":l/nc if nc else None,
            "gain_rate_per_changed_graded_cell":g/nc if nc else None}
