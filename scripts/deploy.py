#!/usr/bin/env python3
"""Deploy repository-managed skills to the current Linux user's Codex environment."""
import argparse
import ctypes
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile

from library import (
    ROOT, LIBRARY, Invalid, fingerprint, kind, load_release, parent_dirs,
    read_json, require, scan_tree, valid_name, validate_ownership,
)


STATE_DIR = f".{LIBRARY}"
AT_FDCWD = -100
RENAME_NOREPLACE = 1


def absolute_dir(value, label):
    path = Path(value)
    require(path.is_absolute() and ".." not in path.parts, f"{label} must be an absolute directory")
    for component in (*reversed(path.parents), path):
        require(kind(component) in {"missing", "directory"}, f"Unsafe {label} component: {component}")
    return path


def rename_exclusive(source, destination):
    """Atomically refuse replacement of any destination, including empty directories."""
    libc = ctypes.CDLL(None, use_errno=True)
    rename = getattr(libc, "renameat2", None)
    require(rename is not None, "Deployment requires Linux renameat2 support")
    rename.argtypes = (ctypes.c_int, ctypes.c_char_p, ctypes.c_int, ctypes.c_char_p, ctypes.c_uint)
    if rename(AT_FDCWD, os.fsencode(source), AT_FDCWD, os.fsencode(destination), RENAME_NOREPLACE):
        error = ctypes.get_errno()
        raise OSError(error, os.strerror(error), str(destination))


def archive_path(transaction):
    return transaction.with_name(transaction.name.replace("transaction-", "recovered-", 1))


def atomic_json(path, data):
    descriptor, temporary_name = tempfile.mkstemp(dir=path.parent, prefix=".manifest-")
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
            json.dump(data, stream, indent=2, sort_keys=True)
            stream.write("\n")
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temporary, path)
    finally:
        temporary.unlink(missing_ok=True)


class Installation:
    def __init__(self):
        home = os.environ.get("HOME")
        require(bool(home), "HOME is required")
        agents = absolute_dir(str(Path(home) / ".agents"), "user data directory")
        self.skills = absolute_dir(str(agents / "skills"), "skills directory")
        self.state = absolute_dir(str(agents / STATE_DIR), "installation state directory")
        self.ledger = self.state / "manifest.json"

    @contextmanager
    def locked(self, read_only):
        if not read_only:
            self.state.mkdir(mode=0o700, parents=True, exist_ok=True)
        lock = self.state / "lock"
        if read_only and kind(lock) == "missing":
            yield
            return
        require(kind(lock) in {"missing", "file"}, f"Unsafe lock: {lock}")
        flags = os.O_RDONLY if read_only else os.O_RDWR | os.O_CREAT
        fd = os.open(lock, flags | os.O_NOFOLLOW | os.O_NONBLOCK, mode=0o600)
        try:
            fcntl.flock(fd, (fcntl.LOCK_SH if read_only else fcntl.LOCK_EX) | fcntl.LOCK_NB)
            yield
        finally:
            os.close(fd)

    def load(self, *, allow_interrupted=False):
        interrupted = sorted(self.state.glob("transaction-*"))
        require(allow_interrupted or not interrupted, "Interrupted deployment; inspect with "
                "scripts/recover.sh (see docs/maintenance.md): " + ", ".join(map(str, interrupted)))
        entry = kind(self.ledger)
        require(entry in {"missing", "file"}, f"Unsafe ownership manifest: {self.ledger}")
        if entry == "missing":
            return {"schema": 1, "library": LIBRARY, "skills": {}}
        return validate_ownership(read_json(self.ledger))

    def save_record(self, data, name, new_record):
        records = data["skills"].copy()
        if new_record is None:
            records.pop(name)
        else:
            records[name] = new_record
        updated = {**data, "skills": records}
        atomic_json(self.ledger, updated)
        data["skills"] = records

    def change(self, data, name, old_record, new_record):
        """Stage a full package, then commit its ownership record. Roll back ordinary errors."""
        self.skills.mkdir(mode=0o700, parents=True, exist_ok=True)
        with_path = Path(tempfile.mkdtemp(prefix="transaction-", dir=self.state))
        target = self.skills / name
        incoming = with_path / "incoming"
        previous = with_path / "previous"
        old_moved = False
        new_moved = False
        preserve_transaction = False
        committed = False
        try:
            atomic_json(with_path / "operation.json", {"skill": name, "old": old_record, "new": new_record})
            if new_record is not None:
                shutil.copytree(ROOT / "skills" / name, incoming, symlinks=True)
                require(scan_tree(incoming) == snapshot(new_record), f"Source changed during staging: {name}")
            require(drift(target, old_record) is None, f"Destination changed during staging: {name}")
            if old_record is not None:
                rename_exclusive(target, previous)
                old_moved = True
                # The detached original can still receive writes through open handles.
                problem = drift(previous, old_record)
                if problem:
                    preserve_transaction = True
                    raise Invalid(f"Moved original changed: {previous}: {problem}")
            if new_record is not None:
                rename_exclusive(incoming, target)
                new_moved = True
            self.save_record(data, name, new_record)
            committed = True
        except Exception:
            if preserve_transaction:
                raise
            try:
                if new_moved:
                    rename_exclusive(target, incoming)
                if old_moved:
                    rename_exclusive(previous, target)
            except (OSError, Invalid):
                preserve_transaction = True
                raise
            raise
        except BaseException:
            # Preserve a journal if interrupted between a rename and its bookkeeping.
            preserve_transaction = True
            raise
        finally:
            if not preserve_transaction:
                if old_moved or (new_moved and not committed):
                    archive = archive_path(with_path)
                    rename_exclusive(with_path, archive)
                    print(f"Retained deployment archive: {archive}")
                else:
                    shutil.rmtree(with_path)


    def recovery_plan(self, transaction, records):
        """Use the committed ledger to choose the authoritative snapshot."""
        require(kind(transaction) == "directory", f"Unsafe transaction: {transaction}")
        journal = transaction / "operation.json"
        require(kind(journal) == "file", f"Missing or unsafe recovery journal: {journal}")
        data = read_json(journal)
        require(isinstance(data, dict) and set(data) == {"skill", "old", "new"} and valid_name(data["skill"]),
                f"Invalid recovery journal: {journal}")
        name, old, new = data["skill"], data["old"], data["new"]
        for record in (old, new):
            if record is not None:
                validate_ownership({"schema": 1, "library": LIBRARY, "skills": {name: record}})
        require(old != new, f"Indistinguishable journal snapshots: {journal}")
        committed = records.get(name)
        target = self.skills / name
        previous = transaction / "previous"
        displaced = transaction / "displaced"
        archive = archive_path(transaction)
        require(kind(archive) == "missing", f"Recovery archive already exists: {archive}")
        require(committed in (old, new), f"Ledger and journal disagree for {name}")
        require(kind(previous) == "missing" or old is not None and drift(previous, old) is None,
                f"Previous package has changed: {previous}")
        if committed == new or drift(target, old) is None:
            problem = drift(target, committed)
            require(problem is None, f"Committed package has changed for {name}: {problem}")
            return name, [(transaction, archive)]

        steps = []
        if kind(target) != "missing":
            require(new is not None and drift(target, new) is None,
                    f"Destination contains files outside the recovery snapshots: {target}")
            require(kind(displaced) == "missing", f"Recovery would overwrite {displaced}")
            steps.append((target, displaced))
        if old is not None:
            require(drift(previous, old) is None, f"Cannot restore original package: {previous}")
            steps.append((previous, target))
        steps.append((transaction, archive))
        return name, steps

    def recover(self, data, apply):
        transactions = sorted(self.state.glob("transaction-*"))
        require(len(transactions) <= 1, "Multiple journals require manual inspection")
        if not transactions:
            print("No interrupted skill deployment.")
            return
        name, moves = self.recovery_plan(transactions[0], data["skills"])
        print(f"{'Recovering' if apply else 'Recovery preview for'} {name}")
        for source, destination in moves:
            print(f"  {source} -> {destination}")
            if apply:
                # An interrupted recovery can be previewed and applied again.
                require(kind(destination) == "missing", f"Recovery destination exists: {destination}")
                rename_exclusive(source, destination)


def snapshot(record):
    return record["files"], parent_dirs(record["files"])


def drift(target, record):
    entry = kind(target)
    if record is None:
        return None if entry == "missing" else "unmanaged destination exists"
    if entry != "directory":
        return f"managed path is {entry}"
    try:
        files, dirs = scan_tree(target)
    except Invalid as exc:
        return str(exc)
    old_files, old_dirs = snapshot(record)
    problems = [f"missing {path}" for path in sorted(old_files.keys() - files.keys())]
    problems += [f"modified {path}" for path in sorted(old_files.keys() & files.keys())
                 if old_files[path] != files[path]]
    problems += [f"unmanaged {path}" for path in sorted(files.keys() - old_files.keys())]
    problems += [f"unmanaged directory {path}" for path in sorted(dirs - old_dirs)
                 if not any(file.startswith(path + "/") for file in files)]
    return ", ".join(problems) or None


def install_global(install, replace, dry_run):
    if not install:
        return True
    raw = os.environ.get("CODEX_HOME") or str(Path(os.environ["HOME"]) / ".codex")
    config_dir = absolute_dir(raw, "CODEX_HOME")
    # Protect discovery and cache paths even if CODEX_HOME is misconfigured.
    protected = {(".agents", "skills"), (".codex", "skills"), ("plugins", "cache")}
    components = config_dir.parts
    require(not ({".system", STATE_DIR} & set(components)
                 or protected.intersection(zip(components, components[1:]))),
            "CODEX_HOME points into a skills, plugin cache or installation-state directory")
    target = config_dir / "AGENTS.md"
    original_kind = kind(target)
    require(original_kind in {"missing", "file"}, f"Unsafe global instructions path: {target}")
    source = ROOT / "config" / "AGENTS.md"
    require(kind(source) == "file", f"Missing reusable global instructions: {source}")
    original_digest = fingerprint(target) if original_kind == "file" else None
    if original_digest == fingerprint(source):
        print(f"skipped global instructions (identical): {target}")
        return True
    if original_kind == "file" and not replace:
        print(f"conflict global instructions (existing file): {target}")
        return False
    if kind(config_dir / "AGENTS.override.md") != "missing":
        print("notice: AGENTS.override.md can take precedence in this Codex profile")
    action = "replace with backup" if original_kind == "file" else "install"
    if dry_run:
        print(f"would {action} global instructions: {target}")
        return True

    config_dir.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=config_dir, prefix=".engineering-agents-")
    staged = Path(name)
    try:
        with os.fdopen(fd, "wb") as stream:
            stream.write(source.read_bytes())
        if original_kind == "file":
            with tempfile.NamedTemporaryFile(dir=config_dir, prefix="AGENTS.md.backup-", delete=False) as backup:
                backup.write(target.read_bytes())
            backup_path = Path(backup.name)
            require(kind(target) == "file" and fingerprint(target) == original_digest
                    and backup_path.read_bytes() == target.read_bytes(),
                    f"Global instructions changed during backup. Inspect {backup_path}")
            print(f"backed up global instructions: {backup_path}")
            os.replace(staged, target)
        else:
            os.link(staged, target)
        print(f"installed global instructions: {target}")
    finally:
        staged.unlink(missing_ok=True)
    return True


def parse():
    command = argparse.ArgumentParser(description=__doc__)
    subcommands = command.add_subparsers(dest="command", required=True)
    install = subcommands.add_parser("install", help="Install new skills from this checkout")
    install.add_argument("--profile", action="append", default=[], help="Add a named profile (repeatable)")
    install.add_argument("--skill", action="append", default=[], help="Add an individual skill (repeatable)")
    install.add_argument("--global-agents", action="store_true", help="Also install reusable global AGENTS.md")
    install.add_argument("--replace-global-agents", action="store_true",
                         help="Authorize replacing existing AGENTS.md after a backup")
    update = subcommands.add_parser("update", help="Update clean managed skills from this checkout")
    uninstall = subcommands.add_parser("uninstall", help="Uninstall clean managed skills")
    uninstall.add_argument("--yes", action="store_true", help="Authorize removal of clean managed copies")
    subcommands.add_parser("list", help="List available skills and local installation status")
    recover = subcommands.add_parser("recover", help="Preview interrupted deployment recovery")
    recover.add_argument("--apply", action="store_true", help="apply the fingerprint-checked recovery plan")
    for subcommand in (install, update, uninstall):
        subcommand.add_argument("--dry-run", action="store_true", help="Show actions without writing files")
    for subcommand in (update, uninstall):
        subcommand.add_argument("--skill", action="append", default=[], help="Limit to a skill (repeatable)")
    args = command.parse_args()
    if args.command == "install" and args.replace_global_agents and not args.global_agents:
        install.error("--replace-global-agents requires --global-agents")
    if args.command == "uninstall" and not (args.dry_run or args.yes):
        uninstall.error("use --dry-run to preview or --yes to authorize removal")
    return args


def selected_names(args, release, managed):
    if args.command == "list":
        return sorted(set(release["skills"]) | managed.keys())
    if args.command == "install":
        names = set(args.skill)
        for profile in args.profile:
            require(profile in release["profiles"], f"Unknown profile: {profile}")
            names.update(release["profiles"][profile])
        if not names:
            names.update(release["profiles"]["complete"])
        require(names <= set(release["skills"]), f"Unknown skills: {sorted(names - set(release['skills']))}")
        return sorted(names)
    require(set(args.skill) <= managed.keys(), f"Unmanaged skills: {sorted(set(args.skill) - managed.keys())}")
    return sorted(args.skill or managed)


def operate(installation, data, release, source, args):
    counts = dict.fromkeys(("installed", "updated", "removed", "skipped", "conflict", "failed"), 0)
    names = selected_names(args, release, data["skills"])
    for name in names:
        old = data["skills"].get(name)
        new = {"version": release["version"], "files": source[name]} if name in source else None
        location = installation.skills / name
        conflict = drift(location, old)
        if args.command == "list":
            availability = "available" if new else "absent from checkout"
            managed = f"managed {old['version']}" if old else "unmanaged"
            detail = f"conflict: {conflict}" if conflict else "clean"
            if not conflict and new != old:
                detail = "update available" if old and new else "not installed" if new else "clean"
            print(f"{name}: {availability}, {managed}, {detail}")
            continue
        if args.command == "update" and new is None and conflict is None:
            counts["skipped"] += 1
            print(f"skipped {name}: absent from checkout")
            continue
        if conflict:
            counts["conflict"] += 1
            print(f"conflict {name}: {conflict}")
            continue

        if args.command == "uninstall":
            verb, new = "removed", None
        elif args.command == "install" and old:
            counts["skipped"] += 1
            print(f"skipped {name}: already managed at {old['version']}; use update.sh to refresh")
            continue
        elif old == new:
            counts["skipped"] += 1
            print(f"skipped {name}: current")
            continue
        else:
            verb = "updated" if old else "installed"

        try:
            if not args.dry_run:
                if old and new and old["files"] == new["files"]:
                    installation.save_record(data, name, new)
                else:
                    installation.change(data, name, old, new)
        except (OSError, Invalid) as exc:
            counts["failed"] += 1
            print(f"failed {name}: {exc}", file=sys.stderr)
            if list(installation.state.glob("transaction-*")):
                break
            continue
        counts[verb] += 1
        prefix = "planned " if args.dry_run else ""
        print(f"{prefix}{verb} {name}")
    if args.command != "list":
        label = "Dry run" if args.dry_run else "Summary"
        print(label + " — " + ", ".join(f"{name}={count}" for name, count in counts.items()))
    return not (counts["conflict"] or counts["failed"])


def main():
    args = parse()
    try:
        installation = Installation()
        if args.command == "recover":
            with installation.locked(not args.apply):
                installation.recover(installation.load(allow_interrupted=True), args.apply)
            return 0
        release, source = load_release()
        with installation.locked(args.command == "list" or args.dry_run):
            data = installation.load()
            if args.command == "list":
                print(f"Checkout {release['version']}; filesystem inventory (runtime activation unverified)")
            success = operate(installation, data, release, source, args)
            if args.command == "install" and success:
                success = install_global(args.global_agents, args.replace_global_agents, args.dry_run)
        return 0 if success else 1
    except (OSError, ValueError) as exc:
        print(f"Deployment stopped: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
