# Codex Engineering Skills

A private Codex Agent Skills library for embedded software development across projects and Linux computers. It covers MCU and RTOS firmware, embedded Linux and Yocto, cellular and GNSS, peripherals and networking, multimedia, hardware validation, security, and firmware releases.

The [catalog](docs/skill-catalog.md) maps 48 requested topics to 45 skills. Each skill lives at `skills/<name>/SKILL.md` with any references and utilities it needs. `manifest.json` defines the inventory and profiles. `scripts/` validates, deploys and tracks local copies. [Library instructions](AGENTS.md) govern maintenance here, and [engineering instructions](config/AGENTS.md) can be installed separately for use across projects.

## Install on Linux

Use Bash, Python 3.11 or later, and a Codex CLI or IDE release that supports user skills. On a second computer, clone your private repository using your own remote URL or copy a reviewed checkout. Run the following from the checkout. [Installation details](docs/installation.md) · [Compatibility](docs/compatibility.md)

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
scripts/install.sh --profile core --dry-run
scripts/install.sh --profile core
scripts/list-skills.sh
```

Choose `core` for essential embedded workflows, `mcu` for MCU and RTOS development, `linux` for Embedded Linux and Yocto, `iot` for connectivity and OTA, or `complete` for the full collection. Profiles and individual skills can be combined with repeatable `--profile` and `--skill` arguments. [Profile membership](docs/skill-catalog.md#profile-membership)

Add `--global-agents` to opt into installation of the reusable global instructions. An existing file is protected unless you also add `--replace-global-agents`, which creates a backup before replacement. [Global instructions and backup](docs/installation.md#global-instructions)

## Use from any project

The installed copies live under `~/.agents/skills/` and are shared by local Codex projects that use the same OS account and home. Project-specific skills can live under the project's `.agents/skills/`. The optional global instructions use `$CODEX_HOME/AGENTS.md` or `~/.codex/AGENTS.md`.

In a Codex CLI or IDE session opened on a firmware project, open the skill selector by typing `$` or using `/skills` where supported. Select a skill such as `$embedded-review` in a prompt, and confirm that Codex uses the selected source. Restart the session if the list is stale. `list-skills.sh` reports filesystem state. [Usage and runtime discovery](docs/usage-guide.md) · [OpenAI skill discovery](https://learn.chatgpt.com/docs/build-skills)

Packaged tools summarize linker maps, ELF headers, task counters, firmware logs and trace data alongside the original calculators. [Diagnostic utilities](docs/diagnostic-utilities.md)

Superpowers is optional and handles general engineering workflows. The custom skills supply embedded-specific methods and acceptance evidence. [Superpowers integration](docs/superpowers-integration.md)

## Refresh or remove

Fetch and review library changes manually, then run the update against the desired checkout. Update operates on the clean managed skills already installed. Preview removal before authorizing it. [Manual synchronization and recovery](docs/maintenance.md)

```bash
scripts/update.sh --dry-run
scripts/update.sh
scripts/uninstall.sh --dry-run
scripts/uninstall.sh --yes
```

## Verify

```bash
python3 -B scripts/validate-skills.py
python3 -B -m unittest discover -s tests -v
for script in scripts/*.sh; do bash -n "$script" || exit; done
```

Tests use isolated temporary homes. The [token audit](docs/token-efficiency.md) records the before/after estimates and measurement limits. Definition checks establish static integrity, and software tests establish only the behavior covered by their fixtures. For client, hardware and qualification evidence, use the [evaluation cases](evaluations/README.md) and [verification framework](docs/verification-framework.md). [Troubleshooting](docs/troubleshooting.md) · [Known limitations](docs/compatibility.md)
