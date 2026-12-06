# Installation

Run the installer as the Linux account that launches Codex. For VS Code Remote or a container, use the home of the actual Codex execution environment. A regular local install needs no elevated permissions.

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
scripts/install.sh --profile mcu --skill embedded-storage --dry-run
scripts/install.sh --profile mcu --skill embedded-storage
scripts/list-skills.sh
```

The Bash entry points locate their checkout independently of the working directory. Repeat `--profile` and `--skill` to install their union. With no selection, install uses `complete`. Profiles can be edited in `manifest.json`, subject to validation. See the [catalog](skill-catalog.md) for the default profiles.

The installer validates source definitions and copies complete skill folders into `$HOME/.agents/skills`. It records ownership in `$HOME/.agents/.codex-engineering-skills/manifest.json` with the library release and SHA-256 fingerprint of each owned file, including its executable bit. Install skips clean owned copies, reporting conflicts for unmanaged directories or changed managed copies. Install a new skill through `install.sh` and refresh an existing skill through `update.sh`. Read dry-run output for the planned changes. Exit codes are 0 for a successful operation, 1 for a conflict or other failure, and 2 for invalid CLI syntax. Independently safe skills can succeed when another skill conflicts. List reports conflicts as inventory.

## Global instructions

```bash
scripts/install.sh --profile core --global-agents --dry-run
scripts/install.sh --profile core --global-agents
```

The destination is `$CODEX_HOME/AGENTS.md`, defaulting to `$HOME/.codex/AGENTS.md`. A different existing file remains in place unless you explicitly provide both `--global-agents` and `--replace-global-agents`. Replacement writes a uniquely named private backup beside the destination and prints its path. For custom instructions you wish to combine, review the two files and merge them manually. An existing nonempty global `AGENTS.override.md` takes precedence. Optional global instruction installation runs only after the selected skills finish without errors.

Uninstall applies to managed skill packages. Reusable global instructions and their backups remain available for manual review and restoration so subsequent edits are preserved. [Official instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
