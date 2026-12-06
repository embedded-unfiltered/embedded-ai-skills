# Maintenance and private synchronization

Keep a private remote whose location and credentials live in local Git configuration, outside the library. Once you have created that remote and pushed a reviewed revision yourself, use the remote URL on another machine to clone it.

```bash
git clone <your-private-repository-url> codex-engineering-skills
cd codex-engineering-skills
```

For an existing clean checkout that tracks the shared private branch, review incoming changes before advancing it.

```bash
git status --short
git fetch
git log --oneline HEAD..@{upstream}
git diff HEAD..@{upstream}
git merge --ff-only @{upstream}
scripts/update.sh --dry-run
scripts/update.sh
```

Resolve a diverged branch manually. Review the change and choose the intended revision before updating installed copies. The scripts use the current checkout; synchronization remains a Git operation you run explicitly. When adding a profile or newly published skill, run `install.sh` with that selection. `update.sh` also accepts repeated `--skill` selectors for installed skills. It leaves managed skills retired from the checkout for explicit removal.

For uninstall, review `scripts/uninstall.sh --dry-run`, then run `scripts/uninstall.sh --yes`. Add `--skill NAME` to limit either operation. Uninstall leaves an entire package in place if it has missing files, local edits, or extra files. Preserve those changes, restore the recorded version from a trusted checkout, and retry. Skills under other names and optional global instructions remain available. To restore global instructions after replacement, review the generated backup against the current instructions, preserve any later edits, and restore the version you want manually.

## Interrupted transaction

Deployment holds a per-user lock, stages each skill in a private `transaction-*` directory, and atomically replaces the ownership manifest on the same filesystem. Ordinary write failures roll back the current skill. After a forced interruption, deployment commands pause until the transaction is resolved.

```bash
scripts/recover.sh
scripts/recover.sh --apply
scripts/list-skills.sh
```

The first command previews file moves. Applying recovery under the deployment lock selects the authoritative version from the ownership manifest. An uncommitted operation restores the original package or removes the staged install from discovery by moving it to the journal. A committed operation keeps the committed package. All recovery moves require matching fingerprints for affected managed packages. The tool retains the journal and remaining files as a `recovered-*` directory for inspection. A repeated recovery can finish an earlier recovery that stopped partway.

If recovery flags a changed package, missing or inconsistent journal, or conflicting path, leave the files in place and compare the journal and manifest to trusted checkout copies. Keep a separate copy of the state directory and installed package. The journal's `operation.json` declares the old and new fingerprints, `previous/` may contain the moved original, `incoming/` the staged package and `displaced/` a moved uncommitted package. Resolve the mismatch manually and move the transaction directory out of the active state directory after the manifest agrees with the verified installed package. The recovery test covers process termination; filesystem corruption and sudden power loss can require manual restoration.

### Retained originals

Update and uninstall retain each detached original directory in the private `recovered-*` archive, along with its operation journal. A writable handle opened before the move can still save into the archive after deployment returns. The deployer therefore keeps even originals that matched the ownership record during reconciliation. Archives remain until you remove them.

If reconciliation detects a change immediately after detaching the original, deployment stops before committing. Run `scripts/recover.sh` to check the journal. If it reports changed content, close editors holding the package and preserve the changed `previous/` or `displaced/` files separately. Restore a verified copy matching the committed manifest at the installed path before moving the active journal aside. Review and merge any recovered work manually. For an already archived package, compare its journal and contents against your intended version before deciding what to keep. Review and remove archives only after all writers have closed their handles and you have preserved any needed edits. Archive storage grows with updates and removals.

The deployment lock coordinates its own commands. An editor can still replace a path later, keep writing to a detached original, or change what it sees during a move. Exclusive destination renames protect occupied paths at publication and restoration. Process-interruption tests cover recovery on the local filesystem. Power loss and filesystem damage can still require manual repair.
