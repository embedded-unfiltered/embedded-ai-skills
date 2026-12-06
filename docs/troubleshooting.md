# Troubleshooting

| Symptom | Check |
| --- | --- |
| Supplied path is unavailable | Use the same Linux account and home as the Codex process. In a remote IDE, confirm where the Codex runtime runs. |
| Missing PyYAML | Activate the virtual environment and install `requirements.txt`. Confirm the shell and launcher resolve the same `python3`. |
| Skill is installed but missing in the selector | Start a fresh session. Verify the path, check configuration for disabled skills, and inspect same-name definitions from other scopes. |
| Unexpected skill chosen | Use an explicit selector entry. Check its source and expected activation scope against the catalog. |
| Global instructions absent | Verify the effective `CODEX_HOME`, then check `AGENTS.override.md`, project instructions and instruction limits. |
| Unmanaged destination | Keep the existing directory. Resolve the name collision manually after reviewing its origin. A dry run will show whether the destination is available afterward. |
| Modified, missing or extra files | Compare the installed package to the matching checkout and keep a copy of local work. Restore the exact owned package if you want the deployment tool to manage it again. |
| Interrupted deployment | Preview with `scripts/recover.sh` and follow [maintenance](maintenance.md). |
| Error about a path component | Check for symlinks or special files in the install path. Use real, accessible directories under the current user's home. |

[Official skill troubleshooting and configuration](https://learn.chatgpt.com/docs/build-skills) · [Official instruction discovery](https://learn.chatgpt.com/docs/agent-configuration/agents-md)
