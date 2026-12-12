<div align="center">

<img src="assets/logo.svg" alt="Thesis Refiner" width="720">

# Thesis Refiner

**Gives AI agents a repeatable workflow to trace thesis claims to data, review a frozen PDF with NotebookLM, and verify the results locally.**

[![Offline contracts](https://github.com/lzhs1995/thesis-refiner/actions/workflows/test.yml/badge.svg?branch=main)](https://github.com/lzhs1995/thesis-refiner/actions/workflows/test.yml)
[![License MIT](https://img.shields.io/badge/license-MIT-39744b)](https://github.com/lzhs1995/thesis-refiner/blob/main/LICENSE)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-356484)
![POSIX with fcntl](https://img.shields.io/badge/POSIX-fcntl-555)

English · [繁體中文](README.zh-TW.md)

[Watch the demo](#demo) · [Features](#features) · [Architecture](#architecture) · [Get started](#start) · [What it does not do](#boundaries) · [Check it](#check) · [Related projects](#related-projects) · [Changelog](#changelog) · [Citation](#citation) · [Star History](#star-history)

<img src="https://raw.githubusercontent.com/lzhs1995/thesis-refiner/65ba3a71b6a117c77dbeac972cb6273c26c63933/assets/hero.svg" alt="Diagram of the review loop: 01 freeze a candidate (DOCX + PDF), 02 review by topic in NotebookLM, 03 verify text and tables locally, 04 review the same frozen PDF, 05 deliver the files and records; two complete rounds in independent conversations" width="960">

<sub>Schematic of the review loop. It contains no manuscript data.</sub>

</div>

**Before online review:** NotebookLM requires a Google account and this workflow uploads manuscript sources to Google. Confirm that the material may be uploaded, including any unpublished or restricted research data. You can try the local checks without a Google account. See [Security and data handling](SECURITY.md).

Thesis Refiner gives an AI agent a repeatable workflow for checking claims against data and analysis, revising a manuscript, reviewing a frozen PDF, and assembling a verifiable delivery. The agent does the research and writing; scripts check file identity, evidence contracts, budgets, review records, and delivery consistency. A valid record does not establish that a scientific claim is correct.

## Demo

<a href="https://www.youtube.com/watch?v=SltgxIEEnI0"><img src="https://i.ytimg.com/vi/SltgxIEEnI0/maxresdefault.jpg" alt="Trace the numbers" width="400"></a> <a href="https://www.youtube.com/watch?v=hlrzT_IOQVk"><img src="https://i.ytimg.com/vi/hlrzT_IOQVk/maxresdefault.jpg" alt="Evidence-tracing walkthrough" width="400"></a>
<br><sub>Trace the numbers (0:34) · Evidence-tracing walkthrough (4:16) · English / 繁體中文 captions · synthetic chapter</sub>

Local evidence tracing on a synthetic chapter, using the Codex revision produced in rehearsal. The videos retain the failed original check and show the corrected numerical check. They do not rerun a statistical model or execute NotebookLM review. Both videos are silent and edited, with burned-in Traditional Chinese and English captions.

## Why use it

| Without it | With Thesis Refiner |
| --- | --- |
| A number in the manuscript does not match the analysis output it came from. | Each empirical claim is traced to its data, variables, sample definition, model specification and output before review. |
| A model says it read the whole PDF, and you cannot tell what it covered. | Titles, HTTP 200, a completed stream or a model's own claim do not count. Final acceptance needs two complete rounds on the same frozen PDF in independent conversations. |
| Review comments mix real problems with model mistakes. | Each finding is matched to the frozen document and sorted into a real manuscript problem, a model mistake, content correctly kept, or a coverage gap. |

## Features

<p align="center"><img src="assets/features-overview.png" width="100%" alt="Figure 1: six numbered terminal frames. 1 the chapter says 121 people while the raw CSV has 120 IDs; 2 empirical_trace.py reports pass false, NUMERICAL_MISMATCH and OPEN; 3 the revision rationale table; 4 the chapter diff; 5 the same checker reports pass true and CLOSED on the revised table; 6 the originals still have the hashes recorded before revising"></p>
<p align="center">Figure 1. One synthetic chapter traced, revised and checked again (frames of the <a href="https://www.youtube.com/watch?v=hlrzT_IOQVk">evidence-tracing walkthrough</a>)</p>

The frames are only cropped, scaled and marked. The chapter and data are synthetic. The terminal ran `scripts/empirical_trace.py` from commit `5e7479c`, and that file is unchanged on `main`. Codex wrote the revision during rehearsal. No statistical model was rerun and NotebookLM was not used.

1. **Compare the claim with the raw data.** The chapter says the sample has 121 people and group 0 has 58. Counting the CSV gives 120 unique person IDs: 57 in group 0 and 63 in group 1.
2. **Run the empirical trace.** `scripts/empirical_trace.py` checks the claimed table against the data. It reports `"pass": false`, `NUMERICAL_MISMATCH` and status `OPEN`, and exits with code 2.
3. **Record each change with its evidence.** The revision rationale lists the original claim, the revision and the evidence for every change.
4. **Revise the chapter.** The diff corrects the counts and removes the sentence saying that group membership causes the score difference. Randomly generated groups cannot support that claim.
5. **Check the revision with the same checker.** On the revised table the checker reports `"pass": true`, a `max_absolute_error` of `"0"`, `"tolerance_modified": false` and status `CLOSED`. `full_reproduction` stays `false` because the checker does not run models.
6. **Keep the originals.** Before revising, `REVISION-START.json` records the SHA-256 of each original file. Afterwards the original chapter, claimed table and first audit still have those hashes.

## Architecture

<p align="center"><a href="assets/architecture.svg"><img src="assets/architecture.png" width="100%" alt="Figure 2: on the left, offline checks: 1 private task directory, 2 workflow.py inventory, 3 empirical_trace.py, 4 workflow.py audit-chain, affected and acceptance, 5 delivery_manifest.py and delivery_audit.py. On the right, the optional NotebookLM path: 6 nlm_sdk_entry.py, 7 resource_broker.py from multi-agent-collaboration, 8 network guards, 9 the single-attempt HTTPS seam, 10 NotebookLM"></a></p>
<p align="center">Figure 2. Offline checks and the optional NotebookLM path (main 05f33ac)</p>

Solid arrows are requests or writes; dashed arrows are results or reads. The numbers match the boxes.

- **Offline checks (1–5).** The researcher keeps the manuscript, its Word-exported PDF, data, model outputs and review records in a private task directory (1). `workflow.py inventory` lists the paragraphs, tables, formulas and figures of the DOCX with SHA-256 hashes (2). `empirical_trace.py` compares declared table cells with the data and reports `OPEN`, `CLOSED_WITH_DOCUMENTED_PARTIALS` or `CLOSED`. It runs no model and does not change tolerances (3). `workflow.py audit-chain`, `affected` and `acceptance` connect numeric dispositions, the nodes a change affects and the review rounds. Acceptance is `COMPLETE` only when the chain, the trace and every document pass (4). `delivery_manifest.py` verifies a delivery manifest or ZIP, and `delivery_audit.py` checks DOCX derivatives offline (5).
- **Optional NotebookLM review (6–10).** `nlm_sdk_entry.py prepare` and `run` check the inputs, the pinned SDK file tree and the route policy. They use the bound cached account and refuse login and token refresh (6). Each run takes an account lease and budget from `scripts/resource_broker.py` in [multi-agent-collaboration](https://github.com/lzhs1995/multi-agent-collaboration) (7). `nlm_route_gate.py` checks the fixed local proxy before sending. If you enable the client hook, `nlm_network_guard.py` lets only the pinned entry use the network (8). In `nlm_sdk_adapter_v3.py`, a pinned SDK builds the request and is stopped before it sends; the adapter then posts the request once to `notebooklm.google.com` without retries and archives the HTTP record and the raw response (9, 10). The parsed answer and its citations go back to the review records that acceptance checks (4).

<a id="start"></a>

## Get started

**Ask your agent**

> I cloned thesis-refiner to /path/to/thesis-refiner. Read its SKILL.md and docs/agent-quickstart.md. Then make a bounded local inventory of my private task directory /path/to/task and tell me what you would check before any NotebookLM request.

Give the agent the absolute path to the checkout's [SKILL.md](SKILL.md); the [agent quickstart](docs/agent-quickstart.md) covers the first session. Keep the manuscript, evidence, and checkpoints in a separate private task directory, and finish the local inventory before admitting online requests.

**Run the offline tests** (POSIX systems with `fcntl`; not native Windows)

```bash
git clone https://github.com/lzhs1995/thesis-refiner.git && cd thesis-refiner
python3 -m venv .venv && . .venv/bin/activate
python -m pip install -r requirements-test.txt
python -B -m unittest discover -s tests -v
```

This is the command CI runs on `main`, with Python 3.10 and 3.12 and Node.js 22; some tests call `node` to run hooks. Dependency installation uses the package index; the tests do not submit NotebookLM queries. Cross-repository integration tests are skipped unless a compatible multi-agent-collaboration checkout sits next to this one, or `COLLABORATION_BROKER` points to its `scripts/resource_broker.py`.

To reproduce the runtime baseline reviewed for the 2026-11-10 documentation instead, run `git checkout --detach c2e14fc86aa51a1efa6cee98fc0c802a02850bba` after `cd thesis-refiner`. That checkout predates the NotebookLM SDK transport (#60) and the two optional skills (#66, #69). It has the earlier README, so keep this guide open separately.

The complete test command requires a POSIX environment with `fcntl`: installation tests exercise real file locking. Native Windows is not supported by this full suite; changing the virtual-environment activation command does not remove that requirement. These tests also do not establish native Word automation or live NotebookLM transport readiness.

## The review loop

1. **Freeze a candidate.** Identify the Word manuscript, its exported PDF, source files, and hashes. Trace empirical claims to data, variables, sample definitions, model specifications, and outputs. Keep a separate backup of the research originals and work on named copies.
2. **Review by topic.** Bind NotebookLM to the accepted PDF/source and run the agreed review scope: theory and methods, data and figures, structure, language and terminology, citations, and formatting. Keep the original answers and native references.
3. **Verify locally.** Match cited text and structured tables to the frozen document. Distinguish real manuscript problems, model mistakes, correctly retained content, and coverage gaps. Check visual claims against actual rendered pages; text extraction alone cannot prove a layout defect.
4. **Review the same version again.** Formal final acceptance requires two complete rounds on the same frozen PDF/source with independent conversations. Do not count titles, HTTP 200, a completed stream, or a model's claim of full coverage as proof of review. If revision changes the manuscript, bind the new version and invalidate the affected earlier checks.
5. **Deliver the evidence.** Provide the current assets, their fingerprints, issue dispositions, original review records, local decisions, and actual resource-release receipts. Close only what has been verified.

See [the two connected work loops](references/dual-loop-workflow.md), [review and account budgets](references/nlm-review-and-budget.md), and [the delivery contract](references/delivery-contract.md).

## What is included

| Part | Purpose |
| --- | --- |
| [SKILL.md](SKILL.md) and [references](references/) | Task rules for empirical tracing, revision, review, and recovery |
| [scripts](scripts/) and [schemas](schemas/) | Local validation, task checkpoints, account-budget controls, and delivery checks |
| [tests](tests/) | Synthetic offline contract tests, including local loopback TLS probes |
| [skills](https://github.com/lzhs1995/thesis-refiner/tree/main/skills) | Optional Spatial Reproduction Audit and Census Source Trace skills, each with offline tools and synthetic fixtures |
| [adapters](adapters/) and [hooks](hooks/) | Integration material requiring explicit client configuration and validation |
| [CHANGELOG.md](CHANGELOG.md) | Version history and recorded validation boundaries |

## Three complementary projects

For an existing spatial study, the optional [Spatial Reproduction Audit skill](skills/spatial-reproduction-audit/README.md) checks sample/weight ordering, estimands, custom formulas and historical evidence. Supply a private project binding and let your agent read its `SKILL.md` directly. It reuses authorized project scripts; it does not install a model runner or change an active manuscript task.

For census and statistical-yearbook sourcing, the optional [Census Source Trace skill](skills/census-source-trace/README.md) guides source location, verified-download reuse, and page/cell, unit, year, geography and definition records. It separates candidate review from formal research adoption and uses your existing authorized tools. One Codex offline synthetic-fixture exercise is recorded; it was not a blind test and does not establish live acquisition or Claude/Gemini runtime.

| Project | Use it for | When it is needed here |
| --- | --- | --- |
| **Thesis Refiner** | Evidence tracing, manuscript review, and local decisions | Start here for the research workflow and standalone local checks |
| [OfficeCLI Academic Word](https://github.com/lzhs1995/officecli-word-revision) | Document inspection, revision, and supported Word operations | Optional for local review; used for the workflow's Word/Zotero stage after its native tools are validated |
| [Multi-Agent Collaboration](https://github.com/lzhs1995/multi-agent-collaboration) | Agent coordination, handoffs, and shared-resource control | Optional for reading the rules and standalone checks; required by this repository's shared-account NotebookLM runtime |

Each project has its own installation and can serve its own documented tasks. You do not need all three to start offline. Combining them requires compatible versions and actual tool configuration; installing one does not install or activate the others. Statistical execution remains with the appropriate analysis tools. Live NotebookLM work also needs an existing authenticated account and a configured transport. Word and Zotero must be available separately for native operations.

<a id="boundaries"></a>

## What it does not do

- It does not decide whether a scientific claim is correct. A valid record does not establish that.
- The tests and demo videos do not rerun a statistical model. Statistical execution stays with your analysis tools.
- The offline tests do not establish native Word automation or a working live NotebookLM transport.
- Reading this repository gives no agent a live browser, Word session, account, or permission.
- The installer does not install dependencies, register hooks, restart clients, switch global discovery aliases, or migrate a running controller.
- After an unknown remote result it does not retry blindly or resend the same request through a different SDK.
- The full test suite and the installer do not support native Windows.

## Optional installation

The public installer copies maintained skill files and can create a thin Codex adapter. **It defaults to a dry run.** Choose fresh absolute version directories outside this checkout; the canonical and adapter directories must be separate and must not use symlinked path components. Applying an installation requires POSIX `fcntl` locking, so the installer is not a native Windows installer.

```bash
python -B scripts/install.py --canonical /absolute/releases/thesis-refiner-VERSION/source --codex-adapter /absolute/releases/thesis-refiner-VERSION/adapter
# Inspect the printed plan before applying the same paths.
python -B scripts/install.py --canonical /absolute/releases/thesis-refiner-VERSION/source --codex-adapter /absolute/releases/thesis-refiner-VERSION/adapter --apply
```

Different existing maintained bytes are refused; identical reinstalls are allowed. Keep old tasks on their original source and adapter paths. This installer does not seal a complete repository, switch global discovery aliases, install dependencies, register hooks, restart clients, or migrate a running controller. The maintained-file installer does not copy a complete documentation tree. This guide and its assets are not present in the pinned older checkout. For an immutable deployment, separately freeze and verify the complete source manifest. See [installation and runtime validation](references/runtime-validation.md).

## Agents and tools

Codex, Claude Code, Gemini CLI, and other agents can read the Markdown instructions and inspect the tools. **Readable rules are not proof that every agent has installed, loaded, or executed the workflow.** The thin [AGENTS.md](AGENTS.md), [CLAUDE.md](CLAUDE.md), and [GEMINI.md](GEMINI.md) files point to shared guidance; client-specific loading, tool availability, authentication, and actual task execution need separate confirmation. No agent receives a live browser, Word session, account, or permission merely by reading this repository.

Preserve each active task's pinned controller and original attempts. An unknown remote result permits bounded reconciliation under the original protocol, not a blind retry or a change of SDK to resend the same request.

## Main and development status

Status recorded on **2026-12-05** from the GitHub repository:

| Source | Status | What to expect |
| --- | --- | --- |
| [`main`](https://github.com/lzhs1995/thesis-refiner/tree/main) at `4f78a2e` (2026-11-30) | Offline contracts CI passing; not yet released | Skill version `2026.11.02-herdr.1`. [#70](https://github.com/lzhs1995/thesis-refiner/pull/70) brought the chapter-team work of #55 and #56 onto `main`, including the task-bound NotebookLM SDK transport from #60. #66 and #69 added the optional spatial and census skills with offline validators; #63 keeps existing tasks on a pinned legacy entry under mandatory NotebookLM routing. See `Unreleased` in [CHANGELOG.md](CHANGELOG.md). |
| [Release `v2026.10.24.1`](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.24.1) (`a10b25c`, 2026-10-23) | Latest GitHub release | Skill version `2026.10.24.1` |
| [`c2e14fc`](https://github.com/lzhs1995/thesis-refiner/commit/c2e14fc86aa51a1efa6cee98fc0c802a02850bba) (2026-10-24) | Runtime baseline reviewed for the 2026-11-10 documentation | Two commits after the release tag; skill version `2026.10.24.1` |

[Development status](docs/development-status.md) is the dated 2026-11-10 snapshot, with exact SDK revisions, test observations and remaining limits; its PR #60 status predates the merge. Choose a reviewed version explicitly; a branch name or readable document does not switch an active task's tools.

<a id="check"></a>

## Check it

The `Offline contracts` workflow runs three jobs on every push and pull request:

```bash
# main suite (Python 3.10 and 3.12, Node.js 22)
python -m pip install -r requirements-test.txt
python -B -m unittest discover -s tests -v
# SDK transport (Python 3.12)
python -m pip install -r requirements-sdk-test.txt
python -BE -m unittest discover -s tests -p 'test_nlm_sdk*.py' -v
# two-query pair controller (Python 3.11 and 3.12)
python -BE tests/run_pair_offline.py
```

The main suite ends like this. The numbers come from the CI run on `4f78a2e` with Python 3.12; the count and skips differ by Python version and by which optional checkouts are present.

```text
Ran 425 tests in 6.820s

OK (skipped=64)
```

The pair controller prints a JSON summary with `"status": "PASS_PAIR_OFFLINE"`.

## Development and evidence

Keep real manuscripts, credentials, account identifiers, raw sessions, and machine-specific acceptance records in private task directories. See [SECURITY.md](SECURITY.md) for data handling and vulnerability reporting. Public fixtures are synthetic and confer no manuscript acceptance credit. Run tests appropriate to a change; report skipped cross-repository tests and native checks separately.

The former README is preserved in [Maintenance notes](docs/MAINTENANCE-NOTES.md), with its relative links adjusted for that location. It records historical versions and task-specific observations; it is not an automatic release selector. Use [CHANGELOG.md](CHANGELOG.md), the source you actually checked out, and the current task's pinned evidence together.

## Related projects

Thesis Refiner is not a GitHub fork and copies no code from the projects below. The optional NotebookLM transport imports two independent NotebookLM SDKs and HTTPX when they are installed. The SDK CI job installs the versions pinned in [requirements-sdk-test.txt](requirements-sdk-test.txt); the repository does not bundle them, and the offline checks need none of them.

<p align="center"><a href="assets/related-projects.svg"><img src="assets/related-projects.png" width="100%" alt="Figure 3: thesis-refiner binds resource_broker.py from multi-agent-collaboration by hash and a release of officecli-word-revision; teng-lin/notebooklm-py, jacob-bd/gemini-notebook-mcp-cli and encode/httpx are optional runtime dependencies of the NotebookLM transport"></a></p>
<p align="center">Figure 3. Projects this repository binds or calls (checked 2026-12-09)</p>

| Project | Relationship | License | ★ / last commit (UTC) | What Thesis Refiner uses | Where they differ |
| --- | --- | --- | --- | --- | --- |
| [teng-lin/notebooklm-py](https://github.com/teng-lin/notebooklm-py) | Optional dependency, PyPI `notebooklm-py` 0.8.6 | MIT | 20,528 / 2026-12-08 | With provider `teng`, [`build_streaming_chat_request`](https://github.com/teng-lin/notebooklm-py/blob/f72b808af26004b34bf2e350470bdb48450c4535/src/notebooklm/_web/params/chat_stream.py#L31) builds the chat request and [`parse_streaming_chat_response`](https://github.com/teng-lin/notebooklm-py/blob/f72b808af26004b34bf2e350470bdb48450c4535/src/notebooklm/_web/rows/chat_stream.py#L138) parses the answer. For both providers, its chunk extractor confirms that a marked final answer and a terminal chunk arrived | A general unofficial Python library for NotebookLM's undocumented APIs. Thesis Refiner uses only its request builder and parsers and sends the request itself |
| [jacob-bd/gemini-notebook-mcp-cli](https://github.com/jacob-bd/gemini-notebook-mcp-cli) | Optional dependency, PyPI `notebooklm-mcp-cli` 0.16.1 | MIT | 6,690 / 2026-11-30 | The entry loads the cached login with its `AuthManager` and [`NotebookLMClient`](https://github.com/jacob-bd/gemini-notebook-mcp-cli/blob/8f33b8e646f3bd65b00d4ebb48fdfa5a85a8bf41/src/notebooklm_tools/core/client.py#L45). With provider `jacob`, [`query()`](https://github.com/jacob-bd/gemini-notebook-mcp-cli/blob/8f33b8e646f3bd65b00d4ebb48fdfa5a85a8bf41/src/notebooklm_tools/core/conversation.py#L363) builds the request, the adapter captures it before the SDK sends, and the SDK parses the answer | A CLI and MCP server for Gemini Notebook (formerly NotebookLM). Thesis Refiner disables its token refresh and RPC methods and runs one request per process, because the capture swaps a module global and is not thread-safe |
| [encode/httpx](https://github.com/encode/httpx) | Transport dependency, `httpx[http2]` 0.28.1 | BSD-3-Clause | 16,067 / 2026-11-26 | `BoundedHTTP` in `nlm_sdk_adapter.py` sends the single POST over HTTP/2 through [`AsyncHTTPTransport`](https://github.com/encode/httpx/blob/e347fb5e93b91f7cf63a575f595f33db8d90fe20/httpx/_transports/default.py#L279) with `retries=0` and `trust_env=False` | A general HTTP client. Thesis Refiner adds the one-POST limit, the deadlines and the raw-response archive |

Stars, licenses and last commits were read from the GitHub API on 2026-12-09 at 01:39 Taipei time; the last commit is the newest one on the default branch. The source links point to those commits, which are newer than the pinned releases. The calls are in [`scripts/nlm_sdk_adapter.py`](scripts/nlm_sdk_adapter.py) (`BoundedHTTP`, `jacob_request`, `teng_request`, `parse_answer`) and [`scripts/nlm_sdk_entry.py`](scripts/nlm_sdk_entry.py) (`transport`). See [NOTICE](NOTICE).

By the same author:

- [OfficeCLI Academic Word](https://github.com/lzhs1995/officecli-word-revision): academic Word revisions, thesis formatting checks, and Zotero field preservation.
- [Multi-Agent Collaboration](https://github.com/lzhs1995/multi-agent-collaboration): evidence-bound handoffs between Codex and Claude Code in macOS terminals.
- [Yang PPT Framework](https://github.com/lzhs1995/yang-ppt-framework): an agent skill for academic framework diagrams and native PowerPoint box-and-line layouts.
- [Academic LLM Wiki](https://github.com/lzhs1995/academic-llm-wiki): an Obsidian research vault shared by several agents, with citation and link validators.
- [RUC-thesisdown](https://github.com/lzhs1995/RUC-thesisdown): a planned RUC bookdown thesis template; no template source yet.

## Changelog

| Version | Changes | Release Date |
| --- | --- | --- |
| main | Bounded two-query NotebookLM pair controller, portable spatial-reproduction & census-source-trace skills, explicit authorization required for global NLM hooks, and exact-SHA Codex alias preview/apply. | Unreleased |
| [2026.10.24.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.24.1) | Consumes MAC 0.4.67 fair file sweeps, semantic successor previews, pinned-review boundary and separated owned-PDF vs. Zotero lanes. | 2026-10-24 |
| [2026.10.22.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.22.1) | Aligns with MAC 0.4.61: WIP cap of two unreviewed packages per author, immutable final outputs and `NOT_RUN` for unavailable tools. | 2026-10-22 |
| [2026.10.21.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.21.1) | Task-bound supervisor STANDBY consumption with exact SHA and MAC 0.4.59 stable-hook guidance. | 2026-10-21 |
| [2026.10.20.2](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.20.2) | Character-formatting preservation during manuscript revision and alignment with MAC 0.4.58 protected delivery. | 2026-10-20 |
| [2026.10.20.1](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.20.1) | Three-mode task continuity contract (normal teamwork, Codex continuation and dual-Claude peer coordination). | 2026-10-20 |
| [2026.10.19.8](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.19.8) | Aligns dissertation collaboration adapter with MAC 0.4.54 communication contract. | 2026-10-20 |
| [2026.10.19.7](https://github.com/lzhs1995/thesis-refiner/releases/tag/v2026.10.19.7) | Aligns collaboration instructions with MAC 0.4.53 and Claude 2.1.303 layout fixes. | 2026-10-19 |

Full history: [CHANGELOG.md](CHANGELOG.md) and [Releases](https://github.com/lzhs1995/thesis-refiner/releases).

## Citation

If thesis-refiner contributes to published work, please cite it:

```text
Lu, R. (2026). thesis-refiner (Version 2026.10.24.1) [Computer software]. https://github.com/lzhs1995/thesis-refiner
```

```bibtex
@software{Lu_thesis-refiner_2026,
author = {Lu, Ruipeng},
license = {MIT},
month = oct,
title = {{thesis-refiner}},
url = {https://github.com/lzhs1995/thesis-refiner},
version = {2026.10.24.1},
year = {2026}
}
```

GitHub's "Cite this repository" button in the sidebar produces the same APA and BibTeX entries from [CITATION.cff](CITATION.cff).

## Star History

[![Star History Chart](https://api.star-history.com/svg?repos=lzhs1995/thesis-refiner&type=Date)](https://star-history.com/#lzhs1995/thesis-refiner&Date)

[MIT License](https://github.com/lzhs1995/thesis-refiner/blob/main/LICENSE) · © 2026 lzhs1995 and contributors
