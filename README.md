# OntologyExperiments

Experiments in combining ontologies with LLMs. The repo holds two independent builds of **MeaningGate**, a provisional name for a semantic-governance demo: an LLM agent that answers healthcare-claims denial questions through typed semantic tools (metrics, an RDF knowledge graph with a SHACL gate, and policy lookup), compared with an agent given raw SQL over the same synthetic data.

| Entry | What it is |
|---|---|
| `meaninggate/` | **A**, the original build (Sep 14-15 2026). About 2,000 lines of Python. |
| `aidlc-trial/` | **B**, a re-build from the same spec using the AI-DLC workflow (Sep 15 to Oct 21 2026), including its full workflow record. |
| `COMPARISON.md` | A and B compared: modelling, validation, where the LLM sits, verification, and what each could borrow from the other. |
| `PLAN-serious-test.md` | Draft plan to combine A and B and run a pre-registered evaluation. |

All data in both builds is synthetic.

## aidlc-trial is data, not a workspace

- Don't start Claude Code (or any agent harness) with its working directory inside `aidlc-trial/`. It ships `.claude/settings.json` (pre-approved commands, 8 hook events), 40+ skills and `.mcp.json` (aws-iac, aws-mcp, aws-pricing, aws-serverless, context7), and they take effect if a harness is launched in that tree.
- Its `requirements.txt` has 29 pins and no hashes. If you run it, use an isolated, hash-locked environment. Don't run `git config core.hooksPath .githooks` in it.
