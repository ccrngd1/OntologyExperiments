#!/usr/bin/env python3
"""
SPIKE: "Six correct answers to one question."
Prove the crux of the Meaning-Before-Models demo WITHOUT any LLM:
one synthetic quarter of payor claim lines -> six defensible denial-rate
definitions -> six very different numbers. If this diverges, the demo thesis
(semantics, not the model, drive the answer) is real and buildable.
"""

import random
from dataclasses import dataclass

random.seed(42)  # deterministic: same numbers every run == the whole point

# --- CARC semantics (the meaning that lives in VALUES, not column names) ---
# group: CO=contractual(plan owes/absorbs), PR=patient responsibility
# carc:  197=auth absent(denial), 45=fee-schedule reduction(NOT a denial),
#        18=duplicate, 22 handled via clp02 reversal flag
DENIAL_CARCS = {197, 198, 199, 96, 16}  # real denials
CONTRACTUAL_REDUCTION = {45}  # expected, not a denial
DUPLICATE = {18}


@dataclass
class Line:
    claim_id: str
    line_no: int
    clp02: int  # 1=paid, 4=denied, 22=reversal-of-prior-payment
    group: str  # 'CO' or 'PR'
    carc: int
    is_rejection: bool  # 277CA front-end reject; never adjudicated, no 835 line
    header_denied: bool  # header-level DENY_FLAG the ungoverned agent finds


def gen(n_claims=4000):
    lines = []
    for c in range(n_claims):
        cid = f"CLM-{c:06d}"
        # LOAD-BEARING (BR8.6): this draw advances the shared seeded random stream
        # for every claim, including the front-end rejections that never use it.
        # Moving or removing it changes every published figure.
        n_lines = random.choices([1, 2, 3], weights=[60, 30, 10])[0]
        # front-end rejections: never adjudicated (the "union" trap)
        if random.random() < 0.08:
            lines.append(
                Line(
                    cid,
                    1,
                    clp02=0,
                    group="",
                    carc=0,
                    is_rejection=True,
                    header_denied=True,
                )
            )
            continue
        # was any line on this claim a real denial? -> header flag
        hdr = False
        claim_lines = []
        for ln in range(1, n_lines + 1):
            r = random.random()
            if r < 0.11:  # real first-pass denial
                carc = random.choice([197, 197, 197, 96, 16])  # 197 dominates
                claim_lines.append((ln, 4, "CO", carc))
                hdr = True
            elif r < 0.16:  # fee-schedule reduction (CO-45) — NOT a denial
                claim_lines.append((ln, 1, "CO", 45))
            elif r < 0.20:  # patient responsibility (deductible/coins)
                claim_lines.append((ln, 1, "PR", 1))
            elif r < 0.23:  # duplicate submission
                claim_lines.append((ln, 4, "CO", 18))
                hdr = True
            elif r < 0.26:  # reversal of a prior payment
                claim_lines.append((ln, 22, "CO", 0))
            else:  # clean paid
                claim_lines.append((ln, 1, "CO", 0))
        for ln, clp02, group, carc in claim_lines:
            lines.append(
                Line(cid, ln, clp02, group, carc, is_rejection=False, header_denied=hdr)
            )
    return lines


def pct(num, den):
    return round(100 * num / den, 1) if den else 0.0


def six_definitions(lines):
    adjudicated = [
        service_line for service_line in lines if not service_line.is_rejection
    ]

    # 1. NAIVE (ungoverned favorite): any header-flagged claim / all claims,
    #    unioning in rejections as "didn't get paid"
    all_claims = {service_line.claim_id for service_line in lines}
    denied_claims = {
        service_line.claim_id for service_line in lines if service_line.header_denied
    }
    d1 = pct(len(denied_claims), len(all_claims))

    # 2. Header grain, adjudicated only, still counting dupes+reversals
    adj_claims = {service_line.claim_id for service_line in adjudicated}
    adj_denied_claims = {
        service_line.claim_id
        for service_line in adjudicated
        if service_line.clp02 == 4 or service_line.clp02 == 22
    }
    d2 = pct(len(adj_denied_claims), len(adj_claims))

    # 3. Line grain, but everything-that-isn't-paid counts (PR, dupes, reversals)
    n3 = sum(
        1
        for service_line in adjudicated
        if service_line.clp02 in (4, 22) or service_line.group == "PR"
    )
    d3 = pct(n3, len(adjudicated))

    # 4. Line grain, exclude reversals + duplicates, keep PR
    elig4 = [
        service_line
        for service_line in adjudicated
        if service_line.clp02 != 22 and service_line.carc not in DUPLICATE
    ]
    n4 = sum(
        1
        for service_line in elig4
        if service_line.clp02 == 4 or service_line.group == "PR"
    )
    d4 = pct(n4, len(elig4))

    # 5. GOVERNED first_pass_line_denial_rate v4.2:
    #    line grain; exclude PR, reversals(22), duplicates(18),
    #    contractual reductions(45); real denials only
    elig5 = [
        service_line
        for service_line in adjudicated
        if service_line.clp02 != 22
        and service_line.group != "PR"
        and service_line.carc not in DUPLICATE
        and service_line.carc not in CONTRACTUAL_REDUCTION
    ]
    n5 = sum(
        1
        for service_line in elig5
        if service_line.clp02 == 4 and service_line.carc in DENIAL_CARCS
    )
    d5 = pct(n5, len(elig5))

    # 6. AUTH-DEFECT-ONLY (root-cause slice): CARC 197 family / eligible lines
    n6 = sum(
        1
        for service_line in elig5
        if service_line.clp02 == 4 and service_line.carc in {197, 198, 199}
    )
    d6 = pct(n6, len(elig5))

    return [
        (
            "1. Naive header + rejections unioned (ungoverned default)",
            d1,
            len(all_claims),
        ),
        ("2. Header grain, +dupes +reversals", d2, len(adj_claims)),
        ("3. Line grain, PR+dupes+reversals all counted", d3, len(adjudicated)),
        ("4. Line grain, excl reversals+dupes, keep PR", d4, len(elig4)),
        ("5. GOVERNED first_pass_line_denial_rate v4.2", d5, len(elig5)),
        ("6. Auth-defect-only slice (CARC 197 family)", d6, len(elig5)),
    ]


if __name__ == "__main__":
    lines = gen()
    rows = six_definitions(lines)
    print(
        f"\nSynthetic quarter: {len(lines):,} rows "
        f"({len({service_line.claim_id for service_line in lines}):,} claims)\n"
    )
    print(f"{'Definition':<52}{'Rate':>8}{'Denominator':>14}")
    print("-" * 74)
    for name, rate, den in rows:
        print(f"{name:<52}{rate:>7}%{den:>14,}")
    vals = [r[1] for r in rows]
    print("-" * 74)
    print(
        f"SPREAD: {min(vals)}%  ->  {max(vals)}%   "
        f"({round(max(vals) / max(min(vals), 0.1), 1)}x)   on IDENTICAL data\n"
    )
