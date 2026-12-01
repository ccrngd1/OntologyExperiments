# Code Generation — Questions — unit `packaging`

Three questions were put to the human before generation. Two of them exist because an adversarial review found
gaps that this plan could not resolve on its own authority.

## Q1. Which licence?

Nothing upstream names one. The affirmed practice requires a licence "granting the recipient the right to use
the repository" before it is shared outside the team, and records that a repository shared under no licence
conveys no usage grant and so defeats the value `LC-2` exists to deliver. But *which* licence is a legal
posture no artifact chose, and the demo is intended for prospective customers, which makes it consequential
rather than cosmetic.

A. **Apache-2.0** — permissive, with an explicit patent grant and a `NOTICE` convention. The common default for
   Amazon-originated open source and the more reassuring choice for something a customer's legal review may read.
B. MIT — shortest permissive licence, widely understood, no explicit patent grant.
C. Proprietary / all rights reserved — a copyright notice with no grant. Appropriate under an NDA, but then the
   practice's stated purpose (the recipient can use what they cloned) is not met.
D. Decide later — Step 6 stays blocked; everything else in Bolt 1 completes.
X. Other (please specify)

[Answer]: A

## Q2. The two repository operations in Bolt 1's definition of done

Both are repository mutations rather than file authorship, so neither was assumed.

1. **Rename the trunk `master` → `main`.** The affirmed practice mandates it before the first Construction Bolt:
   every branching default and the worktree tooling resolve to `main`, and `master` is a term we avoid. One branch, no remote, trivially reversible.
2. **Bring `six-denial-rates.py` under version control.** `FR12.4` requires the file tracked and `git ls-files`
   confirms it is not. Safe before Bolt 2's pin: adding an unmodified file is not a modification, so `FR12.2`
   and `AC9.5.1` are untouched — and an untracked file has no history protecting it at all.

A. Both.
B. The rename only.
C. Tracking only.
D. Neither yet.
X. Other (please specify)

[Answer]: A — both authorised

## Q3. Plan Approval

Ten steps plus 2a and 8a; seven files; eight tests. The plan changed in two ways after the adversarial review of
this unit's NFR Design pass, and both are worth stating because they alter what Bolt 1 ships:

- **`boto3` is added and the lock is re-frozen.** It was absent from the twenty-package lock while `TC-6` and
  the component catalogue route model access through it. As previously specified, a clean clone would have
  installed twenty packages, none of them the SDK the demo's model calls need — `LC-2`'s clone-and-run could not
  have reached `FR7`, and `TC-2`'s absolute pin requirement was unmet for the one dependency that touches
  credentials. The lock grows by roughly six transitive entries and must be re-frozen in a clean environment
  rather than hand-edited.
- **Three `git check-ignore` assertions are added.** The NFR Design pass wrongly claimed the credential grep was
  the only check this unit could falsify. One of the three — that the virtual environment is excluded, which is
  `C2`'s only `must_exclude` and an explicit Bolt 1 definition-of-done clause — **fails today**.

The full plan, its embedded Testing Contract, and `unit-test-instructions.md` are the artifacts under approval.

[Approval Fingerprint]: sha256:v3:4959625c3139cad2fb569443c2ceeeaf0e2238c834050af9c87bf891dc9a2a06
[Planned Source]: e2f87012d1dd9cc88f932efa6412e750e3d9b09bfad807ac6c5c75401942abf3

- Approve Plan
- Revise Plan

[Answer]: Approve Plan
