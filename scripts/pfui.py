#!/usr/bin/env python3
"""prototype-first-ui command line: one entry point for agents and people.

  See where things stand
    doctor    What this machine and project can do (browsers, automation, stack).
    status    Where each project stands, who acts next and the next command.
    feedback  The user's comments that still need an answer.

  Start and shape a project
    init      Scaffold a design system, app prototype or site prototype.
    rigor     How carefully a project is run: sketch, standard or strict.
    screen    Add a screen to a project, or list its screens.
    migrate   Bring the records of a 5.x project to the current ones.

  Review, one command per step
    stop      Record the user's words confirming the brief or choosing a direction.
    submit    Present files to the user as a review round.
    comment   Record a comment the user made in conversation, or a finding.
    resolve   Answer a comment: what changed, or why nothing did.
    revise    Record that the user asked for changes.
    approve   Record the user's approval and fingerprint the files it covers.

  Look and measure
    serve     Localhost preview with the review workbench: projects, screens,
              flows, comments on the page, approve and request changes.
    shots     Screenshot every state at each size, theme and data set with a
              local Chrome or Edge, plus contact sheets to read first.
    compare   Pair prototype and production screenshots and measure the difference.
    check     Every applicable check under a path: records, contracts, sources,
              content inventory, tokens (with contrast) and design lint.

  Tools behind the checks
    lint      Design lint (see design_lint.py --help).
    tokens    Design tokens: check | build | ramp | contrast (design_tokens.py).
    content   Content inventory: seed | static-scan | check (content_audit.py).
    gate      Workflow gates: review | approval | contract | sources | structure |
              design-scope | implementation-gate (validate_workflow.py).
    scaffold  AGENTS.md, README.md and docs/product/constraints.md templates
              (bootstrap.py).

Standard library only (Python 3.9+). Nothing here uploads, installs or
publishes; serve binds to 127.0.0.1 only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import importlib.util
import json
import os
from pathlib import Path
import platform as platform_module
import re
import shutil
import subprocess
import sys
from typing import Dict, List, Optional, Sequence, Set, Tuple
from urllib.parse import unquote, urlsplit

SCRIPTS = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS.parent
STARTER = SKILL_ROOT / "assets" / "starter"
sys.path.insert(0, str(SCRIPTS))

import design_lint  # noqa: E402
import design_tokens  # noqa: E402
import pfui_records as records  # noqa: E402
import pfui_review as review_ops  # noqa: E402
import pfui_serve  # noqa: E402
from pfui_review import Refusal  # noqa: E402

IGNORED_DIRS = records.IGNORED_DIRS
KINDS = ("system", "app", "site")
KIND_MEDIUM = {"system": "ui", "app": "ui", "site": "site"}
KIND_ENTRY = {"system": "components.html", "app": "index.html", "site": "index.html"}
SHARED_STYLES = ("tokens.css", "base.css", "params.js", "kit.js")
# Files a design system written before they existed may lack; the starter's copy is used instead.
OPTIONAL_STYLES = ("kit.js",)
SPEC_PAGE = records.SPEC_PAGE
SPEC_TOC = """<div class="nav__section">This product</div>
        <a class="nav__item" href="#language">Language</a>
        <a class="nav__item" href="#patterns">Product patterns</a>"""
SPEC_LANGUAGE = """<section class="doc-section" id="language" aria-labelledby="language-title">
        <div class="doc-section__head">
          <h1 id="language-title">Language</h1>
          <p>{{language.direction}}</p>
        </div>
        <ul class="doc-rules">
          <li>{{language.rule-1}}</li>
          <li>{{language.rule-2}}</li>
          <li>{{language.rule-3}}</li>
        </ul>
      </section>"""
SPEC_PATTERNS = """<section class="doc-section" id="patterns" aria-labelledby="patterns-title">
        <div class="doc-section__head">
          <h1 id="patterns-title">Product patterns</h1>
          <p>{{patterns.scope}}</p>
        </div>
        <!-- Show each component the screens add, in every state it has, built from
             the classes and stylesheet the screens use. Remove this section when
             the screens add none. -->
      </section>"""


def spec_page(gallery: str, stylesheet: str) -> str:
    """The system gallery re-pointed at a deliverable's own copy of the styles."""
    page = gallery.replace('href="tokens.css"', 'href="styles/tokens.css"')
    page = page.replace('href="base.css">', 'href="styles/base.css">' + chr(10) + '  <link rel="stylesheet" href="%s">' % stylesheet)
    page = page.replace('src="params.js"', 'src="styles/params.js"').replace('src="kit.js"', 'src="styles/kit.js"')
    page = page.replace("<!-- pfui:toc -->", SPEC_TOC)
    page = page.replace("<!-- pfui:language -->", SPEC_LANGUAGE)
    return page.replace("<!-- pfui:patterns -->", SPEC_PATTERNS)
PASSTHROUGH = {"lint": "design_lint", "tokens": "design_tokens", "content": "content_audit", "gate": "validate_workflow", "scaffold": "bootstrap"}
PROFILES = ["operational-strict", "marketing-approved", "content-approved", "mixed-approved"]


def safe_output() -> None:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass


def skill_version() -> str:
    return records.skill_version()


def run_quiet(command: Sequence[str], cwd: Optional[Path] = None, timeout: int = 10) -> Optional[str]:
    try:
        result = subprocess.run(list(command), cwd=str(cwd) if cwd else None, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    if result.returncode != 0:
        return None
    return (result.stdout or result.stderr).strip()


walk_files = records.walk_files
write_json = records.write_json
load_json = records.load_json


def refused(refusal: Refusal, heading: str = "Refused; nothing was written:") -> int:
    """Print why an operation changed nothing, and return its exit code."""
    print(heading, file=sys.stderr)
    for reason in refusal.reasons:
        print("  - %s" % reason, file=sys.stderr)
    return refusal.code


def default_root() -> Path:
    designs = Path("designs")
    return designs if designs.is_dir() else Path(".")


# --------------------------------------------------------------------------
# doctor
# --------------------------------------------------------------------------

BROWSER_COMMANDS = {
    "chrome": ("google-chrome", "google-chrome-stable", "chrome", "chromium", "chromium-browser"),
    "edge": ("msedge", "microsoft-edge", "microsoft-edge-stable"),
    "firefox": ("firefox",),
}
BROWSER_PATHS = (
    ("chrome", "%ProgramFiles%\\Google\\Chrome\\Application\\chrome.exe"),
    ("chrome", "%ProgramFiles(x86)%\\Google\\Chrome\\Application\\chrome.exe"),
    ("chrome", "%LOCALAPPDATA%\\Google\\Chrome\\Application\\chrome.exe"),
    ("edge", "%ProgramFiles(x86)%\\Microsoft\\Edge\\Application\\msedge.exe"),
    ("edge", "%ProgramFiles%\\Microsoft\\Edge\\Application\\msedge.exe"),
    ("firefox", "%ProgramFiles%\\Mozilla Firefox\\firefox.exe"),
    ("chrome", "/Applications/Google Chrome.app"),
    ("edge", "/Applications/Microsoft Edge.app"),
    ("firefox", "/Applications/Firefox.app"),
    ("safari", "/Applications/Safari.app"),
)
TOOLS = {
    "render-and-automation": ("playwright", "adb", "emulator", "xcrun", "xcodebuild", "flutter"),
    "toolchains": ("swift", "dotnet", "cargo", "java", "gradle", "pnpm", "npm", "bun", "deno"),
}
PY_MODULES = {"playwright": "Playwright (Python)", "PIL": "Pillow"}
JS_PACKAGES = {
    "react": "React", "next": "Next.js", "vue": "Vue", "nuxt": "Nuxt", "svelte": "Svelte", "@sveltejs/kit": "SvelteKit",
    "solid-js": "Solid", "@angular/core": "Angular", "astro": "Astro", "vite": "Vite", "tailwindcss": "Tailwind CSS",
    "@mui/material": "MUI", "@chakra-ui/react": "Chakra UI", "@mantine/core": "Mantine", "antd": "Ant Design",
    "element-plus": "Element Plus", "electron": "Electron", "@tauri-apps/api": "Tauri", "react-native": "React Native",
    "expo": "Expo", "@playwright/test": "Playwright", "playwright": "Playwright", "puppeteer": "Puppeteer",
    "style-dictionary": "Style Dictionary", "@terrazzo/cli": "Terrazzo", "recharts": "Recharts", "d3": "D3",
    "echarts": "ECharts", "chart.js": "Chart.js", "@vitejs/plugin-react": "Vite React", "motion": "Motion", "framer-motion": "Framer Motion", "gsap": "GSAP",
    "@base-ui-components/react": "Base UI", "@base-ui/react": "Base UI", "vaul": "Vaul", "sonner": "Sonner", "react-native-reanimated": "Reanimated",
}
JS_PREFIXES = {"@radix-ui/": "Radix UI", "@storybook/": "Storybook", "@headlessui/": "Headless UI", "@ark-ui/": "Ark UI"}


def detect_browsers() -> Dict[str, str]:
    found: Dict[str, str] = {}
    for name, commands in BROWSER_COMMANDS.items():
        for command in commands:
            path = shutil.which(command)
            if path:
                found.setdefault(name, path)
                break
    for name, raw in BROWSER_PATHS:
        path = Path(os.path.expandvars(raw))
        if "%" not in str(path) and path.exists():
            found.setdefault(name, str(path))
    return found


def detect_project(root: Path) -> Dict[str, object]:
    result: Dict[str, object] = {"root": str(root.resolve()), "stack": [], "platforms": [], "tokenSources": [], "designProjects": []}
    stack: List[str] = []
    platforms: Set[str] = set()
    token_sources: List[str] = []
    files = walk_files(root, max_depth=4)

    def add(label: str) -> None:
        if label not in stack:
            stack.append(label)

    for path in files:
        relative = path.relative_to(root.resolve()).as_posix() if path.is_absolute() else path.as_posix()
        name = path.name
        if name == "package.json":
            data = load_json(path)
            if isinstance(data, dict):
                deps: Dict[str, object] = {}
                for key in ("dependencies", "devDependencies", "peerDependencies"):
                    value = data.get(key)
                    if isinstance(value, dict):
                        deps.update(value)
                for dep in deps:
                    label = JS_PACKAGES.get(dep) or next((label for prefix, label in JS_PREFIXES.items() if dep.startswith(prefix)), None)
                    if label:
                        add(label)
                if any(dep in deps for dep in ("react-native", "expo")):
                    platforms.update({"ios", "android"})
                elif any(dep in deps for dep in ("electron", "@tauri-apps/api")):
                    platforms.add("desktop")
                elif deps:
                    platforms.add("web")
        elif name == "pubspec.yaml":
            add("Flutter")
            platforms.update({"ios", "android"})
        elif name == "Package.swift" or path.parent.name.endswith((".xcodeproj", ".xcworkspace")):
            # Xcode projects are directory bundles; match the files inside them.
            add("Swift/Xcode")
            platforms.add("ios")
        elif name == "AndroidManifest.xml" or name in {"build.gradle.kts", "build.gradle"} and "android" in path.read_text(encoding="utf-8", errors="ignore")[:4000].lower():
            add("Android")
            platforms.add("android")
        elif name.endswith(".csproj"):
            text = path.read_text(encoding="utf-8", errors="ignore")[:6000]
            for marker, label in (("UseWPF", "WPF"), ("UseWinUI", "WinUI"), ("Microsoft.Maui", ".NET MAUI"), ("UseWindowsForms", "WinForms")):
                if marker in text:
                    add(label)
                    platforms.add("desktop")
        elif name == "Cargo.toml" and "tauri" in path.read_text(encoding="utf-8", errors="ignore").lower():
            add("Tauri")
            platforms.add("desktop")
        elif name == "manifest.json":
            data = load_json(path)
            if isinstance(data, dict) and "manifest_version" in data:
                add("Browser extension")
                platforms.add("extension")
        if re.search(r"(?:^|[./-])tokens?(?:\.[a-z]+)?\.json$|design-tokens|tailwind\.config\.|theme\.(?:ts|js|json)$", name, re.IGNORECASE) and "resolved" not in name:
            token_sources.append(relative)
        elif name in {"tokens.css", "variables.css", "colors.xml"} or relative.endswith(".colorset/Contents.json"):
            token_sources.append(relative)
        if name == "design-review.json":
            result["designProjects"].append(path.parent.relative_to(root.resolve()).as_posix() or ".")  # type: ignore[union-attr]
    for directory in (".storybook",):
        if (root / directory).is_dir():
            add("Storybook")
    result["stack"] = stack
    result["platforms"] = sorted(platforms)
    result["tokenSources"] = token_sources[:20]
    return result


def doctor_report(root: Path) -> Dict[str, object]:
    git_version = run_quiet(["git", "--version"])
    in_repo = run_quiet(["git", "rev-parse", "--show-toplevel"], cwd=root) if git_version else None
    dirty = run_quiet(["git", "status", "--porcelain"], cwd=root) if in_repo else None
    browsers = detect_browsers()
    tools = {group: {name: bool(shutil.which(name)) for name in names} for group, names in TOOLS.items()}
    modules = {label: importlib.util.find_spec(module) is not None for module, label in PY_MODULES.items()}
    automation = bool(modules.get("Playwright (Python)") or tools["render-and-automation"].get("playwright") or tools["render-and-automation"].get("adb") or tools["render-and-automation"].get("xcrun"))
    project = detect_project(root)
    return {
        "schemaVersion": 1,
        "skill": {"version": skill_version(), "path": str(SKILL_ROOT)},
        "host": {"os": platform_module.system(), "release": platform_module.release(), "python": platform_module.python_version()},
        "levels": {
            "files": True,
            "shell": True,
            "git": bool(git_version),
            "renderedReview": bool(browsers),
            "automation": automation,
        },
        "git": {"version": git_version, "repository": in_repo, "uncommittedPaths": len(dirty.splitlines()) if dirty else 0},
        "node": run_quiet(["node", "--version"]),
        "browsers": browsers,
        "tools": tools,
        "pythonModules": modules,
        "project": project,
        "notes": [
            "Your agent may have its own browser or preview tool; that also satisfies rendered review.",
            "Report missing capabilities as unverified checks or undelivered formats; never claim them.",
        ],
    }


def print_doctor(report: Dict[str, object]) -> None:
    levels = report["levels"]
    yes = lambda flag: "yes" if flag else "no"  # noqa: E731
    print("prototype-first-ui %s on %s, Python %s" % (report["skill"]["version"], report["host"]["os"], report["host"]["python"]))  # type: ignore[index]
    print("Files + shell: yes   Git: %s   Rendered review: %s   Automation: %s" % (yes(levels["git"]), yes(levels["renderedReview"]), yes(levels["automation"])))  # type: ignore[index]
    git = report["git"]
    if git["repository"]:  # type: ignore[index]
        print("Repository: %s (%d uncommitted path(s))" % (git["repository"], git["uncommittedPaths"]))  # type: ignore[index]
    elif levels["git"]:  # type: ignore[index]
        print("Repository: not inside a Git work tree (product UI commit gates unavailable here)")
    browsers = report["browsers"]
    print("Browsers: %s" % (", ".join(sorted(browsers)) if browsers else "none found on PATH or standard locations"))  # type: ignore[arg-type]
    print("Node: %s" % (report["node"] or "not found (optional)"))
    present = [name for group in report["tools"].values() for name, ok in group.items() if ok]  # type: ignore[union-attr]
    print("Tools: %s" % (", ".join(present) if present else "none of the optional tools"))
    modules = [label for label, ok in report["pythonModules"].items() if ok]  # type: ignore[union-attr]
    print("Python modules: %s" % (", ".join(modules) if modules else "standard library only"))
    project = report["project"]
    print("Project stack: %s" % (", ".join(project["stack"]) or "no framework detected"))  # type: ignore[index]
    print("Platforms: %s" % (", ".join(project["platforms"]) or "unknown"))  # type: ignore[index]
    if project["tokenSources"]:  # type: ignore[index]
        print("Token sources: %s" % ", ".join(project["tokenSources"][:8]))  # type: ignore[index]
    if project["designProjects"]:  # type: ignore[index]
        print("Design deliverables: %s (run `pfui.py status`)" % ", ".join(project["designProjects"]))  # type: ignore[index]
    print("Verification path: %s" % (
        "render with a browser, then `pfui.py check`" if levels["renderedReview"]  # type: ignore[index]
        else "no browser found: use the agent's preview tool if it has one; otherwise deliver a draft and list visual checks as unverified"
    ))


# --------------------------------------------------------------------------
# status
# --------------------------------------------------------------------------

def git_info(project: Path) -> Dict[str, object]:
    top = run_quiet(["git", "rev-parse", "--show-toplevel"], cwd=project)
    if not top:
        return {}
    last = run_quiet(["git", "log", "-1", "--format=%h %cs %s", "--", "."], cwd=project)
    dirty = run_quiet(["git", "status", "--porcelain", "--", "."], cwd=project)
    return {"lastCommit": last or None, "uncommitted": len(dirty.splitlines()) if dirty else 0}


def status_report(root: Path) -> Dict[str, object]:
    entries = []
    for project in records.find_projects(root):
        entry = review_ops.project_status(project, root)
        entry.update(git_info(project))
        entries.append(entry)
    return {"schemaVersion": 1, "root": str(root.resolve()), "projects": entries}


def print_status(report: Dict[str, object]) -> None:
    projects = report["projects"]
    if not projects:
        print("No design deliverables under %s. Start with `pfui.py init <kind>`." % report["root"])
        return
    for entry in projects:  # type: ignore[union-attr]
        detail = ", ".join(str(item) for item in (entry.get("kind"), entry.get("platform"), entry.get("rigor")) if item)
        title = entry["path"] if entry.get("name") in (None, entry["path"]) else "%s  %s" % (entry["path"], entry["name"])
        print("%s%s" % (title, " (%s)" % detail if detail else ""))
        for message in entry.get("problems") or []:
            print("  problem: %s" % message)
        if entry.get("stop"):
            print("  stop: %-12s -> %s" % (entry["stop"], entry["stopNext"]))
            for message in entry.get("stopErrors") or []:
                print("  ran ahead: %s" % message)
        if entry["assets"]:
            print("  waiting on: %s" % ("the user" if entry["waitingOn"] == "user" else "you"))
        if entry.get("round"):
            comments = entry["comments"]
            print("  round %s: %d comment(s) without an answer, %d answered" % (entry["round"], comments["open"], comments["answered"]))
        for asset in entry["assets"]:
            print("  %-18s %s" % (asset["status"], asset["path"]))
            print("  %-18s -> %s" % ("", asset["next"]))
        for surface in entry["surfaces"]:
            print("  surface %-10s %s" % (surface["status"], surface["id"]))
        if entry.get("lastCommit"):
            print("  last commit: %s" % entry["lastCommit"])
        if entry.get("uncommitted"):
            print("  uncommitted changes: %d path(s)" % entry["uncommitted"])
        print("  records: %s" % ", ".join(entry["records"]))


# --------------------------------------------------------------------------
# init
# --------------------------------------------------------------------------


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug or "design"


def render(text: str, values: Dict[str, str]) -> str:
    for key, value in values.items():
        text = text.replace("{{%s}}" % key, value)
    return text


def system_source(explicit: Optional[str]) -> Path:
    if explicit:
        return Path(explicit)
    project_system = Path("designs") / "system"
    if all((project_system / name).is_file() for name in SHARED_STYLES if name not in OPTIONAL_STYLES):
        return project_system
    return STARTER / "system"


def cmd_init(args: argparse.Namespace) -> int:
    kind = args.kind
    name = args.name or ("Design system" if kind == "system" else "Untitled")
    slug = args.slug or ("system" if kind == "system" else slugify(name))
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        print("ERROR: --slug must be lowercase letters, digits and hyphens", file=sys.stderr)
        return 2
    dest = Path(args.dest) if args.dest else Path("designs") / slug
    if args.product and args.rigor not in (None, "strict"):
        print("ERROR: --product means --rigor strict; pass one of them", file=sys.stderr)
        return 2
    rigor = args.rigor or ("strict" if args.product else "standard")
    if kind == "system" and rigor == "strict":
        print("ERROR: a design system has no product surface to contract; strict applies to app and site", file=sys.stderr)
        return 2
    if dest.exists() and any(dest.iterdir()) and not args.force:
        existing = [path.name for path in dest.iterdir()][:8]
        print("ERROR: %s already contains files (%s). Choose another --dest or pass --force to add missing files only." % (dest, ", ".join(existing)), file=sys.stderr)
        return 1
    values = {
        "NAME": name,
        "PROJECT_NAME": name,
        "SLUG": slug,
        "LANG": args.lang,
        "PLATFORM": args.platform,
        "PLATFORM_ATTR": "" if args.platform == "web" else ' data-platform="%s"' % args.platform,
        "DATE": dt.date.today().isoformat(),
    }
    written: List[str] = []
    skipped: List[str] = []

    def place(source: Path, target: Path, templated: bool = True) -> None:
        if target.exists():
            skipped.append(target.as_posix())
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        if templated and source.suffix.lower() in {".html", ".css", ".js", ".json", ".md"}:
            design_tokens.write_text_lf(target, render(source.read_text(encoding="utf-8"), values))
        elif source.suffix.lower() in {".css", ".js"}:
            design_tokens.write_text_lf(target, source.read_text(encoding="utf-8"))
        else:
            shutil.copyfile(source, target)
        written.append(target.as_posix())

    kind_dir = STARTER / kind
    for source in sorted(path for path in kind_dir.rglob("*") if path.is_file()):
        place(source, dest / source.relative_to(kind_dir))
    origin = None
    if kind != "system":
        origin = system_source(args.system)
        for filename in SHARED_STYLES:
            source = origin / filename
            if not source.is_file() and filename in OPTIONAL_STYLES:
                source = STARTER / "system" / filename
            if not source.is_file():
                print("ERROR: design system file missing: %s" % source, file=sys.stderr)
                return 1
            place(source, dest / "styles" / filename, templated=False)
        gallery = origin / "components.html"
        if gallery.is_file() and not (dest / SPEC_PAGE).exists():
            stylesheet = "app.css" if kind == "app" else "site.css"
            design_tokens.write_text_lf(dest / SPEC_PAGE, spec_page(render(gallery.read_text(encoding="utf-8"), values), stylesheet))
            written.append((dest / SPEC_PAGE).as_posix())
    else:
        foundations = SKILL_ROOT / "assets" / "foundations.template.md"
        place(foundations, dest / "foundations.md")
    staged = kind != "system" and rigor != "sketch" and not args.change
    if kind != "system" and rigor != "sketch":
        place(SKILL_ROOT / "assets" / "brief.template.md", dest / records.BRIEF_NAME)

    entry = KIND_ENTRY[kind]
    config: Dict[str, object] = {
        "schemaVersion": records.CONFIG_VERSION, "name": name, "kind": kind, "platform": args.platform, "medium": KIND_MEDIUM[kind],
        "rigor": rigor, "lint": {"disable": [], "ignore": []},
    }
    if kind == "system":
        config["tokens"] = "tokens.json"
    elif origin is not None:
        origin_label = origin.resolve().as_posix()
        try:
            origin_label = origin.resolve().relative_to(Path.cwd().resolve()).as_posix()
        except ValueError:
            if origin.resolve() == (STARTER / "system").resolve():
                origin_label = "prototype-first-ui starter %s" % skill_version()
        config["system"] = {"source": origin_label, "copiedOn": values["DATE"], "files": ["styles/%s" % name for name in SHARED_STYLES]}
        if staged:
            config["stops"] = {"brief": None, "direction": None}
            # The starter cannot decide these for a product; `pfui.py brand` records them.
            config["brand"] = {"accent": None, "voice": None}
        config["screens"] = [{"id": slug, "page": entry}]
        config["flows"] = []
    if not (dest / "pfui.json").exists():
        write_json(dest / "pfui.json", config)
        written.append((dest / "pfui.json").as_posix())
    else:
        config = records.load_config(dest) or config
    if rigor != "sketch" and not (dest / "design-review.json").exists():
        review_assets = [{"path": entry, "status": "draft", "approvalEvidence": None}]
        if (dest / SPEC_PAGE).is_file():
            review_assets.append({"path": SPEC_PAGE, "status": "draft", "approvalEvidence": None})
        write_json(dest / "design-review.json", {"schemaVersion": 1, "assets": review_assets})
        written.append((dest / "design-review.json").as_posix())
    if rigor != "sketch" and not (dest / records.LOG_NAME).exists():
        log = records.empty_log()
        records.add_event(log, "created", via="cli", text="%s, %s" % (kind, rigor))
        records.save_log(dest, log)
        written.append((dest / records.LOG_NAME).as_posix())
    if rigor == "strict" and not (dest / "ui-contract.json").exists():
        write_json(dest / "ui-contract.json", review_ops.new_contract(dest, config, args.profile, slug))
        written.append((dest / "ui-contract.json").as_posix())

    for path in written:
        print("created  %s" % path)
    for path in skipped:
        print("kept     %s (already existed)" % path)
    if kind == "system":
        print("\nNext: re-brand tokens.json, then `pfui.py tokens build %s --out %s` and open %s." % ((dest / "tokens.json").as_posix(), dest.as_posix(), (dest / "components.html").as_posix()))
    else:
        print("\nStyles copied from: %s" % (origin.as_posix() if origin else "-"))
        if (dest / SPEC_PAGE).is_file():
            print("Spec page: %s shows the language and components these screens are built from; keep it true as they change." % (dest / SPEC_PAGE).as_posix())
        if staged:
            print("Next: write %s and have the user confirm it (`pfui.py stop %s brief --evidence \"...\"`)," % ((dest / records.BRIEF_NAME).as_posix(), dest.as_posix()))
            print("      then directions, the language and the screens. `pfui.py status %s` names each next step." % dest.as_posix())
        elif rigor == "sketch":
            print("Next: replace every {{slot}} and design the screen; preview with `pfui.py serve %s`." % dest.as_posix())
            print("      A sketch has no review rounds or approval; `pfui.py rigor %s standard` adds them." % dest.as_posix())
        else:
            print("Next: replace every {{slot}} with evidenced or approved content, design the ready state,")
            print("      preview with `pfui.py serve %s`, then present it with `pfui.py submit %s --note \"...\"`." % (dest.as_posix(), dest.as_posix()))
    return 0


# --------------------------------------------------------------------------
# serve
# --------------------------------------------------------------------------

build_manifest = pfui_serve.build_manifest


def cmd_serve(args: argparse.Namespace) -> int:
    root = Path(args.path or default_root()).resolve()
    if not root.is_dir():
        print("ERROR: not a directory: %s" % root, file=sys.stderr)
        return 2
    bound = pfui_serve.serve_folder(root, args.port, writable=not args.read_only, verbose=args.verbose)
    if bound is None:
        print("ERROR: could not bind 127.0.0.1", file=sys.stderr)
        return 1
    server, session = bound
    manifest = build_manifest(root)
    review_url = "http://127.0.0.1:%d/__pfui/" % session.port
    print("Serving %s (localhost only%s)" % (root, ", read-only" if args.read_only else ""))
    print("  Review:  %s" % review_url)
    print("  Preview: http://127.0.0.1:%d/" % session.port)
    for project in manifest["projects"][:12]:  # type: ignore[index]
        waiting = [asset["path"] for asset in project["assets"] if asset["waitingOn"] == "user"]
        detail = "waiting for the user: %s" % ", ".join(waiting) if waiting else (("at stop: %s" % project["stop"]) if project.get("stop") else "%d screen(s)" % len(project["screens"]))
        print("  %-28s %s" % (project["path"], detail))
    loose = [page for page in manifest["pages"] if page["project"] is None]  # type: ignore[union-attr]
    if loose:
        print("  %d page(s) outside any project" % len(loose))
    print("Page URLs: <page>?state=<id>&variant=<id>&data=worst&theme=dark&platform=ios&motion=slow. Stop with Ctrl+C.", flush=True)
    if args.open:
        import webbrowser

        webbrowser.open(review_url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0


# --------------------------------------------------------------------------
# shots: one screenshot per state, size, theme and data set, plus contact sheets
# --------------------------------------------------------------------------

CAPTURE_BROWSERS = ("chrome", "edge")
APP_BINARIES = {"chrome": "Contents/MacOS/Google Chrome", "edge": "Contents/MacOS/Microsoft Edge"}
SHOT_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
LOOPBACK_HOSTS = {"127.0.0.1", "localhost", "::1"}
SHEET_MAX = 1560  # the long edge a vision model reads without scaling the sheet down
SHEET_PAD, SHEET_GAP, SHEET_LABEL, SHEET_MIN_TILE = 16, 12, 18, 150
MAX_SHOTS = 240


def capture_browser(explicit: Optional[str]) -> Optional[str]:
    """A Chromium-based browser that can write a screenshot without a window."""
    if explicit:
        return explicit if Path(explicit).is_file() else None
    found = detect_browsers()
    for name in CAPTURE_BROWSERS:
        path = found.get(name)
        if not path:
            continue
        if path.endswith(".app"):
            path = str(Path(path) / APP_BINARIES[name])
        if Path(path).is_file():
            return path
    return None


def png_size(path: Path) -> Optional[Tuple[int, int]]:
    try:
        with path.open("rb") as handle:
            head = handle.read(24)
    except OSError:
        return None
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def headless_shot(browser: str, url: str, target: Path, width: int, height: int, sandbox: bool, timeout: int = 90) -> Optional[str]:
    """Write one screenshot; return why it failed, or None."""
    import tempfile

    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        target.unlink()
    # Each run gets its own profile so several can go at once and none touches the user's.
    profile = tempfile.mkdtemp(prefix="pfui-shot-")
    command = [
        browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run", "--no-default-browser-check",
        "--disable-extensions", "--force-device-scale-factor=1", "--user-data-dir=%s" % profile,
        "--window-size=%d,%d" % (width, height), "--virtual-time-budget=4000", "--screenshot=%s" % target.resolve(), url,
    ]
    if not sandbox:
        command.insert(1, "--no-sandbox")
    try:
        result = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, errors="replace", timeout=timeout, check=False)
    except subprocess.TimeoutExpired:
        return "timed out after %ds" % timeout
    except OSError as exc:
        return str(exc)
    finally:
        # The browser can still hold a file for a moment on Windows; a leftover temp folder is harmless.
        shutil.rmtree(profile, ignore_errors=True)
    if png_size(target) is None:
        lines = [line for line in (result.stderr or "").splitlines() if line.strip()]
        return lines[-1][:240] if lines else "the browser wrote no screenshot (exit %d)" % result.returncode
    return None


def shot_sizes(option: str, errors: List[str]) -> List[Tuple[int, int]]:
    sizes: List[Tuple[int, int]] = []
    for value in option.split(","):
        match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", value.strip())
        if not match:
            errors.append("--sizes takes WIDTHxHEIGHT pairs such as 390x844,1280x800; got %r" % value)
            continue
        sizes.append((int(match.group(1)), int(match.group(2))))
    return sizes


def shot_surface(contract: object, page: str, surface_id: Optional[str]) -> Optional[Dict[str, object]]:
    """The contract surface a capture is about: the one named, the one this page enters, or the only one."""
    surfaces = [surface for surface in contract.get("surfaces", []) if isinstance(surface, dict)] if isinstance(contract, dict) and isinstance(contract.get("surfaces"), list) else []
    if surface_id:
        return next((surface for surface in surfaces if surface.get("id") == surface_id), None)
    entered = [surface for surface in surfaces if isinstance(surface.get("prototype"), dict) and surface["prototype"].get("entry") == page]  # type: ignore[union-attr]
    if len(entered) == 1:
        return entered[0]
    return surfaces[0] if len(surfaces) == 1 else None


def reachable(url: str) -> bool:
    import urllib.error
    import urllib.request

    try:
        urllib.request.urlopen(url, timeout=5).close()
    except urllib.error.HTTPError:
        return True  # it answered; the state URLs decide the rest
    except (OSError, ValueError):
        return False
    return True


def shot_matrix(page: Dict[str, object], args: argparse.Namespace) -> Tuple[List[Dict[str, object]], List[str]]:
    """Every combination to capture, each with the file name that identifies it."""
    errors: List[str] = []

    def chosen(option: Optional[str], available: Sequence[str], label: str) -> List[Optional[str]]:
        if option is None:
            return list(available) or [None]
        names = [name for name in option.split(",") if name]
        for name in names:
            if not SHOT_ID.fullmatch(name) or (available and name not in available):
                errors.append("unknown %s %r%s" % (label, name, "; this page has %s" % ", ".join(available) if available else ""))
        return names or [None]

    sizes = shot_sizes(args.sizes, errors)
    states = chosen(args.states, page["states"], "state")  # type: ignore[arg-type]
    variants = chosen(args.variants, page["variants"], "variant")  # type: ignore[arg-type]
    data_sets = chosen(args.data, page["fixtures"], "data set")  # type: ignore[arg-type]
    themes = chosen(args.themes, ("light", "dark"), "theme") if args.themes else [None]
    shots: List[Dict[str, object]] = []
    for variant in variants:
        for state in states:
            for data in data_sets:
                for theme in themes:
                    for width, height in sizes:
                        query = "&".join("%s=%s" % pair for pair in (("variant", variant), ("state", state), ("data", data), ("theme", theme)) if pair[1])
                        name = "_".join(str(part) for part in (variant, state or "page", theme, data) if part)
                        shots.append({
                            "file": "%s_%d.png" % (name, width), "name": name, "width": width, "height": height,
                            "url": "%s%s" % (page["path"], "?" + query if query else ""),
                        })
    return shots, errors


def run_matrix(run: Dict[str, object], args: argparse.Namespace) -> Tuple[List[Dict[str, object]], List[str]]:
    """The states a contract's `run` record lists, at each size."""
    errors: List[str] = []
    sizes = shot_sizes(args.sizes, errors)
    states: Dict[str, str] = run["states"]  # type: ignore[assignment]
    wanted = [name for name in args.states.split(",") if name] if args.states else list(states)
    errors.extend("the contract's run.states has no %r; it lists %s" % (name, ", ".join(states)) for name in wanted if name not in states)
    for option, flag in ((args.variants, "--variants"), (args.data, "--data"), (args.themes, "--themes")):
        if option:
            errors.append("%s does not apply here: run.states names each combination to capture; choose among them with --states" % flag)
    shots = [
        {"file": "%s_%d.png" % (name, width), "name": name, "width": width, "height": height, "url": states[name]}
        for name in wanted if name in states for width, height in sizes
    ]
    return shots, errors


def sheet_layouts(shots: Sequence[Dict[str, object]], scale: float) -> List[Dict[str, object]]:
    """Shelf-pack scaled shots into sheets no larger than SHEET_MAX on either edge."""
    sheets: List[Dict[str, object]] = []
    tiles: List[Dict[str, object]] = []
    x = y = SHEET_PAD
    shelf = right = 0

    def close() -> None:
        if tiles:
            sheets.append({"width": right + SHEET_PAD, "height": y + shelf + SHEET_PAD, "tiles": list(tiles)})

    for shot in shots:
        width, height = max(1, round(int(shot["width"]) * scale)), max(1, round(int(shot["height"]) * scale))  # type: ignore[call-overload]
        box, tall = max(width, SHEET_MIN_TILE), height + SHEET_LABEL
        if x > SHEET_PAD and x + box + SHEET_PAD > SHEET_MAX:
            x, y, shelf = SHEET_PAD, y + shelf + SHEET_GAP, 0
        if tiles and y + tall + SHEET_PAD > SHEET_MAX:
            close()
            tiles.clear()
            x = y = SHEET_PAD
            shelf = right = 0
        tiles.append({"shot": shot, "x": x, "y": y, "width": width, "height": height})
        shelf, right = max(shelf, tall), max(right, x + box)
        x += box + SHEET_GAP
    close()
    return sheets


def sheet_page(sheet: Dict[str, object], folder: Path) -> str:
    import html

    figures = []
    for tile in sheet["tiles"]:  # type: ignore[union-attr]
        shot = tile["shot"]
        label = "%s %s" % (str(shot["name"]).replace("_", " "), shot["width"])
        figures.append(
            '<figure style="left:%dpx;top:%dpx"><figcaption>%s</figcaption><img src="%s" width="%d" height="%d" alt=""></figure>'
            % (tile["x"], tile["y"], html.escape(label), html.escape((folder / str(shot["file"])).resolve().as_uri()), tile["width"], tile["height"])
        )
    return (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<title>Contact sheet</title>\n<style>\n"
        "html,body{margin:0;background:#e9ebef}figure{position:absolute;margin:0}\n"
        "figcaption{height:%dpx;font:11px/%dpx system-ui,sans-serif;color:#16181d;white-space:nowrap}\n"
        "img{display:block;background:#fff;outline:1px solid #b9bfca}\n</style>\n</head>\n<body>\n%s\n</body>\n</html>\n"
        % (SHEET_LABEL, SHEET_LABEL, "\n".join(figures))
    )


ROUND_SIZES = "390x844,1280x800"
ROUND_MAX_SHOTS = 96


def capture_round(
    project: Path, number: int, pages: Sequence[str], since: Optional[int], browser_path: Optional[str], sandbox: bool, jobs: int = 4
) -> Tuple[Optional[Dict[str, object]], Optional[List[Dict[str, object]]], Optional[str]]:
    """Screenshot what a round presents and measure each state against the round before.

    Returns the round's screenshot record, the change of each screenshot (None when there is no earlier
    round to compare with) and, when nothing could be captured, the reason.
    """
    import concurrent.futures
    import threading

    browser = capture_browser(browser_path)
    if browser is None:
        return None, None, "no Chrome or Edge found" if not browser_path else "no file at %s" % browser_path
    known = {page["path"]: page for page in build_manifest(project)["pages"]}  # type: ignore[union-attr]
    defaults = argparse.Namespace(sizes=ROUND_SIZES, states=None, variants=None, data=None, themes=None)
    shots: List[Dict[str, object]] = []
    for name in pages:
        page = known.get(name)
        if page is None:
            continue
        stem = re.sub(r"[^a-z0-9]+", "-", Path(name).with_suffix("").as_posix().lower()).strip("-") or "page"
        for shot in shot_matrix(page, defaults)[0]:
            shots.append(dict(shot, page=name, file="%s__%s" % (stem, shot["file"])))
    dropped = max(0, len(shots) - ROUND_MAX_SHOTS)
    shots = shots[:ROUND_MAX_SHOTS]
    if not shots:
        return None, None, "the round presents no HTML page"
    folder = "screenshots/rounds/%d" % number
    out = project / folder

    def still(url: str) -> str:
        # Motion at rest, so two captures of an unchanged state are the same picture.
        return "%s%smotion=reduce" % (url, "&" if "?" in url else "?")

    bound = pfui_serve.serve_folder(project.resolve(), 0, writable=False)
    if bound is None:
        return None, None, "could not bind 127.0.0.1"
    server = bound[0]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    out.mkdir(parents=True, exist_ok=True)
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(jobs, len(shots)))) as pool:
            failures = list(pool.map(lambda shot: headless_shot(browser, base + still(str(shot["url"])), out / str(shot["file"]), int(shot["width"]), int(shot["height"]), sandbox), shots))  # type: ignore[call-overload]
    finally:
        server.shutdown()
        server.server_close()
    good = [shot for shot, failure in zip(shots, failures) if not failure]
    failed = [{"file": shot["file"], "error": failure} for shot, failure in zip(shots, failures) if failure]
    if not good:
        return None, None, "the browser rendered nothing%s" % ("; in a container or as root, retry with --no-sandbox" if sandbox else "")
    record: Dict[str, object] = {
        "dir": folder,
        "files": [{key: shot[key] for key in ("file", "page", "name", "width", "height", "url")} for shot in good],
        "failed": failed,
        "dropped": dropped,
    }
    before = project / "screenshots" / "rounds" / str(since) if since else None
    if before is None or not before.is_dir():
        return record, None, None
    earlier = {path.name for path in before.glob("*.png")}
    changes: List[Dict[str, object]] = []
    for shot in good:
        name = str(shot["file"])
        if name not in earlier:
            changes.append({"file": name, "change": "added", "share": None})
            continue
        measured = pixel_difference(before / name, out / name, 0)
        if not measured.get("measured"):
            changes.append({"file": name, "change": "unmeasured", "share": None})
            continue
        differs = bool(measured["differentPixels"]) or bool(measured.get("heightDifference"))
        changes.append({"file": name, "change": "changed" if differs else "same", "share": measured["share"], "pixels": measured["differentPixels"]})
    taken = {str(shot["file"]) for shot in good}
    changes.extend({"file": name, "change": "removed", "share": None} for name in sorted(earlier - taken))
    return record, changes, None


def cmd_shots(args: argparse.Namespace) -> int:
    import concurrent.futures
    import tempfile
    import threading

    root = Path(args.path).resolve()
    if not root.is_dir():
        print("ERROR: not a directory: %s" % root, file=sys.stderr)
        return 2
    import validate_workflow
    from urllib.parse import urlsplit as split_url

    side = "production" if args.production else "prototype"
    surface = shot_surface(load_json(root / "ui-contract.json"), args.page, args.surface)
    mapping = surface.get(side) if surface is not None else None
    run = mapping.get("run") if isinstance(mapping, dict) else None
    pages = {page["path"]: page for page in build_manifest(root)["pages"]}  # type: ignore[union-attr]
    page = pages.get(args.page)
    if run is not None:
        problems = validate_workflow.validate_run(run, "%s.run" % side)
        if not problems and split_url(str(run["baseUrl"])).hostname not in LOOPBACK_HOSTS and not args.allow_remote:
            problems.append("%s.run.baseUrl is not on this machine (%s); pass --allow-remote only when the user asked for that host" % (side, run["baseUrl"]))
        if problems:
            for message in problems:
                print("ERROR: %s" % message, file=sys.stderr)
            return 2
        shots, errors = run_matrix(run, args)
    elif args.production:
        print(
            "ERROR: ui-contract.json records no production.run for %s. Add how the product is started and the URL of each state "
            "(tooling: shots), or capture production by hand under the prototype's file names." % ("surface %s" % surface.get("id") if surface else "this project"),
            file=sys.stderr,
        )
        return 2
    elif page is None:
        print("ERROR: no page %s in %s; pages: %s" % (args.page, root, ", ".join(sorted(pages)) or "none"), file=sys.stderr)
        return 2
    else:
        shots, errors = shot_matrix(page, args)
    if not errors and len(shots) > MAX_SHOTS:
        errors.append("%d screenshots is more than one run takes (%d); narrow it with --states, --data, --themes or --sizes" % (len(shots), MAX_SHOTS))
    if errors:
        for message in errors:
            print("ERROR: %s" % message, file=sys.stderr)
        return 2
    browser = capture_browser(args.browser)
    if browser is None:
        print(
            "Cannot capture: %s. Open the review harness in a browser instead (`pfui.py serve`), "
            "and report the rendered result as not seen if there is none." % ("no file at %s" % args.browser if args.browser else "no Chrome or Edge found"),
            file=sys.stderr,
        )
        return 3
    out = Path(args.out) if args.out else root / "screenshots" / side
    server = None
    if run is not None:
        base = str(run["baseUrl"]).rstrip("/")
        if not reachable(base + "/"):
            print(
                "Cannot capture: nothing answers at %s. %s, then run this again." % (base, "Start it with `%s`" % run["start"] if run.get("start") else "Start it"),
                file=sys.stderr,
            )
            return 3
    else:
        bound = pfui_serve.serve_folder(root, 0, writable=False)
        if bound is None:
            print("ERROR: could not bind 127.0.0.1", file=sys.stderr)
            return 1
        server = bound[0]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/" % server.server_address[1]
    out.mkdir(parents=True, exist_ok=True)
    sandbox = not args.no_sandbox
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=max(1, min(args.jobs, len(shots)))) as pool:
            failures = list(pool.map(lambda shot: headless_shot(browser, base + str(shot["url"]), out / str(shot["file"]), int(shot["width"]), int(shot["height"]), sandbox), shots))  # type: ignore[call-overload]
    finally:
        if server is not None:
            server.shutdown()
            server.server_close()
    # What the prototype shows that production has no recorded way to reach stays unverified, and is said so.
    unmapped: List[str] = []
    if args.production and surface is not None:
        prototype = surface.get("prototype")
        prototype_run = prototype.get("run") if isinstance(prototype, dict) else None
        if isinstance(prototype_run, dict) and isinstance(prototype_run.get("states"), dict):
            expected = list(prototype_run["states"])
        elif page is not None:
            defaults = argparse.Namespace(sizes="390x844", states=None, variants=None, data=None, themes=None)
            expected = sorted({str(shot["name"]) for shot in shot_matrix(page, defaults)[0]})
        else:
            expected = []
        unmapped = [name for name in expected if name not in run["states"]]  # type: ignore[index,operator]
    taken = []
    for shot, failure in zip(shots, failures):
        if failure:
            shot["error"] = failure
        else:
            shot["rendered"] = list(png_size(out / str(shot["file"])) or ())
            taken.append(shot)

    sheets: List[str] = []
    if taken and not args.no_sheet:
        with tempfile.TemporaryDirectory(prefix="pfui-sheet-") as scratch:
            for index, sheet in enumerate(sheet_layouts(taken, args.sheet_scale), start=1):
                source = Path(scratch) / ("sheet-%d.html" % index)
                design_tokens.write_text_lf(source, sheet_page(sheet, out))
                name = "sheet-%d.png" % index
                failure = headless_shot(browser, source.resolve().as_uri(), out / name, int(sheet["width"]), int(sheet["height"]), sandbox)  # type: ignore[call-overload]
                if failure:
                    print("WARNING: contact sheet %d not written: %s" % (index, failure), file=sys.stderr)
                else:
                    sheets.append(name)
    report = {"schemaVersion": 1, "root": root.as_posix(), "side": side, "base": base, "out": out.as_posix(), "shots": shots, "sheets": sheets, "unmapped": unmapped}
    write_json(out / "shots.json", report)
    failed = [shot for shot in shots if shot.get("error")]
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print("%d of %d screenshots written to %s" % (len(taken), len(shots), out.as_posix()))
        for name in sheets:
            print("  contact sheet: %s" % (out / name).as_posix())
        for shot in failed[:8]:
            print("  failed %s: %s" % (shot["file"], shot["error"]), file=sys.stderr)
        if unmapped:
            print("  no production URL recorded for: %s. These stay unverified." % ", ".join(unmapped))
        if sheets:
            print("Read the contact sheet first, then open only the screenshots that look wrong. A sheet shows layout, not detail.")
    if not taken:
        print("The browser rendered nothing%s." % ("" if args.no_sandbox else "; in a container or as root, retry with --no-sandbox"), file=sys.stderr)
        return 3
    return 1 if failed else 0


# --------------------------------------------------------------------------
# check
# --------------------------------------------------------------------------


class CheckResult:
    def __init__(self) -> None:
        self.sections: List[Dict[str, object]] = []

    def add(self, kind: str, target: str, errors: Sequence[str] = (), warnings: Sequence[str] = (), notes: Sequence[str] = ()) -> None:
        self.sections.append({"kind": kind, "target": target, "errors": list(errors), "warnings": list(warnings), "notes": list(notes)})


def stale_css(tokens_path: Path) -> Optional[str]:
    css_path = tokens_path.with_name("tokens.css")
    if not css_path.is_file():
        return None
    current = css_path.read_text(encoding="utf-8")
    first_line = current.splitlines()[0] if current else ""
    if "Generated by prototype-first-ui design_tokens.py" not in first_line:
        return None
    token_set = design_tokens.load_token_set(tokens_path, [])
    if token_set.errors:
        return None
    prefix = re.search(r"--prefix (\S+)", first_line)
    fresh = design_tokens.build_css(token_set, tokens_path.name, prefix.group(1) if prefix else "", "--resolve" in first_line)
    if fresh != current:
        return "tokens.css is out of date with %s; run `pfui.py tokens build %s --out %s`" % (tokens_path.name, tokens_path.as_posix(), tokens_path.parent.as_posix())
    return None


def review_consistency(contract: object, review: object) -> Tuple[List[str], List[str]]:
    """Approval lives in design-review.json; each mapped ui-contract surface must agree with it."""
    errors: List[str] = []
    warnings: List[str] = []
    if not isinstance(contract, dict) or not isinstance(review, dict):
        return errors, warnings
    statuses = {
        asset.get("path"): asset.get("status")
        for asset in review.get("assets", []) or []
        if isinstance(asset, dict)
    }
    for surface in contract.get("surfaces", []) or []:
        if not isinstance(surface, dict) or not isinstance(surface.get("prototype"), dict):
            continue
        asset = surface["prototype"].get("assetPath")
        surface_status = surface.get("status")
        review_status = statuses.get(asset)
        if surface_status in {"approved", "implemented"} and review_status != "approved":
            errors.append("surface %s is %s but design-review.json records %s as %s; approval must be recorded first" % (surface.get("id"), surface_status, asset, review_status or "missing"))
        elif review_status == "approved" and surface_status not in {"approved", "implemented"}:
            warnings.append("%s is approved but surface %s is still %s; set it to approved (implementation-gate requires it)" % (asset, surface.get("id"), surface_status))
    return errors, warnings


def run_check(root: Path, final: bool, strict: bool, platform: Optional[str], medium: Optional[str]) -> Dict[str, object]:
    import validate_workflow
    from content_audit import validate_inventory

    result = CheckResult()
    base = root.resolve()
    # Output folders hold products of a project (screenshots, an exported review), never its records.
    files = [path for path in walk_files(root, max_depth=6) if not records.OUTPUT_DIRS & set(path.relative_to(base).parts[:-1])]
    by_name: Dict[str, List[Path]] = {}
    for path in files:
        by_name.setdefault(path.name, []).append(path)

    def label(path: Path) -> str:
        try:
            return path.resolve().relative_to(root.resolve()).as_posix()
        except ValueError:
            return path.as_posix()

    for path in by_name.get("design-review.json", []):
        data = load_json(path)
        if data is None:
            result.add("review", label(path), ["invalid JSON"])
            continue
        errors = validate_workflow.validate_review(data, path.parent)
        stale: List[str] = []
        notes: List[str] = []
        shown: List[str] = []
        if not errors and isinstance(data, dict):
            contract = load_json(path.parent / "ui-contract.json")
            if (path.parent / records.LOG_NAME).is_file():
                try:
                    log = records.load_log(path.parent)
                except records.RecordError:
                    log = None
                for asset in data.get("assets", []) if log is not None else []:
                    if asset.get("status") != "needs-review":
                        continue
                    number, presented = review_ops.presented_state(path.parent, asset["path"], log, contract)
                    if presented == "unrecorded":
                        shown.append("%s is needs-review but no round presented it; present work with `pfui.py submit`, which records what the user is shown" % asset["path"])
                    elif presented == "changed":
                        shown.append("%s changed after it was presented in round %s; present the current files with `pfui.py submit`" % (asset["path"], number))
            for asset in data.get("assets", []):
                if asset.get("status") != "approved":
                    continue
                if asset.get("fingerprint") is None:
                    notes.append("%s is approved without a fingerprint; `pfui.py approve` records one" % asset["path"])
                    continue
                stale.extend(
                    "%s: %s" % (asset["path"], message)
                    for message in validate_workflow.verify_fingerprint(path.parent, asset["path"], asset["fingerprint"], contract)
                )
            if stale:
                notes.append("An approval covers the files as they were. Return a changed file to needs-review and present it again.")
        result.add("review", label(path), errors + (stale if final else []), ([] if final else stale) + shown, notes)
    for path in by_name.get("ui-contract.json", []):
        data = load_json(path)
        if data is None:
            result.add("contract", label(path), ["invalid JSON"])
            continue
        errors = validate_workflow.validate_contract(data, path.parent, "approved" if final else "draft")
        consistency_errors, consistency_warnings = review_consistency(data, load_json(path.parent / "design-review.json"))
        if final:
            consistency_errors, consistency_warnings = consistency_errors + consistency_warnings, []
        result.add("contract", label(path), errors + consistency_errors, consistency_warnings)
    for path in by_name.get("design-sources.json", []):
        data = load_json(path)
        if data is None:
            result.add("sources", label(path), ["invalid JSON"])
            continue
        result.add("sources", label(path), validate_workflow.validate_sources(data, path.parent))
    for path in by_name.get("content-inventory.json", []):
        data = load_json(path)
        if data is None:
            result.add("content", label(path), ["invalid JSON"])
            continue
        errors, warnings = validate_inventory(data, allow_static=not final, fail_on_soft_flags=False)
        if final:
            result.add("content", label(path), errors, warnings)
        else:
            result.add("content", label(path), [], errors + warnings, ["Drafting: inventory gaps are warnings; `check --final` makes them errors."] if errors else [])
    for path in by_name.get("pfui.json", []):
        project = path.parent
        config = load_json(path)
        if config is None:
            result.add("project", label(path), ["invalid JSON"])
            continue
        config_errors, config_warnings = records.validate_config(project, config)
        result.add("project", label(path), config_errors, config_warnings, ["rigor: %s" % records.rigor_of(project, config if isinstance(config, dict) else None)])
        stops = review_ops.stop_report(project)
        if stops is not None:
            stop_warnings: List[str] = []
            if stops["confirmed"]["brief"] and records.brief_state(project)[0] != "written":  # type: ignore[index]
                stop_warnings.append("the brief is recorded as confirmed, but brief.md is missing or not fully written; the brief is kept in that file")
            brand = config.get("brand") if isinstance(config, dict) else None
            if isinstance(brand, dict) and stops["stop"] in {"language", "screens", "approved"}:
                open_brand = [key for key in ("accent", "voice") if not brand.get(key)]
                if open_brand:
                    stop_warnings.append("brand decisions still open: %s. Decide with the user and record them with `pfui.py brand %s`" % (" and ".join(open_brand), label(project)))
            result.add("stops", label(project), stops["errors"], stop_warnings, ["at stop: %s. %s" % (stops["stop"], stops["next"])])  # type: ignore[arg-type]
    for path in by_name.get(records.LOG_NAME, []):
        data = load_json(path)
        result.add("log", label(path), ["invalid JSON"] if data is None else records.validate_log(data))
    token_files = [path for path in files if (path.name == "tokens.json" or path.name.endswith(".tokens.json")) and "styles" not in path.parts]
    for path in token_files:
        report = design_tokens.check_tokens(path)
        failures = ["%s on %s [%s]: %.2f:1 < %s" % (item["fg"], item["bg"], item["mode"], item["ratio"] or 0, item["min"]) for item in report["contrast"] if item["status"] != "pass"]  # type: ignore[union-attr]
        warnings = list(report["warnings"])  # type: ignore[arg-type]
        stale = stale_css(path)
        if stale:
            warnings.append(stale)
        notes = ["%d tokens, %d contrast checks across %s" % (report["tokens"], len(report["contrast"]), ", ".join(report["modes"]))]  # type: ignore[arg-type]
        result.add("tokens", label(path), list(report["errors"]) + failures, warnings, notes)  # type: ignore[arg-type]

    projects = sorted({path.parent for path in by_name.get("pfui.json", []) + by_name.get("design-review.json", [])}, key=lambda item: len(item.parts))
    lint_targets: List[Tuple[Path, List[str]]] = []
    if not projects:
        lint_targets.append((root, []))
    else:
        for project in projects:
            nested = [other.resolve().relative_to(project.resolve()).as_posix() + "/**" for other in projects if other != project and project.resolve() in other.resolve().parents]
            lint_targets.append((project, nested))
        covered = [project.resolve() for project in projects]
        loose = [path for path in files if path.suffix.lower() in {".html", ".htm", ".css"} and not any(base == path.resolve().parent or base in path.resolve().parents for base in covered)]
        if loose:
            lint_targets.append((root, [project.resolve().relative_to(root.resolve()).as_posix() + "/**" for project in projects if project.resolve() != root.resolve()]))
    lint_summary = {"error": 0, "warn": 0, "info": 0}
    lint_findings: List[Dict[str, object]] = []
    for target, nested in lint_targets:
        config = design_lint.Config()
        design_lint.load_config(target / "pfui.json" if (target / "pfui.json").is_file() else None, config)
        if platform:
            config.platform = platform
        if medium:
            config.medium = medium
        config.strict = strict
        config.ignore.extend(nested)
        report = design_lint.lint_paths([target], config, root=target)
        prefix = label(target)
        for item in report["findings"]:  # type: ignore[union-attr]
            item = dict(item)
            item["file"] = item["file"] if prefix in {"", "."} else "%s/%s" % (prefix, item["file"])
            lint_findings.append(item)
        for key in lint_summary:
            lint_summary[key] += report["summary"][key]  # type: ignore[index]

    errors = sum(len(section["errors"]) for section in result.sections) + lint_summary["error"]  # type: ignore[arg-type]
    warnings = sum(len(section["warnings"]) for section in result.sections) + lint_summary["warn"]  # type: ignore[arg-type]
    if strict:
        errors += warnings - lint_summary["warn"]
    return {
        "schemaVersion": 1,
        "root": str(root.resolve()),
        "final": final,
        "sections": result.sections,
        "lint": {"summary": lint_summary, "findings": lint_findings},
        "summary": {"errors": errors, "warnings": warnings},
        "passed": errors == 0,
        "notVerified": [
            "Rendered appearance, hierarchy, clipping and responsive behavior (inspect in a browser).",
            "Interaction, keyboard order and screen-reader output (exercise the flow).",
            "Motion feel, interruption and gestures (play it slowed down; gestures on a real device).",
            "Behavior under worst-case data (flip the data sets in the review harness).",
            "Truth, necessity and approval of copy (content contract review).",
        ],
    }


def print_check(report: Dict[str, object]) -> None:
    print("Checking %s%s" % (report["root"], " (final sign-off)" if report["final"] else ""))
    for section in report["sections"]:  # type: ignore[union-attr]
        status = "FAIL" if section["errors"] else ("WARN" if section["warnings"] else "ok")
        print("%-4s %-8s %s" % (status, section["kind"], section["target"]))
        for message in section["errors"]:
            print("       error: %s" % message)
        for message in section["warnings"][:12]:
            print("       warn:  %s" % message)
        if len(section["warnings"]) > 12:
            print("       ... %d more warnings" % (len(section["warnings"]) - 12))
        for message in section["notes"]:
            print("       note:  %s" % message)
    lint = report["lint"]
    for item in lint["findings"]:  # type: ignore[index]
        if item["severity"] != "info":
            print("%s:%s  %-5s %-18s %s" % (item["file"], item["line"], item["severity"], item["rule"], item["message"]))
    summary = lint["summary"]  # type: ignore[index]
    print("lint: %d error(s), %d warning(s), %d info" % (summary["error"], summary["warn"], summary["info"]))
    total = report["summary"]
    print("%s: %d error(s), %d warning(s)." % ("Check passed" if report["passed"] else "Check failed", total["errors"], total["warnings"]))  # type: ignore[index]
    print("Not verified by static checks:")
    for item in report["notVerified"]:  # type: ignore[union-attr]
        print("  - %s" % item)


# --------------------------------------------------------------------------
# compare: prototype and production screenshots as pairs
# --------------------------------------------------------------------------

PNG_CHANNELS = {0: 1, 2: 3, 4: 2, 6: 4}


def read_png(path: Path) -> Optional[Tuple[int, int, int, bytearray]]:
    """Width, height, channels and unfiltered rows of an 8-bit non-interlaced PNG; None for anything else."""
    import struct
    import zlib

    data = path.read_bytes()
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        return None
    position = 8
    header = None
    compressed = bytearray()
    while position + 8 <= len(data):
        length, kind = struct.unpack(">I4s", data[position:position + 8])
        body = data[position + 8:position + 8 + length]
        position += 12 + length
        if kind == b"IHDR":
            header = struct.unpack(">IIBBBBB", body)
        elif kind == b"IDAT":
            compressed.extend(body)
        elif kind == b"IEND":
            break
    if header is None:
        return None
    width, height, depth, colour, _compression, _filter, interlace = header
    if depth != 8 or colour not in PNG_CHANNELS or interlace != 0:
        return None
    channels = PNG_CHANNELS[colour]
    stride = width * channels
    try:
        raw = zlib.decompress(bytes(compressed))
    except zlib.error:
        return None
    if len(raw) < height * (stride + 1):
        return None
    out = bytearray(height * stride)
    previous = bytearray(stride)
    for row in range(height):
        start = row * (stride + 1)
        kind = raw[start]
        line = bytearray(raw[start + 1:start + 1 + stride])
        if kind == 1:
            for i in range(channels, stride):
                line[i] = (line[i] + line[i - channels]) & 255
        elif kind == 2:
            for i in range(stride):
                line[i] = (line[i] + previous[i]) & 255
        elif kind == 3:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                line[i] = (line[i] + ((left + previous[i]) >> 1)) & 255
        elif kind == 4:
            for i in range(stride):
                left = line[i - channels] if i >= channels else 0
                up = previous[i]
                corner = previous[i - channels] if i >= channels else 0
                estimate = left + up - corner
                dl, du, dc = abs(estimate - left), abs(estimate - up), abs(estimate - corner)
                line[i] = (line[i] + (left if dl <= du and dl <= dc else (up if du <= dc else corner))) & 255
        elif kind != 0:
            return None
        out[row * stride:(row + 1) * stride] = line
        previous = line
    return width, height, channels, out


def exact_row_difference(line_a: bytes, line_b: bytes, channels: int) -> int:
    """How many pixels of two rows differ in any channel, without a per-pixel loop."""
    length = len(line_a)
    delta = (int.from_bytes(line_a, "big") ^ int.from_bytes(line_b, "big")).to_bytes(length, "big")
    if channels == 1:
        return length - delta.count(0)
    merged = 0
    for channel in range(channels):
        merged |= int.from_bytes(delta[channel::channels], "big")
    pixels = length // channels
    return pixels - merged.to_bytes(pixels, "big").count(0)


def pixel_difference(first: Path, second: Path, tolerance: int) -> Dict[str, object]:
    """Share of pixels whose colour differs by more than the tolerance, over the area both images cover."""
    a, b = read_png(first), read_png(second)
    if a is None or b is None:
        return {"measured": False, "reason": "not an 8-bit non-interlaced PNG"}
    result: Dict[str, object] = {"prototypeSize": [a[0], a[1]], "productionSize": [b[0], b[1]]}
    if a[0] != b[0]:
        result.update({"measured": False, "reason": "widths differ (%d and %d); capture both at the same viewport" % (a[0], b[0])})
        return result
    width, rows = a[0], min(a[1], b[1])
    colour = min(a[2], b[2], 3) if a[2] >= 3 and b[2] >= 3 else 1
    different = 0
    first_row: Optional[int] = None
    last_row: Optional[int] = None
    for row in range(rows):
        line_a = a[3][row * width * a[2]:(row + 1) * width * a[2]]
        line_b = b[3][row * width * b[2]:(row + 1) * width * b[2]]
        if a[2] == b[2] and line_a == line_b:
            continue
        count = 0
        if tolerance == 0 and a[2] == b[2]:
            count = exact_row_difference(line_a, line_b, a[2])
            if count:
                different += count
                first_row = row if first_row is None else first_row
                last_row = row
            continue
        for x in range(width):
            pa, pb = x * a[2], x * b[2]
            for channel in range(colour):
                if abs(line_a[pa + channel] - line_b[pb + channel]) > tolerance:
                    count += 1
                    break
        if count:
            different += count
            first_row = row if first_row is None else first_row
            last_row = row
    result.update({
        "measured": True,
        "differentPixels": different,
        "comparedPixels": width * rows,
        "share": round(100.0 * different / (width * rows), 3) if width and rows else 0.0,
        "rows": [first_row, last_row] if first_row is not None else None,
        "heightDifference": a[1] - b[1],
    })
    return result


def cmd_compare(args: argparse.Namespace) -> int:
    import html

    prototype, production = Path(args.prototype), Path(args.production)
    for folder in (prototype, production):
        if not folder.is_dir():
            print("ERROR: not a folder: %s" % folder, file=sys.stderr)
            return 2
    left = {path.name: path for path in sorted(prototype.glob("*.png"))}
    right = {path.name: path for path in sorted(production.glob("*.png"))}
    pairs = []
    for name in sorted(set(left) & set(right)):
        entry: Dict[str, object] = {"name": name, "prototype": left[name].as_posix(), "production": right[name].as_posix()}
        entry.update({"measured": False, "reason": "skipped (--no-pixels)"} if args.no_pixels else pixel_difference(left[name], right[name], args.tolerance))
        pairs.append(entry)
    report = {
        "schemaVersion": 1,
        "tolerance": args.tolerance,
        "pairs": pairs,
        "onlyPrototype": sorted(set(left) - set(right)),
        "onlyProduction": sorted(set(right) - set(left)),
    }
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)

    def source(path: str) -> str:
        try:
            return Path(os.path.relpath(path, out.parent)).as_posix()
        except ValueError:
            return Path(path).resolve().as_uri()

    rows = []
    for entry in pairs:
        if entry.get("measured"):
            where = entry.get("rows")
            measure = "%s%% of pixels differ" % entry["share"] + (" (rows %d-%d)" % (where[0], where[1]) if where else "")  # type: ignore[index]
            if entry.get("heightDifference"):
                measure += "; heights differ by %dpx" % abs(int(entry["heightDifference"]))  # type: ignore[arg-type]
        else:
            measure = "not measured: %s" % entry.get("reason")
        rows.append(
            "<section><h2>%s</h2><p>%s</p><div class=\"pair\"><figure><figcaption>Prototype</figcaption><img src=\"%s\" alt=\"Prototype: %s\"></figure>"
            "<figure><figcaption>Production</figcaption><img src=\"%s\" alt=\"Production: %s\"></figure></div></section>"
            % (html.escape(str(entry["name"])), html.escape(measure), html.escape(source(str(entry["prototype"]))), html.escape(str(entry["name"])), html.escape(source(str(entry["production"]))), html.escape(str(entry["name"])))
        )
    missing = "".join("<li>%s: only in the prototype folder</li>" % html.escape(name) for name in report["onlyPrototype"]) + "".join("<li>%s: only in the production folder</li>" % html.escape(name) for name in report["onlyProduction"])  # type: ignore[union-attr]
    page = (
        "<!doctype html>\n<html lang=\"en\">\n<head>\n<meta charset=\"utf-8\">\n<meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">\n"
        "<title>Prototype and production, side by side</title>\n<style>\n"
        "body{margin:0;padding:1.5rem;font:0.875rem/1.5 system-ui,sans-serif;color:#16181d;background:#f4f5f7}\n"
        "h1{font-size:1.25rem;margin:0 0 0.25rem}h2{font-size:1rem;margin:0}section{margin-top:2rem}p{margin:0.25rem 0 0.75rem;color:#4a5060}\n"
        ".pair{display:grid;grid-template-columns:1fr 1fr;gap:1rem;align-items:start}figure{margin:0}figcaption{margin-bottom:0.25rem;font-weight:600}\n"
        "img{display:block;max-width:100%%;height:auto;border:1px solid #c9ced8;background:#fff}\n</style>\n</head>\n<body>\n<main>\n"
        "<h1>Prototype and production, side by side</h1>\n<p>%d pair(s). A pixel counts as different when a colour channel is off by more than %d of 255. "
        "The number says how much differs, not whether it matters: read each pair and list the differences in wording, token values and component states.</p>\n%s\n%s\n</main>\n</body>\n</html>\n"
        % (len(pairs), args.tolerance, "<ul>%s</ul>" % missing if missing else "", "\n".join(rows))
    )
    design_tokens.write_text_lf(out, page)
    report["out"] = out.as_posix()
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        for entry in pairs:
            print("%-40s %s" % (entry["name"], ("%s%% differ" % entry["share"]) if entry.get("measured") else "not measured: %s" % entry.get("reason")))
        for name in report["onlyPrototype"]:  # type: ignore[union-attr]
            print("%-40s only in prototype" % name)
        for name in report["onlyProduction"]:  # type: ignore[union-attr]
            print("%-40s only in production" % name)
        print("Wrote %s" % out.as_posix())
    if args.fail_over is not None:
        over = [str(entry["name"]) for entry in pairs if not entry.get("measured") or float(entry["share"]) > args.fail_over or entry.get("heightDifference")]  # type: ignore[arg-type]
        alone = list(report["onlyPrototype"]) + list(report["onlyProduction"])  # type: ignore[call-overload]
        if over or alone:
            print("Over the limit of %s%%: %s" % (args.fail_over, ", ".join(over + ["%s (no partner)" % name for name in alone])), file=sys.stderr)
            return 1
    return 0 if pairs else 1


# --------------------------------------------------------------------------
# probe: measure the rendered page; verify: check and probe as one answer; export
# --------------------------------------------------------------------------

PROBE_SEVERITY = {"page-overflow": "p1", "broken-image": "p1", "missing-file": "p1", "script-error": "p1", "clipped-text": "p2", "small-target": "p2"}

def probe_project(project: Path, args: argparse.Namespace) -> Tuple[Optional[Dict[str, object]], List[str], int]:
    """Open every state of a project's pages in a headless browser and measure what static rules cannot see.

    Returns the report, or the reasons there is none together with the exit code they mean.
    """
    import threading
    from urllib.parse import parse_qs

    import pfui_capture

    project = project.resolve()
    known = {page["path"]: page for page in build_manifest(project)["pages"]}  # type: ignore[union-attr]
    narrowed = bool(args.states or args.variants or args.data)
    names = list(args.page or [])
    if narrowed and len(names) != 1:
        return None, ["--states, --variants and --data belong to one page; name it with --page"], 2
    missing = [name for name in names if name not in known]
    if missing:
        return None, ["no page %s in %s; pages: %s" % (", ".join(missing), project, ", ".join(sorted(known)) or "none")], 2
    names = names or list(known)
    if not names:
        return None, ["%s has no HTML page to open" % project], 2
    addresses: List[Dict[str, object]] = []
    errors: List[str] = []
    for name in names:
        shots, problems = shot_matrix(known[name], args)
        errors.extend(problems)
        addresses.extend(dict(shot, page=name) for shot in shots)
    if not errors and len(addresses) > MAX_SHOTS:
        errors.append("%d addresses is more than one run opens (%d); narrow it with --page, --states, --data, --themes or --sizes" % (len(addresses), MAX_SHOTS))
    if errors:
        return None, sorted(set(errors)), 2
    pfui_capture.trace("%d addresses listed" % len(addresses))
    browser_path = capture_browser(args.browser)
    if browser_path is None:
        return None, ["no file at %s" % args.browser if args.browser else "no Chrome or Edge found"], 3
    pfui_capture.trace("browser found")
    bound = pfui_serve.serve_folder(project, 0, writable=False)
    if bound is None:
        return None, ["could not bind 127.0.0.1"], 3
    pfui_capture.trace("server bound")
    server = bound[0]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = "http://127.0.0.1:%d/" % server.server_address[1]
    found: Dict[Tuple[str, str, str], Dict[str, object]] = {}
    failed: List[Dict[str, object]] = []
    try:
        with pfui_capture.Browser(browser_path, sandbox=not args.no_sandbox) as browser:
            for address in addresses:
                url = str(address["url"])
                query = parse_qs(urlsplit(url).query)
                where = {key: (query.get(key) or [None])[0] for key in ("state", "variant", "data", "theme")}
                where["width"] = address["width"]  # type: ignore[assignment]
                try:
                    # Motion at rest, so a measurement is not taken halfway through a transition.
                    measured = pfui_capture.probe_page(browser, "%s%s%smotion=reduce" % (base, url, "&" if "?" in url else "?"), int(address["width"]), int(address["height"]), args.target)  # type: ignore[call-overload]
                except pfui_capture.CaptureError as problem:
                    failed.append({"page": address["page"], "url": url, "width": address["width"], "error": str(problem)})
                    continue
                for item in measured["findings"]:  # type: ignore[union-attr]
                    # The port is new on every run; without it the same finding reads the same twice.
                    item["detail"] = str(item.get("detail") or "").replace(base, "")
                    key = (str(address["page"]), str(item["rule"]), str(item.get("selector") or item.get("detail")))
                    entry = found.setdefault(key, {
                        "page": address["page"], "rule": item["rule"], "severity": PROBE_SEVERITY.get(str(item["rule"]), "p2"),
                        "selector": item.get("selector"), "label": item.get("label") or "", "detail": item.get("detail") or "",
                        "rect": item.get("rect"), "viewport": [address["width"], address["height"]], "seen": [],
                    })
                    entry["seen"].append(where)  # type: ignore[union-attr]
    except pfui_capture.CaptureError as problem:
        return None, ["%s%s" % (problem, "" if args.no_sandbox else "; in a container or as root, retry with --no-sandbox")], 3
    finally:
        server.shutdown()
        server.server_close()
    if addresses and len(failed) == len(addresses):
        return None, ["the browser opened none of the %d addresses: %s" % (len(addresses), failed[0]["error"])], 3
    order = {"p0": 0, "p1": 1, "p2": 2, "p3": 3}
    findings = sorted(found.values(), key=lambda entry: (order[str(entry["severity"])], str(entry["page"]), str(entry["rule"]), str(entry["selector"])))
    states_of = {name: {str((parse_qs(urlsplit(str(a["url"])).query).get("state") or [""])[0]) for a in addresses if a["page"] == name} for name in names}
    for entry in findings:
        seen_states = {str(where.get("state") or "") for where in entry["seen"]}  # type: ignore[union-attr]
        entry["everyState"] = seen_states == states_of[str(entry["page"])]
    return {
        "schemaVersion": 1, "project": project.as_posix(), "pages": names, "addresses": len(addresses), "target": args.target,
        "complete": not narrowed and not args.themes, "failed": failed, "findings": findings,
    }, [], 0


def probe_where(entry: Dict[str, object]) -> str:
    """Where a finding shows, shortest true wording: every state, or the states by width."""
    by_width: Dict[int, List[str]] = {}
    for where in entry["seen"]:  # type: ignore[union-attr]
        label = "/".join(str(where[key]) for key in ("variant", "state", "data", "theme") if where.get(key)) or "page"
        by_width.setdefault(int(where["width"]), [])
        if label not in by_width[int(where["width"])]:
            by_width[int(where["width"])].append(label)
    parts = []
    for width in sorted(by_width):
        labels = by_width[width]
        parts.append("%dpx%s" % (width, "" if labels == ["page"] else ": " + (", ".join(labels[:6]) + (" and %d more" % (len(labels) - 6) if len(labels) > 6 else ""))))
    return "; ".join(parts)


def probe_text(entry: Dict[str, object]) -> str:
    if entry["rule"] in {"script-error", "missing-file"}:
        return "%s: %s. Seen at %s." % ("The page raised an error" if entry["rule"] == "script-error" else "The page asks for a file it does not get", str(entry["detail"]).rstrip("."), probe_where(entry))
    subject = '"%s" ' % entry["label"] if entry.get("label") and entry.get("selector") else ""
    return "%s%s. Seen at %s." % (subject, entry["detail"], probe_where(entry))


def record_probe(project: Path, report: Dict[str, object]) -> Tuple[List[str], List[str], List[str]]:
    """Keep new findings in the review log; name those already there, and those that no longer show."""
    log = records.load_log(project)
    open_items = [item for item in records.items_of(log, sources=("probe",), statuses=records.ITEM_OPEN)]

    def key_of(item: Dict[str, object]) -> Tuple[str, str, str]:
        anchor = item.get("anchor") if isinstance(item.get("anchor"), dict) else {}
        return (str(item.get("page")), str(item.get("rule")), str(anchor.get("selector") or ""))  # type: ignore[union-attr]

    existing = {key_of(item): str(item["id"]) for item in open_items}
    added: List[str] = []
    kept: List[str] = []
    current = set()
    for entry in report["findings"]:  # type: ignore[union-attr]
        key = (str(entry["page"]), str(entry["rule"]), str(entry.get("selector") or ""))
        current.add(key)
        if key in existing:
            kept.append(existing[key])
            continue
        first = min(entry["seen"], key=lambda where: int(where["width"]))  # type: ignore[arg-type,call-overload]
        anchor = {"selector": entry["selector"], "label": entry["label"], "point": [0.5, 0.5], "viewport": entry["viewport"]} if entry.get("selector") else None
        if anchor is not None and isinstance(entry.get("rect"), list):
            anchor["rect"] = entry["rect"]
        item = review_ops.add_comment(
            project, probe_text(entry), page=str(entry["page"]), state=None if entry["everyState"] else first.get("state"), variant=first.get("variant"),
            width=int(first["width"]), anchor=anchor, source="probe", severity=str(entry["severity"]), rule=str(entry["rule"]), via="probe",
        )
        existing[key] = str(item["id"])
        added.append(str(item["id"]))
    probed = set(report["pages"])  # type: ignore[arg-type]
    gone = [str(item["id"]) for item in open_items if report["complete"] and str(item.get("page")) in probed and key_of(item) not in current]
    return added, kept, gone


def print_probe(report: Dict[str, object]) -> None:
    findings = report["findings"]
    print("Opened %d address(es) of %d page(s); %s" % (report["addresses"], len(report["pages"]), "%d finding(s)" % len(findings) if findings else "nothing to report"))  # type: ignore[arg-type]
    for entry in findings:  # type: ignore[union-attr]
        print("%s %-13s %s  %s" % (str(entry["severity"]).upper(), entry["rule"], entry["page"], ('"%s" (%s)' % (entry["label"], entry["selector"])) if entry.get("selector") else ""))
        print("   %s" % entry["detail"])
        print("   seen at %s" % probe_where(entry))
    for failure in report["failed"][:6]:  # type: ignore[index]
        print("  not opened: %s at %s: %s" % (failure["url"], failure["width"], failure["error"]), file=sys.stderr)


def cmd_probe(args: argparse.Namespace) -> int:
    project = Path(args.path)
    if not project.is_dir():
        print("ERROR: not a directory: %s" % project, file=sys.stderr)
        return 2
    report, reasons, code = probe_project(project, args)
    if report is None:
        if code == 3:
            print("Cannot probe: %s. The rendered result stays unmeasured; say so, and open the pages in a browser (`pfui.py serve`)." % "; ".join(reasons), file=sys.stderr)
        else:
            for reason in reasons:
                print("ERROR: %s" % reason, file=sys.stderr)
        return code
    if args.record:
        try:
            added, kept, gone = record_probe(project, report)
        except (Refusal, records.RecordError) as problem:
            return refused(problem if isinstance(problem, Refusal) else Refusal([str(problem)], 2), "Measured, but not recorded:")
        report["recorded"] = {"added": added, "kept": kept, "gone": gone}
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print_probe(report)
        if args.record:
            recorded = report["recorded"]
            print("Recorded %d new finding(s)%s%s." % (
                len(recorded["added"]),  # type: ignore[index]
                " (%s)" % ", ".join(recorded["added"]) if recorded["added"] else "",  # type: ignore[index]
                "; %d already open" % len(recorded["kept"]) if recorded["kept"] else "",  # type: ignore[index]
            ))
            if recorded["gone"]:  # type: ignore[index]
                print("No longer measured: %s. Answer them with `pfui.py resolve %s %s --note \"...\"`." % (", ".join(recorded["gone"]), review_ops.shown_path(project), " ".join(recorded["gone"])))  # type: ignore[index]
        elif report["findings"]:
            print("A measurement is where to look, not a verdict: open each one, fix what is wrong, and say why for any you leave.")
    return 1 if report["findings"] or report["failed"] else 0


def verify_project(project: Path, args: argparse.Namespace) -> Tuple[Dict[str, object], int]:
    check = run_check(project, args.final, args.strict, None, None)
    result: Dict[str, object] = {"project": project.resolve().as_posix(), "check": check, "probe": None, "probeSkipped": None}
    code = 0 if check["passed"] else 1
    if args.no_probe:
        result["probeSkipped"] = "--no-probe"
    else:
        options = argparse.Namespace(page=None, states=None, variants=None, data=None, themes=None, sizes=args.sizes, target=args.target, browser=args.browser, no_sandbox=args.no_sandbox)
        report, reasons, probe_code = probe_project(project, options)
        if report is None:
            result["probeSkipped"] = "; ".join(reasons)
            code = code or (3 if probe_code == 3 else 2)
        else:
            result["probe"] = report
            if report["failed"] or any(entry["severity"] in {"p0", "p1"} or args.strict for entry in report["findings"]):  # type: ignore[union-attr]
                code = code or 1
    result["passed"] = code == 0
    return result, code


def cmd_verify(args: argparse.Namespace) -> int:
    """Everything a machine can say about a project, as one exit code: the static checks, then the rendered page."""
    root = Path(args.path)
    if not root.is_dir():
        print("ERROR: not a directory: %s" % root, file=sys.stderr)
        return 2
    projects = [root] if (root / records.CONFIG_NAME).is_file() else records.find_projects(root)
    if not projects:
        print("ERROR: no design project (a folder with %s) in %s" % (records.CONFIG_NAME, root), file=sys.stderr)
        return 2
    results = []
    worst = 0
    for project in projects:
        result, code = verify_project(project, args)
        results.append(result)
        # A failure outranks a skipped measurement: 1 says something is wrong, 3 only that it was not looked at.
        worst = code if worst == 0 or code == 1 else worst
        if args.json:
            continue
        print_check(result["check"])  # type: ignore[arg-type]
        if result["probe"] is not None:
            print_probe(result["probe"])  # type: ignore[arg-type]
        elif args.no_probe:
            print("Rendered pages not measured (--no-probe).")
        else:
            print("Rendered pages not measured: %s. Pass --no-probe to accept the static checks alone." % result["probeSkipped"], file=sys.stderr)
        print("verify %s: %s\n" % (review_ops.shown_path(project), "passed" if code == 0 else "not passed"))
    if args.json:
        print(json.dumps({"schemaVersion": 1, "passed": worst == 0, "projects": results}, ensure_ascii=True, indent=2))
    return worst


EXPORT_SKIP = {"exports", "handoff", "__pycache__", "node_modules", ".git"}


def cmd_export(args: argparse.Namespace) -> int:
    """A folder that opens the review without a server: the workbench, the project's files and its records, read-only."""
    project = Path(args.path).resolve()
    if not (project / records.CONFIG_NAME).is_file():
        print("ERROR: %s is not a design project (no %s)" % (project, records.CONFIG_NAME), file=sys.stderr)
        return 2
    out = Path(args.out).resolve() if args.out else project / "exports" / "review"
    if out == project or project in out.parents and "exports" not in out.relative_to(project).parts[:1]:
        print("ERROR: write the export outside the project, or under its exports/ folder", file=sys.stderr)
        return 2
    if out.exists():
        if not (out / "pfui-export.json").is_file() and any(out.iterdir()):
            print("ERROR: %s exists and is not an earlier export; choose another --out" % out, file=sys.stderr)
            return 2
        shutil.rmtree(out)
    files = out / "files" / project.name
    shutil.copytree(project, files, ignore=lambda folder, names: [name for name in names if name in EXPORT_SKIP or (name == "screenshots" and args.no_shots)])
    for name in sorted(path.name for path in pfui_serve.WORKBENCH.iterdir() if path.suffix in {".css", ".js"}):
        shutil.copyfile(pfui_serve.WORKBENCH / name, out / name)
    root = out / "files"
    manifest = pfui_serve.build_manifest(root)
    manifest["root"] = project.name
    manifest["session"] = {"token": None, "writable": False}
    manifest["exported"] = records.now_iso()
    detail = pfui_serve.project_detail(files, root)
    bundle = {"manifest": manifest, "projects": {project.name: detail}, "base": "files/"}
    # "</" inside a script element would end it early, wherever it sits in the data.
    data = json.dumps(bundle, ensure_ascii=True).replace("</", "<\\/")
    shell = (pfui_serve.WORKBENCH / "review.html").read_text(encoding="utf-8")
    mark = '  <script src="strings.js"></script>'
    if shell.count(mark) != 1:
        print("ERROR: the workbench page has changed shape; export cannot place its data", file=sys.stderr)
        return 1
    design_tokens.write_text_lf(out / "index.html", shell.replace(mark, "  <script>window.PFUI_BUNDLE = %s;</script>\n%s" % (data, mark)))
    count = sum(1 for path in files.rglob("*") if path.is_file())
    write_json(out / "pfui-export.json", {"schemaVersion": 1, "project": project.name, "exported": manifest["exported"], "skill": records.skill_version(), "files": count})
    packed = None
    if args.zip:
        packed = shutil.make_archive(str(out), "zip", root_dir=out.parent, base_dir=out.name)
    print("Exported %s to %s (%d project files)" % (project.name, out.as_posix(), count))
    print("  open %s in a browser; nothing can be written from it." % (out / "index.html").as_posix())
    if packed:
        print("  archive: %s" % Path(packed).as_posix())
    print("  It holds the project as it is now, comments and screenshots included. Read what it contains before sending it to anyone.")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    root = Path(args.path or default_root())
    if not root.exists():
        print("ERROR: path not found: %s" % root, file=sys.stderr)
        return 2
    report = run_check(root, args.final, args.strict, args.platform, args.medium)
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print_check(report)
    return 0 if report["passed"] else 1


def presentation_blockers(project: Path, assets: Sequence[str], covered: Sequence[str]) -> Tuple[List[str], int]:
    """What `check` finds wrong with what is about to be shown, and how many lint errors sit in other files."""
    report = run_check(project, False, False, None, None)
    stops = review_ops.stop_report(project)
    # Presenting the language is how work that ran ahead of it gets back in order.
    settled = set(stops["languageErrors"]) if stops is not None and SPEC_PAGE in assets else set()  # type: ignore[call-overload]
    blockers: List[str] = []
    brand = (records.load_config(project) or {}).get("brand")
    if SPEC_PAGE in assets and isinstance(brand, dict) and not brand.get("accent"):
        blockers.append(
            "pfui.json: the accent colour is undecided, so the language would be judged in the starter's blue. Decide it with the user "
            "(a colour of theirs, or this one on purpose), apply it with `pfui.py tokens accent` and `pfui.py tokens sync %s`, "
            "then record it: `pfui.py brand %s --accent \"...\"`" % (review_ops.shown_path(project), review_ops.shown_path(project))
        )
    for section in report["sections"]:  # type: ignore[union-attr]
        blockers.extend("%s %s: %s" % (section["kind"], section["target"], message) for message in section["errors"] if message not in settled)
    elsewhere = 0
    for item in report["lint"]["findings"]:  # type: ignore[index]
        if item["severity"] != "error":
            continue
        if item["file"] in covered:
            blockers.append("%s:%s %s: %s" % (item["file"], item["line"], item["rule"], item["message"]))
        else:
            elsewhere += 1
    return blockers, elsewhere


def cmd_stop(args: argparse.Namespace) -> int:
    project = Path(args.path)
    try:
        review_ops.record_stop(project, args.stop, args.evidence, args.chosen)
    except Refusal as refusal:
        return refused(refusal, "Not recorded; nothing was written:")
    print("recorded: %s of %s" % (args.stop, project.as_posix()))
    report = review_ops.stop_report(project)
    if report is not None:
        print("Next (%s): %s" % (report["stop"], report["next"]))
    return 0


def cmd_submit(args: argparse.Namespace) -> int:
    """Present files to the user: check them, open a review round, screenshot what it shows."""
    project = Path(args.path)
    if not project.is_dir():
        print("ERROR: not a design project folder: %s" % project, file=sys.stderr)
        return 2
    notes: List[str] = []

    def precheck(assets: Sequence[str], covered: Sequence[str]) -> List[str]:
        blockers, elsewhere = presentation_blockers(project, assets, covered)
        if elsewhere:
            notes.append("%d lint error(s) in files this round does not present; `pfui.py check %s` lists them" % (elsewhere, project.as_posix()))
        shown = ["check: %s" % message for message in blockers[:15]]
        if len(blockers) > 15:
            shown.append("check: ... and %d more (`pfui.py check %s`)" % (len(blockers) - 15, project.as_posix()))
        return shown

    try:
        result = review_ops.submit(project, args.asset, args.note, args.question or [], every=args.all, precheck=precheck)
    except Refusal as refusal:
        return refused(refusal, "Not presented; nothing was written:")
    number = int(result["round"])  # type: ignore[call-overload]
    assets: List[str] = result["assets"]  # type: ignore[assignment]
    print("round %d presented: %s" % (number, ", ".join(assets)))
    changes = result["changes"]
    if isinstance(changes, dict):
        files = changes["files"]
        parts = ["%d %s" % (len(files[key]), key) for key in ("changed", "added", "removed") if files[key]]
        print("  files since round %s: %s" % (changes["since"], ", ".join(parts) or "none changed, so the user is shown the same files again"))
    if not args.no_shots:
        since = int(changes["since"]) if isinstance(changes, dict) and changes.get("since") else None
        record, shot_changes, why = capture_round(project, number, assets, since, args.browser, not args.no_sandbox)
        if record is None:
            print("  no screenshots for this round: %s. The review workbench shows the live pages." % why)
        else:
            review_ops.attach_shots(project, number, record, shot_changes)
            print("  %d screenshot(s) in %s" % (len(record["files"]), (project / str(record["dir"])).as_posix()))  # type: ignore[arg-type]
            if shot_changes is not None:
                different = [item for item in shot_changes if item["change"] != "same"]
                print("  %d of %d differ from round %s" % (len(different), len(shot_changes), since))
    for note in notes:
        print("  note: %s" % note)
    print("Waiting on the user. They review in the workbench (`pfui.py serve`, then /__pfui/); when they answer in")
    print("conversation instead, record their words with `pfui.py approve` or `pfui.py revise`.")
    return 0


def cmd_revise(args: argparse.Namespace) -> int:
    project = Path(args.path)
    try:
        result = review_ops.request_changes(project, args.asset, args.evidence)
    except Refusal as refusal:
        return refused(refusal, "Not recorded; nothing was written:")
    print("changes requested: %s" % ", ".join(result["assets"]))  # type: ignore[arg-type]
    if result["open"]:
        print("Comments without an answer: %s. Read them with `pfui.py feedback %s`." % (", ".join(result["open"]), project.as_posix()))  # type: ignore[arg-type]
    return 0


def cmd_approve(args: argparse.Namespace) -> int:
    """Record the user's approval of one deliverable, tied to the content of the files it covers."""
    project = Path(args.path)
    try:
        result = review_ops.approve(project, args.asset, args.evidence)
    except Refusal as refusal:
        return refused(refusal, "Not approved; nothing was written:")
    files = int(result["files"])  # type: ignore[call-overload]
    print("approved %s/%s (%d file%s fingerprinted)" % (project.as_posix(), result["asset"], files, "" if files == 1 else "s"))
    if result["closed"]:
        print("closed answered comment(s): %s" % ", ".join(result["closed"]))  # type: ignore[arg-type]
    if result["surface"]:
        print("Next: commit the design on its own (`design: approve <name>`), then")
        print("      `pfui.py gate implementation-gate %s --asset %s` before any production edit." % (project.as_posix(), result["asset"]))
    else:
        print("Next: `pfui.py status %s`." % project.as_posix())
    return 0


def cmd_comment(args: argparse.Namespace) -> int:
    project = Path(args.path)
    try:
        item = review_ops.add_comment(
            project, args.text, page=args.asset, state=args.state, variant=args.variant, data=args.data,
            source="agent" if args.by == "agent" else "reviewer", severity=args.severity,
        )
    except (Refusal, records.RecordError) as problem:
        return refused(problem if isinstance(problem, Refusal) else Refusal([str(problem)], 2), "Not recorded; nothing was written:")
    print("%s recorded (%s%s)" % (item["id"], "the user's comment" if item["source"] == "reviewer" else "your finding", ", on %s" % item["page"] if item["page"] else ""))
    return 0


def comment_line(item: Dict[str, object]) -> str:
    where = [str(item["page"])] if item.get("page") else ["(the round as a whole)"]
    where.extend("%s=%s" % (key, item[key]) for key in ("state", "variant", "data", "theme", "width") if item.get(key))
    anchor = item.get("anchor")
    if isinstance(anchor, dict) and (anchor.get("label") or anchor.get("selector")):
        where.append("on %s" % " ".join(str(part) for part in ('"%s"' % anchor["label"] if anchor.get("label") else None, "(%s)" % anchor["selector"] if anchor.get("selector") else None) if part))
    who = {"reviewer": "user", "agent": "agent", "probe": "probe"}.get(str(item.get("source")), str(item.get("source")))
    return "%-4s %-9s %-5s %-2s  %s" % (item["id"], item["status"], who, item.get("severity") or "", "  ".join(where))


def cmd_feedback(args: argparse.Namespace) -> int:
    project = Path(args.path)
    try:
        log = records.load_log(project)
    except records.RecordError as exc:
        print("ERROR: %s" % exc, file=sys.stderr)
        return 2
    items = records.items_of(log) if args.all else records.items_of(log, statuses=records.ITEM_OPEN)
    latest = records.last_round(log)
    if args.json:
        print(json.dumps({"schemaVersion": 1, "project": project.as_posix(), "round": latest["n"] if latest else None, "items": items}, ensure_ascii=True, indent=2))
        return 0
    summary = records.log_summary(log)
    print("%s: %s, %d comment(s) without an answer, %d answered" % (project.as_posix(), "round %s" % summary["round"] if summary["round"] else "no round yet", summary["open"], summary["answered"]))
    for item in items:
        print(comment_line(item))
        for line in str(item["text"]).splitlines():
            print("     %s" % line)
        if item.get("reply"):
            print("     reply: %s" % item["reply"])
    if not items:
        print("Nothing open." if not args.all else "No comments yet.")
    elif not args.all:
        print("Answer each with `pfui.py resolve %s <id> --note \"what changed\"` (or --decline with the reason), then `pfui.py submit`." % project.as_posix())
    return 0


def cmd_resolve(args: argparse.Namespace) -> int:
    project = Path(args.path)
    try:
        review_ops.answer(project, args.ids, args.note, decline=args.decline)
        remaining = records.items_of(records.load_log(project), statuses=records.ITEM_OPEN, sources=("reviewer",))
    except (Refusal, records.RecordError) as problem:
        return refused(problem if isinstance(problem, Refusal) else Refusal([str(problem)], 2), "Not recorded; nothing was written:")
    print("%s %s" % (", ".join(args.ids), "declined, with the reason" if args.decline else "answered"))
    if remaining:
        print("%d comment(s) still without an answer: %s" % (len(remaining), ", ".join(str(item["id"]) for item in remaining)))
    else:
        print("Every comment has an answer. Present the revision: `pfui.py submit %s --note \"...\"`." % project.as_posix())
    return 0


def cmd_screen(args: argparse.Namespace) -> int:
    project = Path(args.path)
    config = records.load_config(project)
    if config is None:
        print("ERROR: no readable pfui.json in %s" % project.as_posix(), file=sys.stderr)
        return 2
    if args.action == "list":
        for screen in records.screens_of(project, config):
            states = ", ".join(str(state["id"]) for state in screen["states"]) or "no state views"  # type: ignore[union-attr]
            flags = "".join(text for text, on in ((" (retired)", screen["retired"]), (" (page missing)", not screen["exists"]), (" (not listed in pfui.json)", not screen["declared"])) if on)
            print("%-22s %-26s %s%s%s" % (screen["id"], screen["page"], states, flags, "  \"%s\"" % screen["title"] if screen.get("title") else ""))
        for flow in records.flows_of(config):
            print("flow %-17s %s" % (flow["id"], " -> ".join("%s%s" % (step["screen"], ":%s" % step["state"] if step["state"] else "") for step in flow["steps"])))  # type: ignore[union-attr]
        return 0
    if not args.id:
        print("ERROR: name the screen: `pfui.py screen add %s <id> --title \"...\"`" % project.as_posix(), file=sys.stderr)
        return 2
    try:
        result = review_ops.add_screen(project, args.id, args.title, args.page, args.source)
    except Refusal as refusal:
        return refused(refusal, "Not added; nothing was written:")
    print("added screen %s (%s)" % (result["id"], (project / str(result["page"])).as_posix()))
    if result["created"]:
        print("It is a copy of %s: keep the shell, rebuild the content, and link to it from the navigation of every screen." % result["copiedFrom"])
    print("Flows through the screens are listed in pfui.json (`flows`); `pfui.py check %s` verifies them." % project.as_posix())
    return 0


RIGOR_MEANS = {
    "sketch": "a look to react to; no stops, no review rounds, no approval",
    "standard": "the stops, review rounds and fingerprinted approval",
    "strict": "standard, plus ui-contract.json, the content inventory and the implementation gate before production code",
}


def cmd_rigor(args: argparse.Namespace) -> int:
    project = Path(args.path)
    if args.level is None:
        config = records.load_config(project)
        if config is None:
            print("ERROR: no readable pfui.json in %s" % project.as_posix(), file=sys.stderr)
            return 2
        current = records.rigor_of(project, config)
        print("%s: %s" % (project.as_posix(), current))
        for level in records.RIGORS:
            print("  %s %-9s %s" % ("*" if level == current else " ", level, RIGOR_MEANS[level]))
        return 0
    try:
        result = review_ops.set_rigor(project, args.level, args.profile)
    except Refusal as refusal:
        return refused(refusal, "Not changed; nothing was written:")
    if result["from"] == result["to"] and not result["written"]:
        print("%s is already %s" % (project.as_posix(), result["to"]))
        return 0
    print("%s: %s -> %s (%s)" % (project.as_posix(), result["from"], result["to"], RIGOR_MEANS[str(result["to"])]))
    for name in result["written"]:  # type: ignore[union-attr]
        print("created  %s" % (project / str(name)).as_posix())
    return 0


def cmd_brand(args: argparse.Namespace) -> int:
    project = Path(args.path)
    config = records.load_config(project)
    if config is None:
        print("ERROR: no readable pfui.json in %s" % project.as_posix(), file=sys.stderr)
        return 2
    brand = {"accent": None, "voice": None}
    if isinstance(config.get("brand"), dict):
        brand.update(config["brand"])  # type: ignore[arg-type]
    given = {key: value.strip() for key, value in (("accent", args.accent), ("voice", args.voice)) if value is not None}
    if any(not value for value in given.values()):
        print("ERROR: say what was decided, in a few words", file=sys.stderr)
        return 2
    if given:
        brand.update(given)
        config["brand"] = brand
        records.write_json(project / records.CONFIG_NAME, config)
    if args.json:
        print(json.dumps({"project": project.as_posix(), "brand": brand}, ensure_ascii=True, indent=2))
        return 0
    print("%s" % project.as_posix())
    print("  accent  %s" % (brand["accent"] or "undecided: the colour that marks the main action and the product. `pfui.py tokens accent --hue <0-360>` applies one."))
    print("  voice   %s" % (brand["voice"] or "undecided: how the product speaks (for example: plain and brief; warm; formal)."))
    if not given and not (brand["accent"] and brand["voice"]):
        print("Ask the user, then record their answer: `pfui.py brand %s --accent \"...\" --voice \"...\"`" % project.as_posix())
    return 0


# Either/or questions that anyone can answer by looking; each answer closes one axis of the direction.
CALIBRATION: List[Tuple[str, str, Tuple[Tuple[str, str], Tuple[str, str]]]] = [
    ("density", "How much on one screen?", (("airy", "Fewer things with room around them; scroll for the rest"), ("dense", "More at once, tighter; less scrolling"))),
    ("emphasis", "How loudly should the important thing stand out?", (("quiet", "Calm and even; the eye finds it by position"), ("bold", "Big and strong; it is the first thing seen"))),
    ("shape", "Which edges?", (("sharp", "Square corners and thin lines"), ("soft", "Rounded corners and softer edges"))),
    ("colour", "How much colour?", (("neutral", "Mostly gray; colour only where it means something"), ("coloured", "Colour is part of the look"))),
    ("motion", "Should things move?", (("still", "Changes happen at once"), ("lively", "Things move to show where they went"))),
    ("type", "Which lettering?", (("plain", "A plain typeface that stays out of the way"), ("characterful", "A typeface with a voice of its own"))),
]


def taste_path(project: Path) -> Path:
    """designs/taste.md: one record for every project beside it."""
    return project.resolve().parent / "taste.md"


def record_taste(project: Path, name: str, rows: Sequence[Tuple[str, str, str]], words: str) -> Path:
    path = taste_path(project)
    if not path.is_file():
        design_tokens.write_text_lf(path, (SKILL_ROOT / "assets" / "taste.template.md").read_text(encoding="utf-8"))
    lines = path.read_text(encoding="utf-8").splitlines()
    at = next((index for index, line in enumerate(lines) if line.replace(" ", "").startswith("|---")), None)
    clean = lambda text: text.replace("|", "/").replace("\n", " ").strip()  # noqa: E731 - one use, in a table cell
    new = ["| %s | %s, taste questions | %s | %s | %s |" % (dt.date.today().isoformat(), clean(name), clean(chosen), clean(other), clean(words)) for _axis, chosen, other in rows]
    if at is None:
        lines.extend(["", "| Date | Product and screen | Chosen | Rejected | Reason, as they said it |", "|---|---|---|---|---|"] + new)
    else:
        lines[at + 1:at + 1] = new
    design_tokens.write_text_lf(path, "\n".join(lines) + "\n")
    return path


def cmd_calibrate(args: argparse.Namespace) -> int:
    project = Path(args.path)
    config = records.load_config(project)
    if config is None:
        print("ERROR: no readable pfui.json in %s" % project.as_posix(), file=sys.stderr)
        return 2
    answers = dict(config.get("calibration") or {}) if isinstance(config.get("calibration"), dict) else {}
    axes = {axis: options for axis, _question, options in CALIBRATION}
    rows: List[Tuple[str, str, str]] = []
    for item in args.answer or []:
        axis, _, value = item.partition("=")
        value = value.strip()
        if axis not in axes or not value:
            print("ERROR: --answer takes <axis>=<choice>; the axes are %s" % ", ".join(axes), file=sys.stderr)
            return 2
        names = [name for name, _meaning in axes[axis]]
        if value not in names and not value.startswith("other:"):
            print("ERROR: %s is answered with %s, or `other: <their words>`" % (axis, " or ".join(names)), file=sys.stderr)
            return 2
        answers[axis] = value
        labels = dict(axes[axis])
        rows.append((axis, "%s: %s" % (axis, labels.get(value, value)), "; ".join(meaning for name, meaning in axes[axis] if name != value) if value in names else "both options offered"))
    if rows:
        config["calibration"] = answers
        records.write_json(project / records.CONFIG_NAME, config)
        taste = record_taste(project, records.display_name(project, config), rows, args.words or "Chose it from the two options shown")
    if args.json:
        print(json.dumps({
            "project": project.as_posix(),
            "questions": [{"axis": axis, "question": question, "options": [{"id": name, "means": meaning} for name, meaning in options], "answer": answers.get(axis)} for axis, question, options in CALIBRATION],
        }, ensure_ascii=True, indent=2))
        return 0
    for axis, question, options in CALIBRATION:
        print("%-9s %s%s" % (axis, question, "   -> %s" % answers[axis] if axis in answers else ""))
        for name, meaning in options:
            print("            %s %-13s %s" % ("*" if answers.get(axis) == name else " ", name, meaning))
    left = [axis for axis in axes if axis not in answers]
    if rows:
        print("Recorded in %s and %s." % ((project / records.CONFIG_NAME).as_posix(), Path(os.path.relpath(taste)).as_posix()))
    if left:
        print("Still open: %s. Ask in the user's language, both options in plain words, and record each: `pfui.py calibrate %s --answer %s=<choice>`" % (", ".join(left), project.as_posix(), left[0]))
    else:
        print("Every question is answered. The directions differ on the bet, inside these answers.")
    return 0


def tokens_sync(argv: Sequence[str]) -> int:
    """`pfui.py tokens sync`: bring a project's copy of the system styles up to date with their source."""
    parser = argparse.ArgumentParser(prog="pfui.py tokens sync", description="Copy changed system styles into a project's styles/ folder and say which approvals that touches.")
    parser.add_argument("path", help="Design project folder, e.g. designs/orders")
    parser.add_argument("--from", dest="source", help="Design system folder (default designs/system, else the starter)")
    parser.add_argument("--dry-run", action="store_true", help="Say what differs and write nothing")
    args = parser.parse_args(list(argv))
    project = Path(args.path)
    config = records.load_config(project)
    if config is None or not (project / "styles").is_dir():
        print("ERROR: %s is not a prototype with its own styles/ folder" % project.as_posix(), file=sys.stderr)
        return 2
    origin = system_source(args.source)
    differing: List[Tuple[Path, Path, str]] = []
    for filename in SHARED_STYLES:
        source = origin / filename
        if not source.is_file() and filename in OPTIONAL_STYLES:
            source = STARTER / "system" / filename
        if not source.is_file():
            print("ERROR: design system file missing: %s" % source, file=sys.stderr)
            return 1
        target = project / "styles" / filename
        wanted = source.read_text(encoding="utf-8").replace("\r\n", "\n")
        current = target.read_text(encoding="utf-8").replace("\r\n", "\n") if target.is_file() else None
        if current != wanted:
            differing.append((source, target, wanted))
    if not differing:
        print("%s/styles is current with %s" % (project.as_posix(), origin.as_posix()))
        return 0
    for source, target, _text in differing:
        print("%s  %s  <- %s" % ("would update" if args.dry_run else "updated", target.as_posix(), source.as_posix()))
    if args.dry_run:
        return 0
    for _source, target, text in differing:
        design_tokens.write_text_lf(target, text)
    system = dict(config.get("system") or {}) if isinstance(config.get("system"), dict) else {}
    label = origin.resolve().as_posix()
    try:
        label = origin.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        if origin.resolve() == (STARTER / "system").resolve():
            label = "prototype-first-ui starter %s" % skill_version()
    system.update({"source": label, "copiedOn": dt.date.today().isoformat(), "files": ["styles/%s" % name for name in SHARED_STYLES]})
    config["system"] = system
    records.write_json(project / records.CONFIG_NAME, config)
    status = review_ops.project_status(project, project.resolve().parent)
    stale = [str(asset["path"]) for asset in status.get("assets", []) if asset.get("status") == "approved" and asset.get("approval") not in (None, "current")]  # type: ignore[union-attr]
    if stale:
        print("These were approved with the old styles and are no longer what was approved: %s. Look at them, then present them again with `pfui.py submit`." % ", ".join(stale))
    print("Rendered pages changed: look at `pfui.py shots %s` before anything else." % project.as_posix())
    return 0


def cmd_migrate(args: argparse.Namespace) -> int:
    root = Path(args.path or default_root())
    if not root.exists():
        print("ERROR: path not found: %s" % root, file=sys.stderr)
        return 2
    projects = records.find_projects(root)
    if not projects:
        print("No design projects under %s." % root.as_posix())
        return 0
    for project in projects:
        shown = review_ops.shown_path(project)
        try:
            lines = review_ops.migrate_project(project, args.dry_run)
        except records.RecordError as exc:
            print("%s: %s" % (shown, exc), file=sys.stderr)
            continue
        if not lines:
            print("%s: current" % shown)
            continue
        print("%s:%s" % (shown, " (dry run, nothing written)" if args.dry_run else ""))
        for line in lines:
            print("  %s" % line)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    report = doctor_report(Path(args.path or "."))
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print_doctor(report)
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    root = Path(args.path or default_root())
    if not root.exists():
        print("ERROR: path not found: %s" % root, file=sys.stderr)
        return 2
    report = status_report(root)
    if args.json:
        print(json.dumps(report, ensure_ascii=True, indent=2))
    else:
        print_status(report)
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="pfui.py", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--version", action="version", version="prototype-first-ui %s" % skill_version())
    sub = parser.add_subparsers(dest="command", required=True)

    doctor = sub.add_parser("doctor", help="Report environment and project capabilities")
    doctor.add_argument("path", nargs="?", help="Project root (default .)")
    doctor.add_argument("--json", action="store_true")
    doctor.set_defaults(func=cmd_doctor)

    status = sub.add_parser("status", help="List design deliverables and next steps")
    status.add_argument("path", nargs="?", help="Root to scan (default designs/ or .)")
    status.add_argument("--json", action="store_true")
    status.set_defaults(func=cmd_status)

    init = sub.add_parser("init", help="Scaffold a deliverable")
    init.add_argument("kind", choices=KINDS)
    init.add_argument("--name", help="Real product or brand name; it appears in titles and brand areas (never a task label)")
    init.add_argument("--slug", help="Folder/id slug (default from --name)")
    init.add_argument("--dest", help="Target folder (default designs/<slug>)")
    init.add_argument("--platform", choices=design_lint.PLATFORMS, default="web", help="Target platform: control sizes, touch targets, shell layout and lint thresholds")
    init.add_argument("--lang", default="en", help="BCP 47 language tag for <html lang>")
    init.add_argument("--system", help="Design system folder to copy styles from (default designs/system, else the starter)")
    init.add_argument("--rigor", choices=records.RIGORS, help="sketch: a look to react to. standard (default): stops, review rounds and approval. strict: also ui-contract.json and the implementation gate")
    init.add_argument("--product", action="store_true", help="Same as --rigor strict (the spelling before 6.0)")
    init.add_argument("--profile", choices=PROFILES, help="Content profile for --rigor strict (default: operational-strict for app, marketing-approved for site)")
    init.add_argument("--change", action="store_true", help="A change to an aligned product: skip the brief, direction and language stops of a new product or redesign")
    init.add_argument("--force", action="store_true", help="Allow a non-empty folder; existing files are never overwritten")
    init.set_defaults(func=cmd_init)

    serve = sub.add_parser("serve", help="Preview on 127.0.0.1 with the review workbench")
    serve.add_argument("path", nargs="?", help="Folder to serve (default designs/ or .)")
    serve.add_argument("--port", type=int, default=8765)
    serve.add_argument("--open", action="store_true", help="Open the review workbench in the default browser")
    serve.add_argument("--read-only", action="store_true", help="Show everything, accept no comment or decision")
    serve.add_argument("--verbose", action="store_true")
    serve.set_defaults(func=cmd_serve)

    shots = sub.add_parser("shots", help="Screenshot every state at each size, theme and data set, with contact sheets; needs Chrome or Edge")
    shots.add_argument("path", help="Design project folder, e.g. designs/orders")
    shots.add_argument("--page", default="index.html", help="Page to capture, relative to the folder (default index.html)")
    shots.add_argument("--production", action="store_true", help="Capture the running product from the contract's production.run instead of the prototype")
    shots.add_argument("--surface", help="Contract surface id, when the project has several")
    shots.add_argument("--allow-remote", action="store_true", help="Accept a run.baseUrl that is not on this machine")
    shots.add_argument("--out", help="Folder for the PNGs, shots.json and sheets (default <path>/screenshots/prototype, or /production)")
    shots.add_argument("--sizes", default="390x844,1280x800", help="Viewports as WIDTHxHEIGHT (default 390x844,1280x800)")
    shots.add_argument("--states", help="Comma-separated states (default: all)")
    shots.add_argument("--variants", help="Comma-separated variants (default: all)")
    shots.add_argument("--data", help="Comma-separated data sets (default: all the page declares)")
    shots.add_argument("--themes", help="Comma-separated themes, light and/or dark (default: the page's own)")
    shots.add_argument("--sheet-scale", type=float, default=0.3, help="Size of each screenshot on a contact sheet (default 0.3)")
    shots.add_argument("--no-sheet", action="store_true", help="Skip the contact sheets")
    shots.add_argument("--jobs", type=int, default=4, help="Screenshots taken at once (default 4)")
    shots.add_argument("--browser", help="Path to a Chrome or Edge binary (default: the one doctor finds)")
    shots.add_argument("--no-sandbox", action="store_true", help="Run the browser without its sandbox, for containers and root")
    shots.add_argument("--json", action="store_true")
    shots.set_defaults(func=cmd_shots)

    compare = sub.add_parser("compare", help="Pair prototype and production screenshots by file name and measure how much differs")
    compare.add_argument("prototype", help="Folder of prototype screenshots (PNG)")
    compare.add_argument("production", help="Folder of production screenshots with the same file names")
    compare.add_argument("--out", default="compare.html", help="Side-by-side page to write (default compare.html)")
    compare.add_argument("--tolerance", type=int, default=16, help="Per-channel difference, of 255, below which two pixels count as equal (default 16)")
    compare.add_argument("--no-pixels", action="store_true", help="Only pair the files; skip the pixel measurement")
    compare.add_argument("--fail-over", type=float, metavar="PERCENT", help="Exit 1 when a pair differs by more than this share of its pixels, or has no partner or no measurement")
    compare.add_argument("--json", action="store_true")
    compare.set_defaults(func=cmd_compare)

    probe = sub.add_parser("probe", help="Open every state in a headless browser and measure it: sideways scroll, cut-off text, small targets, broken images, missing files, script errors")
    probe.add_argument("path", help="Design project folder, e.g. designs/orders")
    probe.add_argument("--page", action="append", help="Page to open, relative to the folder; repeat for several (default: every page)")
    probe.add_argument("--sizes", default="390x844,1280x800", help="Viewports as WIDTHxHEIGHT (default 390x844,1280x800)")
    probe.add_argument("--states", help="Comma-separated states of the one --page (default: all)")
    probe.add_argument("--variants", help="Comma-separated variants of the one --page (default: all)")
    probe.add_argument("--data", help="Comma-separated data sets of the one --page (default: all it declares)")
    probe.add_argument("--themes", help="Comma-separated themes, light and/or dark (default: the page's own)")
    probe.add_argument("--target", type=int, default=24, help="Smallest side of a control, in CSS pixels (default 24; 44 for touch-first products)")
    probe.add_argument("--record", action="store_true", help="Keep new findings in review-log.json, where the workbench pins them to the page")
    probe.add_argument("--browser", help="Path to a Chrome or Edge binary (default: the one doctor finds)")
    probe.add_argument("--no-sandbox", action="store_true", help="Run the browser without its sandbox, for containers and root")
    probe.add_argument("--json", action="store_true")
    probe.set_defaults(func=cmd_probe)

    verify = sub.add_parser("verify", help="check and probe as one exit code, for a pipeline or a last look before presenting")
    verify.add_argument("path", help="Design project folder, e.g. designs/orders, or a folder of them, e.g. designs")
    verify.add_argument("--final", action="store_true", help="Run check as a final sign-off")
    verify.add_argument("--strict", action="store_true", help="Warnings fail check, and every probe finding fails, not only the serious ones")
    verify.add_argument("--no-probe", action="store_true", help="Static checks only, where no browser exists")
    verify.add_argument("--sizes", default="390x844,1280x800", help="Viewports as WIDTHxHEIGHT (default 390x844,1280x800)")
    verify.add_argument("--target", type=int, default=24, help="Smallest side of a control, in CSS pixels (default 24)")
    verify.add_argument("--browser", help="Path to a Chrome or Edge binary")
    verify.add_argument("--no-sandbox", action="store_true", help="Run the browser without its sandbox, for containers and root")
    verify.add_argument("--json", action="store_true")
    verify.set_defaults(func=cmd_verify)

    export = sub.add_parser("export", help="Write a folder that opens the review without a server, read-only, to send or archive")
    export.add_argument("path", help="Design project folder, e.g. designs/orders")
    export.add_argument("--out", help="Folder to write (default <path>/exports/review); an earlier export there is replaced")
    export.add_argument("--no-shots", action="store_true", help="Leave the screenshots out")
    export.add_argument("--zip", action="store_true", help="Also write <out>.zip")
    export.set_defaults(func=cmd_export)

    check = sub.add_parser("check", help="Run all applicable static checks")
    check.add_argument("path", nargs="?", help="Root to check (default designs/ or .)")
    check.add_argument("--final", action="store_true", help="Sign-off mode: approved-phase contracts, rendered content inventory")
    check.add_argument("--strict", action="store_true", help="Treat warnings as errors")
    check.add_argument("--platform", choices=design_lint.PLATFORMS)
    check.add_argument("--medium", choices=design_lint.MEDIA)
    check.add_argument("--json", action="store_true")
    check.set_defaults(func=cmd_check)

    project_help = "Design project folder, e.g. designs/orders"

    stop = sub.add_parser("stop", help="Record the user's words at a stop: the brief confirmed, or a direction chosen")
    stop.add_argument("path", help=project_help)
    stop.add_argument("stop", choices=["brief", "direction"])
    stop.add_argument("--evidence", help="The user's own words, or a reference to them")
    stop.add_argument("--chosen", help="For direction: the name of the direction they chose")
    stop.set_defaults(func=cmd_stop)

    submit = sub.add_parser("submit", help="Present files to the user as a review round: check, record what is shown, screenshot it")
    submit.add_argument("path", help=project_help)
    submit.add_argument("--asset", action="append", help="Reviewed file to present, relative to the project; repeat for several (default: the one file with something new)")
    submit.add_argument("--all", action="store_true", help="Present every file that has something new")
    submit.add_argument("--note", help="What you built or changed and what the user should look at, in their language")
    submit.add_argument("--question", action="append", help="A decision only the user can make; repeat for several")
    submit.add_argument("--no-shots", action="store_true", help="Do not screenshot the round")
    submit.add_argument("--browser", help="Path to a Chrome or Edge binary (default: the one doctor finds)")
    submit.add_argument("--no-sandbox", action="store_true", help="Run the browser without its sandbox, for containers and root")
    submit.set_defaults(func=cmd_submit)

    revise = sub.add_parser("revise", help="Record that the user asked for changes to what was presented")
    revise.add_argument("path", help=project_help)
    revise.add_argument("--asset", action="append", help="Reviewed file (default: every file waiting for review)")
    revise.add_argument("--evidence", help="The user's own words; they are kept as a comment to answer")
    revise.set_defaults(func=cmd_revise)

    approve = sub.add_parser("approve", help="Record the user's approval of one deliverable and fingerprint the files it covers")
    approve.add_argument("path", help=project_help)
    approve.add_argument("--asset", help="Reviewed file, relative to the project (default: the one file waiting for review)")
    approve.add_argument("--evidence", help="The user's own words approving this exact deliverable, or a reference to them. Never praise, and never your own judgement")
    approve.set_defaults(func=cmd_approve)

    comment = sub.add_parser("comment", help="Record a comment the user made in conversation, or a finding of your own")
    comment.add_argument("path", help=project_help)
    comment.add_argument("--text", required=True, help="The comment, in the words it was given")
    comment.add_argument("--asset", help="Reviewed file it is about (default: the round as a whole)")
    comment.add_argument("--state", help="State it was seen in")
    comment.add_argument("--variant", help="Variant it was seen in")
    comment.add_argument("--data", help="Data set it was seen with")
    comment.add_argument("--by", choices=["user", "agent"], default="user", help="Whose it is (default user)")
    comment.add_argument("--severity", choices=review_ops.SEVERITIES, help="For a finding: p0 blocks, p3 is polish")
    comment.set_defaults(func=cmd_comment)

    feedback = sub.add_parser("feedback", help="List comments that still need an answer")
    feedback.add_argument("path", help=project_help)
    feedback.add_argument("--all", action="store_true", help="Include answered and closed comments")
    feedback.add_argument("--json", action="store_true")
    feedback.set_defaults(func=cmd_feedback)

    resolve = sub.add_parser("resolve", help="Answer comments: what changed, or why nothing did")
    resolve.add_argument("path", help=project_help)
    resolve.add_argument("ids", nargs="+", help="Comment ids, e.g. c3 c4")
    resolve.add_argument("--note", help="What you changed for it, or with --decline why you did not")
    resolve.add_argument("--decline", action="store_true", help="Nothing changed; the note says why")
    resolve.set_defaults(func=cmd_resolve)

    screen = sub.add_parser("screen", help="Add a screen to a project, or list its screens and flows")
    screen.add_argument("action", choices=["add", "list"])
    screen.add_argument("path", help=project_help)
    screen.add_argument("id", nargs="?", help="Screen id, lowercase with hyphens, e.g. order-detail")
    screen.add_argument("--title", help="The screen's name as people read it")
    screen.add_argument("--page", help="Its HTML file (default <id>.html); an existing page is registered as it is")
    screen.add_argument("--from", dest="source", help="Page to copy when the new one does not exist (default: the first screen)")
    screen.set_defaults(func=cmd_screen)

    rigor = sub.add_parser("rigor", help="Show or raise how carefully a project is run: sketch, standard, strict")
    rigor.add_argument("path", help=project_help)
    rigor.add_argument("level", nargs="?", choices=records.RIGORS)
    rigor.add_argument("--profile", choices=PROFILES, help="Content profile when raising to strict")
    rigor.set_defaults(func=cmd_rigor)

    brand = sub.add_parser("brand", help="Show or record the brand decisions the starter cannot make: accent colour and voice")
    brand.add_argument("path", help=project_help)
    brand.add_argument("--accent", help="What was decided about the accent colour, and by whom")
    brand.add_argument("--voice", help="How the product speaks, in a few words")
    brand.add_argument("--json", action="store_true")
    brand.set_defaults(func=cmd_brand)

    calibrate = sub.add_parser("calibrate", help="Six either/or taste questions for the user, and where their answers are kept")
    calibrate.add_argument("path", help=project_help)
    calibrate.add_argument("--answer", action="append", metavar="AXIS=CHOICE", help="Record one answer; repeat for several")
    calibrate.add_argument("--words", help="What the user said, when they gave a reason")
    calibrate.add_argument("--json", action="store_true")
    calibrate.set_defaults(func=cmd_calibrate)

    migrate = sub.add_parser("migrate", help="Bring the records of projects made before 6.0 to the current ones")
    migrate.add_argument("path", nargs="?", help="Root to scan (default designs/ or .)")
    migrate.add_argument("--dry-run", action="store_true", help="Say what would change and write nothing")
    migrate.set_defaults(func=cmd_migrate)

    for name, module in PASSTHROUGH.items():
        sub.add_parser(name, help="Pass-through to %s.py" % module, add_help=False)
    return parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    safe_output()
    arguments = list(sys.argv[1:] if argv is None else argv)
    if arguments and arguments[0] in PASSTHROUGH:
        module = __import__(PASSTHROUGH[arguments[0]])
        # bootstrap.py has the one command, so `pfui.py scaffold ...` names it for the caller.
        return int(module.main((["scaffold"] if arguments[0] == "scaffold" else []) + arguments[1:]))
    args = build_parser().parse_args(arguments)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
