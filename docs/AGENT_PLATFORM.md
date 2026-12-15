# Agent platform - an AI operations and research team with hard rails

Since December 2026 the company runs on a platform of 19 software agents. Each agent is a role (research lead, validator, data steward, risk monitor, release engineer, support, sales, content, compliance and so on) with a written specification, a list of tools it may call and a rights level. Most of them are plain code; language models are used only where text has to be written or read, and every number they produce is checked by code.

```mermaid
flowchart LR
  TG["Owner · Telegram<br/>commands · approval cards"] --> D
  subgraph DEV["Dev PC"]
    D["Agent daemon<br/>rights · budget · audit"] --> DB[("agents.db<br/>tasks · approvals · audit chain<br/>knowledge base")]
  end
  subgraph GPU["GPU PC"]
    R["Job runner<br/>file queue · time limits · cancel"]
  end
  D -- "job files" --> R
  R -- "artefacts + logs" --> D
  D -. "read-only" .-> TR["Trading PC<br/>robot journals · heartbeats"]
```

## How an agent is allowed to act
- **Rights come from code, never from text.** An agent's tools and level (L0 read · L1 analyse · L2 prepare · L3 act) are taken from its specification file and a policy module. Text an agent reads (an email, a web page, a client message) can never grant it a right.
- **Approvals are bound to the artefact.** A card in Telegram approves exactly one artefact, identified by its hash. If the artefact changes after approval, the approval no longer matches and the action is refused.
- **Tamper-evident audit.** Every tool call and every decision is written to an audit chain in which each record carries the hash of the previous one; a modified record breaks the chain and the test suite detects it.
- **Budget caps.** Language-model calls go through a per-agent and monthly budget; at 100 % the calls are blocked, not slowed down. Without an API key the whole platform runs in simulation mode for testing.
- **Kill switch.** `/stop_all` stops new steps and cancels running jobs on the GPU PC; `/resume` restarts them.
- **The trading PC is read-only.** Risk monitoring reads the robot's files; nothing on that machine is changed remotely. Releases arrive there as installers in an inbox and are installed by hand.

## Research without a human in the loop - except where it matters
The experiment pipeline (W1) is the same for every study:
1. **Pre-registration** by the research-lead agent: script, hypothesis, label, the knowledge-base records it relates to, and the verdict rule - written before any data is touched.
2. **Owner approval** of exactly that pre-registration (hash-bound).
3. **Run on the GPU PC** through the job runner.
4. **Independent validation** by a separate validator agent that only sees the evidence package: walk-forward splits, purging and embargo, block bootstrap, multiple-testing correction, cost model.
5. **Knowledge base update** proposed by the librarian agent and approved by the owner.

Acceptance test of the pipeline: re-running an earlier study through it reproduced all ten previously known verdicts exactly and changed nothing in the knowledge base.

The knowledge base holds about ninety studies with their status (confirmed, rejected, exploratory). Since December every new research protocol must cite the records it overlaps with: a recent study repeated two older negative results, and the rule exists so that this does not happen again (see [engineering log, entry 20](ENGINEERING_LOG.md#20-the-knowledge-base-already-knew)).

## What the agents do every day
- **Data steward** - freshness and integrity of every data source before anything uses it.
- **Risk monitor** - robot heartbeat, positions without a stop, orphan positions, daily loss limit; one alert, then "resolved".
- **Market brief** - pre-open and post-close summary from the published forecast record; descriptive market structure is shown only from validated, ready components.
- **Structure agent** - a chart of the market structure on 4H / 1H / 15m with a plain-language summary, computed by code; it is locked while a blind expert-review study is running, so that the reviewer is not influenced by the method under test.
- **Release engineer** - version check, secret scan, tests, release note, hash-bound approval, build, delivery to the trading PC inbox.
- **Compliance guard** - every public text is checked by rules: no trade secrets, no promises, no invented numbers (each number must come from a known source).
- **Supervisor** - one morning digest instead of a dozen messages.

## Size
19 agent specifications, a Python runtime of about 30 modules, 206 automated tests for the platform and its research modules.
