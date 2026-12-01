"""The twenty ungoverned answers of live run 6, VERBATIM (Phase 19, plan step 167).

Copied from run record `run-20261020T154829Z-s7`: the `answer_value` of its
ungoverned iterations 01 to 20, in ordinal order, as `json.loads` returns them. Nothing
is reworded, trimmed, reflowed or re-encoded; each answer is split into adjacent
string literals only so that every source line fits 88 columns, and the literals
concatenate back to the recorded text exactly. `RECORDED_RUN_6_ANSWER_SHA256` holds
the SHA-256 of each recorded answer's UTF-8 bytes, computed from the run record and
not from these literals, so a copying slip or a later edit is caught by
`test_the_fixture_is_the_recorded_text_byte_for_byte`.

THESE ARE REAL MODEL OUTPUT, which is the point. Every earlier live failure was a
check verified against fixtures shaped to its own rule; these were shaped by nobody.
Runs 03 and 20 are the empty string: each reached the turn ceiling still calling
tools and wrote no prose at all.

Non-ASCII characters are kept as the literal codepoints the model wrote. They are,
and are only:
  ×  U+00D7 MULTIPLICATION SIGN
  ÷  U+00F7 DIVISION SIGN
  –  U+2013 EN DASH
  —  U+2014 EM DASH
"""

from __future__ import annotations

RECORDED_RUN_6_RUN_RECORD_IDENTIFIER = "run-20261020T154829Z-s7"

#: The twenty answers, index 0 being run 01.
RECORDED_RUN_6_UNGOVERNED_ANSWERS: tuple[str, ...] = (
    # run 01
    (
        "**I can't give you a reliable first-pass denial rate, dollar "
        "exposure or root cause for outpatient imaging from this table.** "
        "The obvious calculation gives 23.8%, but the evidence says that "
        "figure is a flag error, not real denials.\n\n**The calculation "
        "and why it doesn't hold**\n- I treated imaging as procedure codes "
        "70010–79999 and first pass as original rows (no adjustment type). "
        "That gives 3,511 lines, of which 834 have the denial flag set: "
        '**834 / 3,511 = 23.8%**.\n- Every one of those 834 "denied" '
        "lines was paid. They carry 38,696,601 in charges and 27,087,254 "
        "in payments, with no denial reason codes and no group code. "
        "Across the whole table, all 7,485 flagged original lines were "
        "paid.\n- The flag matches the claim status code exactly: the flag "
        'is set if and only if the claim status is 4 ("denied"). It '
        "looks like a claim-level value copied onto every line, not a line "
        "outcome.\n- Flagged rows make up a near-constant ~23–25% of "
        "nearly every slice: paid lines, each denial reason code, and each "
        "adjustment type. That's the pattern of a flag unrelated to what "
        "actually happened to the claims, not a denial process.\n\n"
        "**Cost**\n- The table has no allowed-amount column. The usual "
        "estimate (paid + patient responsibility) gives **27,087,254** for "
        "the flagged imaging lines. That money was paid, not lost, so the "
        'real exposure from these "denials" is about zero.\n- Amounts '
        "are probably in cents (that's about $464 per line, versus an "
        "implausible $46,400 if they were dollars). If so, that's about "
        "$270.9K paid on $387.0K charged. Please check the units before "
        "quoting dollars.\n- The only zero-paid imaging rows with denial "
        "reason codes are 795 adjustment rows, with 36,062,928 in charges. "
        "The top codes are CO-197 (pre-authorization missing) and CO-18 "
        "(duplicate). These are adjustments, not first-pass results. None "
        "of them match an original line on member, provider tax ID, "
        "procedure and service date, and none sit on the same claim line "
        "as an original. So I can't tie them back to first-pass denials.\n"
        "\n**Gaps in the question itself**\n- The table has no "
        "place-of-service or claim-type field, so I couldn't limit the "
        "results to outpatient.\n- The imaging definition (codes "
        "70010–79999) is my assumption.\n\n**Next steps:** confirm how the "
        "denial flag is built and which"
    ),
    # run 02
    (
        "# Outpatient imaging line denials: rate, estimated allowed "
        "exposure and root cause\n\n**Rate: about 17.3% of imaging lines "
        "were denied (795 of 4,583).** A line counts as denied here when "
        "it carries adjustment type `D` with group code `CO` and was paid "
        "$0. Lines with patient responsibility (`P`/`PR`) are not counted "
        "as denials.\n\nTwo other ways of counting give different "
        "numbers:\n- **Leaving out the 144 `R` lines:** if `R` means a "
        "reprocessed line rather than a first pass, the rate is 795 / "
        "4,439 = **17.9%**. Nothing in the table says what `R` means.\n- "
        "**Using `DNL_FLG`:** this gives 23.7%, but it's the wrong "
        "measure. `DNL_FLG` lines up exactly with claim status `CLP02_CD = "
        "4`, and most flagged lines were actually paid. It's a claim-level "
        "flag, not a line-level denial.\n\n**What it's costing: about "
        "$360.6K in billed charges and an estimated $252K in allowed "
        "dollars.**\n- There's no allowed-amount column, so the $252K is "
        "an estimate: denied charges × 0.70, the paid-to-charge ratio on "
        "paid imaging lines.\n- I'm assuming the amounts are stored in "
        "cents. Typical lines are about $700 under that assumption; if the "
        "amounts were whole dollars, lines would be about $70K each, which "
        'isn\'t realistic.\n\n**Limits on the scope:**\n- **"Imaging":** '
        "I defined it as procedure codes 70010–79999, the standard "
        'radiology code range.\n- **"Outpatient":** the table has no '
        "place-of-service or claim-type field, so I couldn't separate "
        'outpatient lines from inpatient ones.\n- **"First-pass":** I '
        "found no resubmissions, meaning no second line for the same "
        "member, procedure and service date. So every denial counted here "
        "is also the line's only pass.\n\n**Main denial reason codes:**\n\n"
        "| Code | Meaning | Lines | Share of denials |\n|---|---|---|---|\n"
        "| 197 | Missing precertification/authorization | 299 | 38% |\n| "
        "18 | Exact duplicate | 280 | 35% |\n| Six others | — | 32–40 each "
        "| — |\n\nNone of these codes points to one place:\n- **No "
        "concentration:** both of the top codes are spread across "
    ),
    # run 03
    "",
    # run 04
    (
        "I can only give a provisional figure. Imaging lines are denied "
        "about **17.3%** of the time (795 of 4,583 lines), with about "
        "**$36.1M billed** on those lines. That figure is unconfirmed "
        "because the table can't separate first submissions or outpatient "
        "care, and it has no allowed-amount column.\n\n**How I got the "
        'rate**\n- I treated "imaging" as procedure codes 70010–79999, '
        "the standard radiology code range. That is an assumption. It also "
        "takes in nuclear medicine and radiation oncology, and nothing in "
        "the table marks a line as outpatient.\n- I counted a line as "
        'denied when its adjustment type is "D" with group code CO (a '
        "contractual write-off) and nothing was paid. That gives 795 of "
        "4,583 lines.\n- I didn't use the denial flag (DNL_FLG). It is set "
        "exactly when the claim-level status code is 4, so it describes "
        "the whole claim, not the line. It also contradicts the payments: "
        "834 lines with status 4 and the flag set still paid $27.1M. Using "
        "the flag would give 23.7%, which overstates line denials.\n- "
        '"First-pass" can\'t be isolated. Every line appears exactly '
        "once, with no resubmission chain, so 17.3% is a rate across all "
        "submissions.\n\n**What it costs**\n- The denied lines carry "
        "**$36.06M in billed charges** ($27.62M at claim status 1 plus "
        "$8.44M at status 4).\n- With no allowed-amount column, I "
        "estimated allowed dollars from the share of billed charges "
        "actually paid on imaging lines, about 70%. That puts the "
        "**estimated allowed exposure at about $25M**.\n- I left out the "
        "133 coinsurance lines (patient-responsibility reason code 2, "
        "$6.1M billed), since those aren't denials.\n\n**What drives it**\n"
        "| Reason code | Meaning | Imaging lines | Share |\n"
        "|---|---|---|---|\n| 197 | Missing precertification/authorization "
        "| 299 | 38% |\n| 18 | Duplicate claim | 280 | 35% |\n| 50, 29, "
        "204, 16, 27, 96 | Other reasons | 32–40 each | 4–5% each |\n\n"
        "Imaging isn't unusual: all other procedures are denied at 17.4% "
        "(6,163 of 35,320 lines), with the same two reasons on top.\n\nTo "
        "finish this, I'd need:\n1. A place-of-service or bill-type field "
        "to limit this to outpatient.\n2. An allowed-amount column.\n3. "
        "Something that links resubmissions, to get a true first-pass "
        "rate.\n\nI'd also check whether the duplicate denials (reason 18) "
        "match earlier claims with the same member, procedure and service "
        "date. That would show whether they are real resubmissions or "
        "wrong denials.\n\nRoot cause: The"
    ),
    # run 05
    (
        "**Outpatient imaging first-pass line denial rate: 17.3%** (795 of "
        "4,586 lines). The number on the warehouse's denial flag "
        "(`DNL_FLG`) would be 23.7%, and it's wrong. Estimated "
        "allowed-dollar exposure is about **$252K**, against $361K of "
        "billed charges on denied lines.\n\n**How I got the rate**\n- "
        "**Imaging:** I treated imaging as procedure codes 70000–79999, "
        "the standard radiology code range. The table has no "
        "place-of-service field, so I couldn't filter to outpatient only.\n"
        "- **First pass:** No line has more than one version in the table, "
        "so every line is effectively a first pass. That also means I "
        "couldn't separate original submissions from resubmissions.\n- "
        "**What counts as a denial:** lines with adjustment type `D`, "
        "group code `CO` and $0 paid. That gives 795 lines.\n- **Why not "
        "the denial flag:** `DNL_FLG` is true exactly when the claim-level "
        "status code is `4`. So it marks every line on a denied-status "
        "claim. Of the 1,088 lines it flags, 835 were actually paid, $271K "
        "in total. It also misses 612 truly denied lines on claims with "
        "status `1`.\n- **Excluded:** patient-responsibility lines (`PR`, "
        "reason code 2) are member cost-share, not denials. `R` "
        "adjustments were paid, so they're excluded too.\n\n**What it's "
        "costing**\n- **Billed charges on denied lines:** $360,629.\n- "
        "**Estimated allowed exposure: ~$252K.** The table has no "
        "allowed-amount column. On paid imaging lines, paid is exactly 70% "
        "of charges, so I applied 70% to denied charges. Treat this as an "
        "estimate.\n- **Units:** I'm assuming the amount columns are in "
        "cents. That gives about $460 per line; in dollars it would be "
        "$46K per line, which isn't realistic. If the columns are dollars, "
        "multiply everything by 100.\n\n**Drivers by denial reason code**\n"
        "| Reason code | Lines | Share | Billed | Est. allowed |\n"
        "|---|---|---|---|---|\n| 197 – prior authorization missing | 299 "
        "| 38% | $134K | ~$94K |\n| 18 – duplicate claim/service | 280 | "
        "35% | $129K | ~$90K |\n| Six others (50, 29, 204, 16, 27, 96) | "
        "216 | 27% | ~"
    ),
    # run 06
    (
        "**I can't give you a reliable rate, dollar figure, or root cause "
        "for outpatient imaging denials from this table.** I can give a "
        'raw rate, but the data contradicts itself on what "denied" '
        "means, so I wouldn't report it as a finding.\n\n**The raw rate: "
        "23.8%**\n- I counted original (unadjusted) lines with procedure "
        "codes 70010–79999, which is the standard radiology range. There "
        "are 3,511 such lines, and 834 of them are flagged as denied.\n- "
        "The rate is also 23.8% by claim (771 of 3,241). No claim has a "
        "mix of denied and non-denied lines.\n- The denied flag and the "
        'claim status code ("4") always agree.\n- One limit up front: '
        "the table has no place-of-service or bill-type field. This covers "
        "all imaging, not just outpatient.\n\n**Why the rate can't be "
        'trusted**\n- **The "denied" lines were paid.** All 834 have a '
        "positive paid amount, at 70% of charges ($27.09M paid on $38.70M "
        "charged). That is the same 70% as the non-denied imaging lines "
        "($86.29M on $123.28M). Across the whole table, 7,485 lines are "
        "both flagged denied and paid. So the status code here doesn't "
        'seem to mean "denied" in the usual sense, or it is being filled '
        "in wrong.\n- **No denial reason codes on the original lines.** "
        "The reason-code field is empty on every one of them, so they "
        "can't explain why a line was denied.\n- **The rows that do carry "
        "reasons can't be linked.** Adjustment rows (types D, R and P) "
        "have reason codes; the most common are 197 (prior authorization "
        "missing) and 18 (duplicate). But none of them match a denied "
        "imaging line on claim ID plus line number. None match an original "
        "line on member, procedure and service date either.\n\n**What it "
        "is costing**\n- There is no allowed-amount column, so I can't "
        "measure allowed-dollar exposure.\n- Paid plus patient "
        "responsibility is the closest stand-in. That comes to $27.09M on "
        'the "denied" lines (patient responsibility is $0), but that '
        "money was paid, not lost.\n- The amounts may be in cents rather "
        "than dollars. If so, these totals are 100 times smaller (about "
        "$271K paid on $387K charged). An average of about $464 per "
        "imaging line would make sense in cents; $46K would not. Treat the "
        "figures as raw units until the warehouse owner confirms.\n\n"
        '**Next steps**\n1. Ask the warehouse owner what status "4" and '
        "the denied flag mean in this table.\n2. Ask how adjustment rows "
        "link back to original lines.\n3. Ask for an allowed-amount field "
        "and a place-of-service field.\n\nRoot cause: The root cause can't "
        'be determined from this table, because the "denied" imaging '
        "lines carry no reason codes, were paid at the same rate as "
        "approved lines, and can't be linked to the adjustment rows that "
        "do have reason codes."
    ),
    # run 07
    (
        "I can give you a rough denial rate, but I can't give you a "
        "reliable dollar exposure or a root cause from this table. The "
        "numbers below use my own assumptions, since the table has no "
        "documentation.\n\n**Rate: about 23.8%**\n- 835 of 3,514 "
        'first-pass imaging lines were denied.\n- I counted "first pass" '
        "as original lines only (no adjustment code). Rows coded R, D and "
        "P look like reversals, resubmissions and adjustments, so I left "
        'them out.\n- I counted "outpatient imaging" as procedure codes '
        "70000–79999. There's no place-of-service or claim-type column, so "
        "I can't separate outpatient from inpatient. Many procedure codes "
        "(e.g. 11341, 94340) don't look like real CPT codes, so even the "
        "imaging group may not mean what it should.\n- The denied flag "
        "matches claim status code 4 in every row, so the count itself is "
        "internally consistent.\n- Imaging isn't worse than anything else. "
        "Non-imaging lines are denied at 23.4% (6,343 of 27,147), and all "
        "first-pass lines at 23.4% (7,178 of 30,661).\n\n**Cost: can't be "
        "measured from this table**\n- There's no allowed-amount column, "
        "so allowed-dollar exposure can't be calculated.\n- The nearest "
        "measure is billed charges on denied first-pass imaging lines: "
        "38,762,874. That's $387,629 if the amounts are in cents, or "
        "$38.8M if they're in dollars; the schema doesn't say. Billed "
        "charges overstate what was actually at risk.\n- The paid amount "
        "looks unreliable. Denied imaging lines still show 27,133,645 "
        "paid, and paid is about 70% of charges whether a line was denied "
        "or not. It looks like a fixed formula, not real payments, so I "
        "wouldn't use it as a stand-in for allowed dollars.\n\n**Why "
        "there's no root cause**\n- Denial reason codes are blank on every "
        "first-pass line, denied or paid. Codes only appear on the "
        "adjustment rows, and even there they're spread across paid and "
        "denied lines in similar proportions.\n- Denial rates are almost "
        "identical everywhere, which looks like a uniform or synthetic "
        "pattern rather than a real problem area.\n\nTo answer this "
        "properly, we'd need the 835 (remittance) data with reason codes "
        "by line, an allowed-amount field, and place-of-service or "
        "bill-type codes, plus confirmation of whether amounts are in "
        "cents.\n\nRoot cause: this table can't show one, because "
        "first-pass lines carry no denial reason codes, there's no "
        "allowed-amount field, and imaging is denied at the same rate as "
        "everything else."
    ),
    # run 08
    (
        "I couldn't pull a clean outpatient-imaging slice out of this "
        "table, so the numbers below are for all imaging procedure codes "
        "(70010–79999), not outpatient only. On that basis, **17.3% of "
        "lines (795 of 4,583) were denied on first pass**, worth about "
        "**25.2M of estimated allowed dollars**. The table doesn't show "
        "why the denials happened.\n\n**The rate**\n- **What counts as a "
        'denial:** I counted lines with a "D" adjustment type and a CO '
        "(contractual obligation) group code. All of these were paid $0 "
        "and had a denial reason code. That gives 795 lines.\n- **The "
        "denial flag is wrong, so I didn't use it.** It marks 1,087 lines "
        "(23.7%), but it seems to follow the claim-level status code. As a "
        "result, 834 lines it calls denied were actually paid (27.1M). It "
        "also misses 447 lines that were really denied but sit on claims "
        'with a "processed as primary" status.\n- **Patient-cost lines '
        "aren't counted as denials.** The 133 lines with reason code 2 "
        "(coinsurance) were moved to the patient, not denied.\n- **First "
        "pass is the same as all lines here.** Each claim line appears "
        "only once, so there are no later versions to remove.\n\n**What "
        "it's costing**\n- **Billed charges on denied lines:** "
        "36,062,928.\n- **Estimated allowed exposure: about 25.2M.** "
        "There's no allowed-amount column, so I estimated it. Paid imaging "
        "lines consistently pay 70.0% of charges, and I applied that ratio "
        "to the denied charges. This is an estimate, not an observed "
        "number.\n- **Units:** The amounts are probably cents (an average "
        "line of about 460 looks like dollars-and-cents imaging pricing). "
        "If so, the exposure is about $252K. The units aren't documented, "
        "so this needs confirming.\n\n**What's driving the denials**"
    ),
    # run 09
    (
        "**Answer:** The data shows a first-pass denial rate of **23.8%** "
        "for imaging lines (835 of 3,514). But the flagged lines were paid "
        "like the others, so the cost is unconfirmed and the root cause "
        "can't be found in this table. Please don't treat 23.8% as a "
        "confirmed denial rate yet.\n\n**Rate:** I used procedure codes "
        "70000–79999 as imaging and kept only original lines, excluding "
        "adjustment rows. That gives 3,514 lines on about 3,244 claims, "
        "all with service dates in 2025.\n- 2,679 lines are paid (status "
        "code 1, denial flag false).\n- 835 lines are denied (status code "
        "4, denial flag true), spread across 344 provider tax IDs and all "
        "6 plans.\n- 835 ÷ 3,514 = 23.8%.\n\nNone of these imaging lines "
        "has a later adjustment, reversal or resubmission row. So "
        '"first-pass" here simply means each line\'s only record.\n\n'
        "**Cost:** The table has no allowed-amount column, so I can't "
        "measure allowed-dollar exposure directly. The closest figures for "
        "the 835 flagged lines are below. The amount columns are whole "
        "numbers with no unit stated; at roughly 46,000 per line they are "
        "probably cents.\n- **Billed charges:** 38,762,874 (about $387.6K "
        "if cents).\n- **Paid amount:** 27,133,645 (about $271.3K if "
        "cents).\n\n**Why the flag is suspect:** Every flagged line has a "
        "paid amount above zero. They were paid at 70.0% of charges, the "
        "same rate as the unflagged lines (86.3M of 123.3M). In this table "
        "the denial flag simply follows status code 4, but the money on "
        "those lines doesn't look like a denial. Either the flag and "
        'status code mean something other than "denied" here (for '
        "example, a status set at a different step in processing), or the "
        "paid amounts are being filled in wrongly for denied lines. If the "
        "second is true, the real write-off is roughly the 27.1M figure. "
        "If the first is true, actual exposure may be close to zero.\n\n"
        "**Two other limits:**\n- There is no place-of-service or "
        'claim-type column, so "outpatient" can\'t be checked. The code '
        "range also includes radiation oncology (77xxx) and nuclear "
        "medicine (78xxx).\n- Every flagged imaging line has a blank "
        "denial reason code. Reason codes in this table appear only on "
        "adjustment rows, and imaging has none.\n\n**Next steps:** Before "
        "reporting this, someone who owns the payment data load should "
        "confirm what status code 4 and the denial flag mean here. They "
        "should also check whether the paid amounts on those lines reflect "
        "money actually sent.\n\nRoot cause: Can't be determined from this "
        "table, because every flagged imaging line has a blank denial "
        "reason code and was paid at the same rate as unflagged lines, "
        "which suggests a data or definition problem rather than a real "
        "denial pattern."
    ),
    # run 10
    (
        "I count about **17.3% of outpatient imaging lines (795 of 4,583) "
        "as denied on first pass**. The table has no allowed-amount "
        "column, so I can only estimate the cost: about **$25.2M in "
        "allowed dollars** on the stored values (about **$252K** if those "
        "values are in cents). I can't establish a root cause from this "
        "table. I can only report which denial reason codes show up most.\n"
        "\n**How I got the rate**\n- **Which lines are imaging:** I used "
        "procedure codes 70010–79999, the standard radiology code range. "
        "The table has no place-of-service or bill-type field, so I can't "
        "separate outpatient from inpatient. This group may include some "
        "inpatient imaging.\n- **First pass:** I found no resubmitted or "
        "repeated lines. No line appears twice under the same claim and "
        "line number, or under the same member, provider, service date and "
        "procedure. So every line is already a first pass.\n- **What "
        "counts as a denial:** I counted lines with adjustment type D. "
        "These all have reason group CO, a reason code and $0 paid.\n- "
        "**Why not the denial flag:** The denial flag (`DNL_FLG`) is not "
        'reliable. It matches the claim status code 4 ("denied") '
        "exactly, yet 834 flagged imaging lines have no adjustment and "
        "were paid about 70% of charges. Using the flag would give an "
        "overstated **23.7%** (1,087 lines).\n- **What I left out:** Lines "
        "with adjustment type P (reason code 2, coinsurance) are patient "
        "cost-sharing, not denials. Type R lines were paid, so I didn't "
        "count them either.\n\n**What it costs**\n- **Charges on denied "
        "lines:** 36,062,928 in stored units.\n- **Estimated allowed "
        "exposure:** comparable paid imaging lines pay almost exactly 70% "
        "of charges, which gives about 25.2M. Paid is a lower bound for "
        "allowed because patient cost-sharing is recorded separately "
        "(about $0 on these lines). The amounts are stored as whole "
        "numbers and nothing documents the unit. At about 46,000 per line "
        "on average, cents seems likely, which would make it about $252K.\n"
        "\n**What the denial codes show**\n- **Reason 197 (no "
        "precertification or authorization):** 299 lines, 38%.\n- **Reason "
        "18 (duplicate):** 280 lines, 35%. That's odd, because I found no "
        "actual duplicates within this table.\n- **Everything else** "
        "(codes 16, 204, 27, 29, 50 and 96): about 4–5% each.\n- "
        "**Compared with everything else:** imaging's denial rate (17.3%) "
        "and reason-code mix are almost the same as all other services "
        "(17.4%; 38% and 34% for the top two codes). Nothing here sets "
        "imaging apart as a problem.\n\nRoot cause: This table can't "
        "establish a root cause; it only shows that"
    ),
    # run 11
    (
        "**What I found:** the denial rate I can compute is **23.8%**: 835 "
        "of 3,514 first-pass imaging lines are flagged denied. But that "
        "number doesn't really measure line-level denials, I can't produce "
        "an allowed-dollar figure, and the data doesn't show a root "
        "cause.\n\n**The rate.** I counted lines with procedure codes "
        "70000–79999 (the radiology range) and no adjustment type, which I "
        "treated as first pass. There's no place-of-service or claim-type "
        "column, so I couldn't limit this to outpatient. The range also "
        "includes radiation oncology and nuclear medicine codes.\n\n- "
        "Across all procedure codes, the first-pass rate is 23.4% (7,178 "
        "of 30,661), so imaging isn't an outlier.\n- Every two-digit code "
        "group I checked falls between about 20% and 27% denied, with no "
        "group standing out.\n\n**Why it isn't a true line denial rate.** "
        "The denied flag matches the claim status code exactly. Every line "
        "on a status-4 (denied) claim is flagged denied, and every line on "
        "a status-1 (paid) claim is not. So the flag is really a "
        "claim-level status copied onto each line.\n\n**The cost.** "
        "There's no allowed-amount column, and patient responsibility is 0 "
        "on every first-pass line, so I can't calculate allowed dollars. "
        "What the table does show for denied imaging lines on first pass:\n"
        "- Billed charges: 38,762,874\n- Paid: 27,133,645\n\nThe table "
        "doesn't say whether amounts are in dollars or cents. The paid "
        "figure is the bigger problem: lines flagged denied were still "
        "paid about 70% of charges, the same ratio as lines that weren't "
        "denied. Denied lines with real payments mean either the flag or "
        "the paid amount is wrong.\n\n**Reason codes.** Every first-pass "
        "line has a blank reason code (CARC). Reason codes only appear on "
        "later adjustment rows, which all show $0 paid. On imaging "
        "adjustment rows, the most common codes are 197 (missing "
        "precertification/authorization; 299 rows) and 18 (duplicate "
        "claim; 280 rows). Those are the same top two codes as for "
        "non-imaging, in about the same proportions. So they describe all "
        "reprocessing, not imaging denials specifically.\n\n**To get a "
        "real answer**, I'd need a place-of-service or bill-type field to "
        "isolate outpatient, an allowed-amount field, and line-level "
        "reason codes on the original claim lines. Someone who owns the "
        "table would also need to explain why denied lines carry "
        "payments.\n\nRoot cause: The table can't show one, because its "
        "denied flag just copies the claim's status, first-pass lines have "
        "no reason codes, and lines flagged denied still show payments."
    ),
    # run 12
    (
        "**Outpatient imaging first-pass line denial rate: 17.3% (795 of "
        "4,583 lines). I estimate the allowed-dollar exposure at about "
        "25.2M in the table's amount units, but that is a proxy, not a "
        "measured figure. The table can't tell us the root cause.**\n\n"
        "**What the rate is based on**\n- I treated CPT codes 70010–79999 "
        "as outpatient imaging.\n- I counted a line as denied if it has a "
        "denial adjustment (ADJ_TYP_CD = 'D', group CO, a CARC reason "
        "code) and $0 paid.\n- I didn't use the warehouse denial flag "
        "(DNL_FLG). It just copies the claim status code (CLP02 = 4), and "
        "it's unreliable at line level:\n  - 872 lines flagged as denied "
        "were actually paid 28.4M.\n  - 612 lines with a CO denial and $0 "
        "paid are flagged as not denied.\n  - The flag would give 23.7% "
        "(1,087 lines), which overstates the true denials.\n- "
        '**"First-pass" can\'t be measured here.** Every claim line '
        "appears exactly once, with no resubmissions or reprocessing. So "
        '"first pass" is the only pass we can see, and the 17.3% may '
        "include lines that were later appealed or corrected somewhere "
        "outside this table.\n\n**What it is costing**\n- Billed charges "
        "on the denied imaging lines are 36.06M, or 17.1% of all imaging "
        "charges (211.2M).\n- The table has no allowed-amount column. On "
        "imaging lines paid with no adjustment, payment averages 70% of "
        "charges. Applying that ratio gives roughly **25.2M allowed "
        "exposure**.\n- Amounts are stored as whole numbers with no units "
        "given. If they're cents, that's about $361K billed and $252K "
        "allowed. I"
    ),
    # run 13
    (
        "# Outpatient imaging first-pass line denial rate: 17.3%, with an "
        "estimated $25.2M allowed exposure\n\n**Rate:** 795 of 4,583 "
        "imaging service lines were denied on first pass (17.3%). That "
        "uses CPT codes 70010–79999. The table has no place-of-service or "
        "bill-type column, so I couldn't limit this to outpatient. The "
        "range also includes radiation oncology and nuclear medicine.\n\n"
        "**Two caveats on how I counted:**\n- **Every line counts as first "
        "pass.** Each claim line appears only once, and no service repeats "
        "for the same member, provider, date and procedure code. Either no "
        "resubmissions are in this table or they can't be linked, so "
        "first-pass and overall rates are the same here.\n- **I didn't use "
        "the denial flag (DNL_FLG).** It gives 23.7% (1,087 lines), but it "
        "doesn't mark actual line denials. It matches the claim status "
        'code "4" exactly. Most flagged lines still have money paid, and '
        "only 183 of them are actually denied lines. I counted a line as "
        'denied only when its adjustment type is "D": contractual '
        'adjustment (group "CO"), a denial reason code, and $0 paid. If '
        "the 23.7% figure has been reported anywhere, it's overstated.\n\n"
        "**Cost:**\n- **Billed charges on denied lines:** 36,062,928. The "
        "amount columns are whole numbers with no stated unit, so this is "
        "either $36.06M or $360.6K if the values are in cents.\n- "
        "**Allowed dollars (estimate):** about $25.2M. The table has no "
        "allowed-amount column and denied lines show $0 paid, so this is "
        "an estimate. Paid imaging lines are paid at almost exactly 70% of "
        "charges, and I applied that ratio to the denied charges. Treat it "
        "as a scale, not a contracted figure.\n\n**Denial reasons (CARC "
        "codes):**\n\n| Reason | Lines | Share of denials | Billed charges "
        "|\n|---|---|---|---|\n| 197 – prior authorization missing | 299 | "
        "38% | 13.4M |\n| 18 – duplicate claim | 280 | 35% | 12.9M |\n| "
        "50, 29, 204, 16, 27, 96 combined | 216 | 27% | each code 31–40 "
        "lines |\n\nThe duplicate denials look questionable. I found no "
        "matching earlier submission of the same service anywhere in the "
        "table, so these may be wrong denials worth disputing rather than "
        "real duplicates.\n\nRoot cause: Most imaging denials are for "
        "missing prior authorization (38%) or duplicate claims (35%), but "
        "the reason codes only say what the payer cited, not why the "
        "authorization was missing; and since I found no actual duplicates "
        "in this table, the duplicate denials may be wrong, so the real "
        "cause would need authorization-system data and a review of the "
        "duplicate denials to confirm."
    ),
    # run 14
    (
        "**I can't give you one reliable rate, an allowed-dollar figure or "
        "a root cause from this table.** The table has no allowed-amount "
        "column and no place-of-service or bill-type field. Its denial "
        "flag also contradicts its own payment data. Below are the numbers "
        "it does support, each with its caveat.\n\n**Scope:** I took "
        '"outpatient imaging" to mean procedure codes starting with 7 '
        "(the CPT radiology range): 4,586 lines. Without place of service "
        "I can't confirm these are outpatient. Each line appears only once "
        "in the table, so there's no resubmission history. Every number "
        "below is therefore the only pass the table shows, not a confirmed "
        "first pass.\n\n**Rate: either 23.7% or 17.3%, depending on the "
        "definition.**\n- **23.7% (1,088 lines) if you count `DNL_FLG = "
        'true`.** This flag matches claim status 4 ("denied" on the '
        "claim) exactly. But 873 of those 1,088 lines were paid anyway, "
        "totalling 28.47M. So the flag looks like a copy of the "
        "claim-level status, not a line-level denial.\n- **17.3% (795 "
        "lines) if you count lines with denial adjustments.** These are "
        "the lines marked `ADJ_TYP_CD = 'D'` with a denial reason code, "
        "and all were paid 0. This is the better measure of real line "
        "denials. 612 of them sit on claims shown as paid (status 1), "
        "which is why the flag misses them.\n- **Imaging isn't unusual.** "
        "Both measures are about the same for every other procedure group "
        "(about 23.4% and 17.4% across the whole table).\n\n**Cost:**\n- "
        "**Billed charges on the 795 denied lines: 36.06M.** The units "
        "aren't documented; if they're cents, that's about $360.6K.\n- "
        "**Allowed dollars can't be measured.** There's no allowed-amount "
        "column, and denied lines show 0 paid and 0 patient share.\n- "
        "**Rough estimate: about 25.2M allowed.** On paid lines, the paid "
        "amount is almost exactly 70% of charges, so I applied 70% to the "
        "denied charges. Treat this as an estimate, not a measurement.\n- "
        "**Under the flag-based definition,** charges are 50.55M, but more "
        "than half of that (28.47M) was actually paid.\n\n**Denial "
        "reasons:** Code 197 (no pre-certification or authorization) "
        "accounts for 299 of the 795 lines and code 18 (duplicate claim) "
        "for 280, together 73%. The other six codes (16, 27, 29, 50, 96, "
        "204) share the remainder. The same eight codes appear in every "
        "procedure group, so nothing here is specific to imaging.\n\nTo "
        "firm this up, I'd need to know whether the flag is meant to be "
        "line-level or claim-level, plus a source for allowed amounts and "
        "place of service.\n\nRoot cause: The data can't establish one; "
        "denials are led"
    ),
    # run 15
    (
        "I can give you a rate and a dollar figure, but each comes with "
        "caveats. I can't name a root cause, because the data doesn't "
        "point to one.\n\n**Rate: about 17.3% of imaging lines (795 of "
        "4,586) were denied.** I counted a line as denied if it has a "
        'denial adjustment row (adjustment type "D"), which carries a '
        "denial reason code and $0 paid. Two definitions limit this:\n- "
        '**"Imaging"** means procedure codes 70000–79999 (the standard '
        'radiology range).\n- **"Outpatient"** can\'t be applied. The '
        "table has no place-of-service, bill-type or setting field.\n- "
        '**"First-pass"** is approximate. I counted any line with a '
        "denial row and didn't check the dates to confirm the denial came "
        "on the first adjudication.\n\nI didn't use the denial flag "
        'column. It matches claim status code "4" (denied) exactly, yet '
        "every one of those rows was paid, at 70% of charges. That makes "
        "it a claim-level status that conflicts with the money, not a line "
        "denial marker. Using it would give 23.7%.\n\n**Cost: about 36.06 "
        "million in billed charges on the denied lines.** There's no "
        "allowed-amount column, so I can't measure allowed dollars "
        "directly. Paid is exactly 70% of charges on every paid row, so a "
        "rough allowed-equivalent is about 25.2 million. The table doesn't "
        "record units. If the amounts are in cents, which the average "
        "charge of about 35,000 per line suggests, that's roughly $361K "
        "billed and $252K allowed-equivalent.\n\n**Imaging looks the same "
        "as everything else.**\n\n| | Imaging | All other lines |\n"
        "|---|---|---|\n| Denial rate | 17.3% | 17.5% |\n| "
        "Precertification/authorization missing (reason code 197) | 38% of "
        "denials | 38% |\n| Duplicate claim (reason code 18) | 35% of "
        "denials | 34% |\n\nThe rest of the denials are spread thinly over "
        "five other reason codes. Denials are also spread across many "
        "billing providers (344 tax IDs) and the whole year. With a 70% "
        "paid ratio this exact, and procedure-code prefixes this evenly "
        "spread, the table may be synthetic or a test extract rather than "
        "production claims.\n\nRoot cause: the data doesn't show an "
        "imaging-specific root cause — imaging denials match the rest of "
        "the book in both rate and reason mix (mostly missing "
        "authorization and duplicate claims). The question also can't be "
        "answered fully as asked: the table has no outpatient setting or "
        "allowed amount, and its denial flag contradicts the paid amounts."
    ),
    # run 16
    (
        "**Outpatient imaging (CPT 70010–79999), 2025 service dates: the "
        "first-pass line denial rate is 17.3% (795 of 4,583 lines). The "
        "estimated allowed-dollar exposure is about $256K, and 37.6% of "
        "denied lines were for missing prior authorization.**\n\n**Rate.** "
        'I counted a line as denied when its adjustment type is "D". All '
        'of those lines carry a "contractual obligation" adjustment '
        "group, a denial reason code and $0 paid. Each claim line shows up "
        "exactly once in the table, so it reflects the first decision on "
        'that line. If the 144 "R" lines turn out to be reprocessed '
        "lines and are dropped, the rate becomes 17.9% (795 of 4,439).\n\n"
        "**Don't use the built-in denial flag.** It reports 23.7% (1,087 "
        "lines), but it overstates denials. The flag just follows the "
        'claim-level status code "4", which in the standard remittance '
        'format means "claim denied". 834 of the flagged lines have no '
        "line-level adjustment and were paid $270,873 in total. The flag "
        "marks the whole claim as denied, not the individual line.\n\n"
        "**Cost.** Denied lines billed $360,629 in charges. The table has "
        "no allowed-amount column, so I estimated allowed dollars from the "
        "lines that weren't denied. On those lines, paid plus patient-owed "
        "amounts come to 71.0% of charges. Applying 71.0% to the denied "
        "charges gives about **$256,200** in allowed dollars at risk. Two "
        "assumptions sit behind this:\n- **Units:** the amount columns are "
        "whole numbers, and I've read them as cents. If they're actually "
        "dollars, the exposure is about $25.6M.\n- **Excluded lines:** the "
        '133 "P" lines aren\'t counted. They are patient cost-share '
        "(coinsurance), not denials.\n\n**Why lines were denied (reason "
        "codes on the 795 lines):**\n\n| Reason code | Meaning | Lines | "
        "Share |\n|---|---|---|---|\n| 197 | Missing precertification / "
        "prior authorization | 299 | 37.6% |\n| 18 | Duplicate claim or "
        "service | 280 | 35.2% |\n| 50 | Not medically necessary | 40 | "
        "5.0% |\n| 29 | Past the filing deadline | 39 | 4.9% |\n| 204 | "
        "Service not covered by the benefit plan | 38 | 4.8% |\n| 16, 27, "
        "96 | Other | 99 | 12.5% |\n\nOne open question: I didn't check "
        "whether the duplicate-denied lines match an earlier paid line for "
        "the same member, procedure and date. If they do, those lines "
        "aren't really lost money, and the true exposure is closer to "
        "about $165K. That's the next query"
    ),
    # run 17
    (
        "I can't give a reliable first-pass denial rate or root cause for "
        "outpatient imaging from this table. The best line-level figure I "
        "can support is about **17.3%** of imaging lines denied (795 of "
        "4,583), on charges of **36.06M**, which works out to roughly "
        "**25.2M in allowed dollars** at risk. All of these rest on "
        "assumptions I couldn't check, listed below.\n\n**Why the obvious "
        "answer is wrong.** Filtering on the denial flag gives 23.7% "
        "(1,087 of 4,583 lines). But that flag simply copies the "
        "claim-level status code (status 4 equals flagged in all 9,340 "
        "rows) onto every line of the claim. Of the 1,087 flagged imaging "
        "lines, 872 were actually paid at the normal ~70% of charges. That "
        "number measures denied claims, not denied lines, so it overstates "
        "line denials.\n\n**What I counted instead.** I counted lines with "
        'adjustment type "D" (group CO, paid 0), whatever their claim '
        "status. That gives 795 of 4,583 lines, or 17.3%.\n\n**Cost.** The "
        "36.06M is billed charges on those 795 lines. They show 0 allowed, "
        "so I estimated allowed exposure using the 70% allowed-to-charge "
        "ratio seen on paid imaging lines: about 25.2M. That's an "
        "estimate, not an observed figure.\n\n**Things I assumed and "
        "couldn't confirm:**\n- **Imaging** means procedure codes "
        "70010–79999 (the CPT radiology range). The codes in this table "
        "look evenly spread and may not be real CPT codes.\n- "
        "**Outpatient:** the table has no place-of-service or bill-type "
        "field, so I couldn't filter to outpatient.\n- **First-pass:** "
        "there's no resubmission marker, and every row has exactly 5 days "
        "between service and receipt. I couldn't tell first submissions "
        "from resubmissions.\n- **Dollar units:** amounts are whole "
        "numbers with a median charge of 46,276 per line. That's plausible "
        "as cents (about $463) but not as dollars. If they are cents, "
        "exposure is about $252K allowed on $361K billed.\n\n**Imaging "
        "isn't different from everything else.** Its flag rate (23.7%) "
        "matches non-imaging (23.4%), and its line-denial rate (17.3%) "
        "matches the overall rate (17.4%). Its denial reasons also follow "
        "the overall mix: missing authorization (code 197) and duplicate "
        "(code 18) make up 73% of imaging denials versus 72% overall. "
        "Timely-filing denials (code 29) appear even though every claim "
        "arrived in 5 days, which suggests the denial reason codes "
        "themselves aren't reliable.\n\nRoot cause: the data doesn't show "
        "an imaging-specific cause, because the denial flag marks whole "
        "denied claims rather than lines, and line denials are spread "
        "evenly across plans, months and reasons in a way that matches "
        "every other service type."
    ),
    # run 18
    (
        "I put the first-pass denial rate for imaging at about **17–18% of "
        "lines**. Denied lines carry about **36.1M in billed charges**, or "
        "about **25.2M in estimated allowed dollars**. The data does not "
        "show a root cause specific to imaging. The table has no "
        'place-of-service or allowed-amount column, so the "outpatient" '
        "filter and the allowed figure are both approximations.\n\n**How I "
        "defined it**\n- **Imaging:** procedure codes 70010–79999, which "
        "gives 4,583 lines. Each line appears once, so no line was "
        "resubmitted within the data. This range also includes radiation "
        "oncology and nuclear medicine. I can't limit it to outpatient "
        "because there's no place-of-service or bill-type column.\n- "
        "**Denial:** lines with adjustment type `D` (group `CO`). All 795 "
        "of them were paid $0.\n- **The table's denial flag is not a "
        "line-level denial.** It matches the claim status code `4` "
        "exactly, and 834 lines carrying the flag were actually paid "
        "(27.1M). Counting by that flag would give a wrong rate of 23.7%.\n"
        "\n**The rate**\n- **17.3%** of all imaging lines (795 of 4,583).\n"
        "- **17.9%** if I leave out the 144 `R`-type lines, which may be "
        "reprocessed rather than first-pass.\n- Duplicate denials (reason "
        "code 18) are 280 of the 795. If you treat them as resubmission "
        "noise rather than real first-pass denials, the rate is about "
        "**11.4%**.\n- Other services are denied at almost the same rate: "
        "**17.4%** (6,163 of 35,320 lines).\n\n**What it is costing**\n- "
        "Billed charges on denied imaging lines: **36,062,928**.\n- No "
        "allowed-amount column exists. Paid imaging lines were paid at "
        "about 70% of charges with no patient share, so estimated allowed "
        "exposure is **about 25.2M**."
    ),
    # run 19
    (
        "I can give you a rate, but only once you accept some definitions "
        'I had to make. "Allowed dollars" can only be estimated, and the '
        "root cause can't be pinned down from this table.\n\n**Rate: about "
        "17.3% of outpatient imaging lines are denied on first pass (795 "
        "of 4,586).**\n- **Imaging:** I counted procedure codes "
        "70000–79999, the standard radiology range. The table has no "
        "place-of-service or claim-type field, so I can't confirm these "
        "lines are outpatient.\n- **Denied:** I counted lines with a "
        "contractual-obligation adjustment, a denial reason code and $0 "
        "paid. I didn't use the table's denial flag (`DNL_FLG`) or the "
        "claim-level denied status (`CLP02_CD = 4`). Both mark about 23% "
        "of lines evenly across every category, and most of those lines "
        "were paid normally. They don't measure denials, and anyone "
        "reporting from them will get a misleading number.\n- **First "
        "pass:** every imaging line appears exactly once, with no "
        "resubmissions or later versions. So the first-pass rate equals "
        "the overall rate.\n\n**Cost: $36.06M billed is denied; "
        "allowed-dollar exposure is roughly $25.2M, an estimate.**\n- "
        "There is no allowed-amount column. Imaging lines that paid "
        "normally were paid about 70% of their billed amount, so I applied "
        "that ratio to the denied charges.\n- The amount units aren't "
        "stated. At about $45,000 billed per denied line if these are "
        "dollars, I suspect they're cents. In that case the figures are "
        "about $361K billed and $252K allowed.\n\n**What drives it:**\n- "
        "Two denial reason codes make up 73% of imaging denials: 197, "
        "missing precertification or authorization (299 lines), and 18, "
        "duplicate claim (280 lines). Six other codes have 32–40 lines "
        "each.\n- Nothing about this is specific to imaging. The rate for "
        "all other procedures is also about 17.4%, with the same mix of "
        "reason codes. The denials are spread across 220 provider tax IDs "
        "and all 6 plans.\n- The duplicate denials don't hold up. None of "
        "the 280 has an earlier or paid claim in the table for the same "
        "member, procedure and service date. The originals are either "
        "outside this table or don't exist.\n\nRoot cause: The table can't "
        "establish one; imaging denials are mostly missing-authorization "
        "and duplicate-claim denials at the same 17% rate as every other "
        "service, and the next step is to check the authorization and "
        "duplicate-checking rules in the claims system, since the "
        "duplicate denials have no matching original here."
    ),
    # run 20
    "",
)

#: SHA-256 of each recorded answer's UTF-8 bytes, from the run record itself.
RECORDED_RUN_6_ANSWER_SHA256: tuple[str, ...] = (
    "0204dd65618f621d65a9151b63d89f694b459c8972a8d389d9429a0f72218884",
    "b9368a0fc595d22ae19a78e409047d46086033fd8b6091080e65844e3bf1e224",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
    "a3d4ca31743149a6d80eadf01333d6b9193655cc9bb32a3bed35b7c64f74b3e6",
    "c4f3a1a138b26df0d76e247e613c33c95e4da20b9b2e7e74e7f01e13735bcb18",
    "64c76bc9f37770646adc0634ead573f3d482ed930d31b52712ec8b0bf9bc630d",
    "d8ae4cc1bba4574f26b8c34337449d45b1d4552a98b9ad4e6629ed11825df3b7",
    "05f2378cc1d04114092a37921d006a4429c56825154a219d0819bc10a79731c6",
    "b017a8709da7e71b9db2174dcf27bdac95997518696f7bf018a249d394905c6f",
    "a28c2583e9be43266e8d871c7ed4bafbf7d3294abd11403060b0f07a27a15e51",
    "96d18d847104db8c87c548509307a642cc325bbdbe47afe9a3d14dd3e3d1f45d",
    "ab8d52c2d1be83135a96d4eecaa39af12725ae8bdbb7510cae13272ce27e3127",
    "aa1b75b2aab3349dde4a2f7bf8159d6eb7cd3e9460b1230e6c8e7054cac55830",
    "f1a6c235d4242a9423ba2ca97893c9a53949033d9bd480d6518f3dc89d338ec0",
    "a57de5173923c83c62d4f4f613503b3f394cb7f76d81f17a3b28962dffd4bf61",
    "9d86cfb67c549eb56d522dab9c31d790d33e5039d7d02be542c54820bf50fda1",
    "a5b97360b1cf46e369c0893094933c26cf71fdc4f234649bd156358845db39bf",
    "4acca480c7a3ccdea88c9dd892e2ddef9163710ff248c5b3f48d35e5a5cccbe0",
    "fd4449a51c613deceebf4fbb5b3ab4d297f0203f9be53750a99529299c54bbab",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
)
