#!/usr/bin/env python3
"""Write the project files that product UI work expects.

  scaffold  Copy AGENTS.md, README.md and docs/product/constraints.md from the
            templates. Existing files are kept unless --force is given.

Non-destructive: it never touches Git, never deletes anything and has no
network operations. Standard library only.
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import Dict, Optional, Sequence


def render_template(text: str, replacements: Dict[str, str]) -> str:
    for key, value in replacements.items():
        text = text.replace("{{%s}}" % key, value)
    return text


def copy_template(source: Path, destination: Path, replacements: Dict[str, str], force: bool) -> bool:
    if destination.exists() and not force:
        print("Keep existing: %s" % destination)
        return False
    destination.parent.mkdir(parents=True, exist_ok=True)
    content = render_template(source.read_text(encoding="utf-8"), replacements)
    destination.write_text(content, encoding="utf-8")
    print("Wrote: %s" % destination)
    return True


def cmd_scaffold(args: argparse.Namespace) -> int:
    repo = Path(args.repo).expanduser().resolve()
    if not repo.is_dir():
        raise SystemExit("Repository directory does not exist: %s" % repo)
    assets = Path(__file__).resolve().parent.parent / "assets"
    replacements = {
        "PROJECT_NAME": args.project_name,
        "PROJECT_SLUG": args.project_slug,
        "SURFACE_TYPE": args.surface_type,
        "CONTENT_PROFILE": args.content_profile,
    }
    copy_template(assets / "AGENTS.template.md", repo / "AGENTS.md", replacements, args.force)
    copy_template(assets / "README.template.md", repo / "README.md", replacements, args.force)
    copy_template(
        assets / "CONSTRAINTS.template.md",
        repo / "docs" / "product" / "constraints.md",
        replacements,
        args.force,
    )
    print("Scaffold complete. Resolve every <fill>/<command> placeholder before committing.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    scaffold = sub.add_parser("scaffold", help="Write minimal project templates.")
    scaffold.add_argument("--repo", default=".")
    scaffold.add_argument("--project-name", required=True)
    scaffold.add_argument("--project-slug", required=True)
    scaffold.add_argument(
        "--surface-type",
        default="operational",
        choices=["operational", "marketing", "content", "mixed", "mobile", "desktop"],
    )
    scaffold.add_argument(
        "--content-profile",
        default="operational-strict",
        choices=["operational-strict", "marketing-approved", "content-approved", "mixed-approved"],
    )
    scaffold.add_argument("--force", action="store_true")
    scaffold.set_defaults(func=cmd_scaffold)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
