#!/usr/bin/env python3
"""Validate the source library before deployment."""
import sys

from library import load_release


def main():
    try:
        release, inventory = load_release()
    except (OSError, ValueError) as exc:
        print(f"Validation failed: {exc}", file=sys.stderr)
        return 1
    print(f"Validated {len(inventory)} skills and {len(release['profiles'])} profiles ({release['version']}).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
