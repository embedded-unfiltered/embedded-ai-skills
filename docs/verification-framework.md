# Verification framework

| Level | Evidence | Example |
| --- | --- | --- |
| L0 | Conceptual reasoning, estimates and assumptions | Estimate the buffer required during a blocked consumer interval. |
| L1 | Static inspection and documentation | Check buffer ownership in source and compare configured rates against the exact device manual. |
| L2 | Build verification | Record a successful target build with compiler, options, configuration and output identity. |
| L3 | Software tests or simulation | Exercise overrun, ring wrap and recovery in a deterministic harness. |
| L4 | Physical hardware tests | Capture DMA and receive behavior under worst-case timing on an identified board. |
| L5 | System qualification against defined requirements | Execute the approved throughput and recovery matrix, recording coverage and deviations. |

Treat the levels as internal reporting categories. A successful build verifies the build configuration used. Hardware correctness requires target evidence. Claim a level only for the deliverable or acceptance criterion the evidence covers.

For each substantial result, record the requirement or hypothesis, artifact and version, environment, command or procedure, expected and actual outcome, level achieved, evidence location, and remaining risks. Label measurements, calculations and estimates distinctly. Record missing, failed, skipped and blocked checks explicitly. Keep confidential artifacts in approved local storage and link only sanitized summaries where appropriate.

## Initial library verification

- **L1** — The repository validator accepted 45 skill definitions and five profiles. Skill Creator independently accepted all 45 definitions. Bash syntax checks passed for the four shell entry points. ShellCheck was unavailable.
- **L3** — All 35 unit and integration tests passed in a temporary Python 3.14.4 environment with PyYAML 6.0.3 and disposable home directories. Tests included dry-run behavior, conflicts, concurrent deployment exclusion, rollback on a simulated ownership write error, safe removal and calculator output from an installed copy.
- **L3** — Codex CLI `0.173.0-alpha.4.1` returned 45 enabled user-scoped entries from `skills/list` in each of two disposable projects. Each entry resolved to the installed path in the same temporary home.
- **Model and target evidence** — Two explicit-use checks are recorded separately from the 32 unrun catalog cases. Target builds, physical hardware tests and system qualification were outside these runs. [Evaluation status](../evaluations/README.md)

## Phase 2 library verification

- **L1** — The repository validator and Skill Creator accepted all 45 definitions. The catalog check confirmed 48 distinct original topics and all three existing consolidations. Bash syntax checks passed for all five shell entry points. ShellCheck was unavailable.
- **L2 and L3** — GCC 15.2 produced a disposable host ELF, GNU ld map and GCC .su file. The diagnostic commands found 34 output sections, one static frame and four load segments. The segment count agreed with GNU readelf.
- **L3** — The full isolated suite passed 59 tests. Recovery tests killed deployment processes before or after the manifest commit, then tested restoration, retention of the committed update, retry after partial recovery and refusal to overwrite local additions.
- **L3** — Codex CLI `0.173.0-alpha.4.1` discovered all 45 enabled skills in each of two temporary projects sharing one user installation. All eight installed diagnostic entry points were called with fixture data from a separate project. Model-based activation and actual usage metrics were blocked by the signed-out disposable profile. [Evaluation status](../evaluations/README.md)

## 1.1.1 corrective verification

- **L1** — The repository validator accepted 45 skills and five profiles. Skill Creator accepted the Cortex-M definition. Bash syntax checks passed on all five shell entry points. ShellCheck was unavailable.
- **L2 and L3** — A synthetic GNU ld build produced a map with a 128-byte `vectors` section, a 16-byte `.text` section and a 16-byte wrapped output section. The analyzer reported all 160 bytes with zero unparsed section rows.
- **L3** — All 66 automated tests passed with disposable home directories. New regressions covered late file creation and modification, a write through an open handle after uninstall, a collision during publication, map coverage and overlap, per-task runtime bounds, secret-free default BitBake output, and bounded size reports. The existing process-interruption and recovery tests passed. Installed diagnostic commands ran in a separate project during the suite.
- **L3** — Codex listed all 45 enabled installed skills in each of two disposable projects. The Cortex-M activation case remains a definition awaiting a model run.
