#!/usr/bin/env python3
"""End-to-end self-tests for the prototype-first-ui Skill package."""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import traceback
from typing import Callable, Dict, List, Optional, Sequence, Tuple
import zipfile

SKILL = Path(__file__).resolve().parent.parent
SCRIPTS = SKILL / "scripts"
PYTHON = sys.executable
BASE_ENV = dict(
    os.environ,
    PYTHONDONTWRITEBYTECODE="1",
    GIT_TERMINAL_PROMPT="0",
    GIT_CONFIG_COUNT="2",
    GIT_CONFIG_KEY_0="commit.gpgsign",
    GIT_CONFIG_VALUE_0="false",
    GIT_CONFIG_KEY_1="tag.gpgsign",
    GIT_CONFIG_VALUE_1="false",
)


class CommandError(AssertionError):
    pass


def run(
    command: Sequence[str],
    *,
    cwd: Optional[Path] = None,
    expect: int = 0,
    env: Optional[Dict[str, str]] = None,
) -> subprocess.CompletedProcess[str]:
    merged = dict(BASE_ENV)
    if env:
        merged.update(env)
    if os.environ.get("PUI_TEST_TRACE") == "1":
        print("TRACE RUN: %s" % " ".join(str(value) for value in command), flush=True)
    result = subprocess.run(
        list(command),
        cwd=str(cwd) if cwd else None,
        env=merged,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=45,
    )
    if result.returncode != expect:
        raise CommandError(
            "Command returned %d, expected %d:\n%s\n--- stdout ---\n%s\n--- stderr ---\n%s"
            % (result.returncode, expect, " ".join(command), result.stdout, result.stderr)
        )
    return result


def run_fail(command: Sequence[str], *, cwd: Optional[Path] = None) -> subprocess.CompletedProcess[str]:
    if os.environ.get("PUI_TEST_TRACE") == "1":
        print("TRACE RUN-FAIL: %s" % " ".join(str(value) for value in command), flush=True)
    result = subprocess.run(
        list(command),
        cwd=str(cwd) if cwd else None,
        env=BASE_ENV,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        check=False,
        timeout=45,
    )
    if result.returncode == 0:
        raise CommandError("Command unexpectedly succeeded: %s" % " ".join(command))
    return result


def git(repo: Path, *args: str, expect: int = 0) -> subprocess.CompletedProcess[str]:
    return run(["git", "-C", str(repo), *args], expect=expect)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def write_json(path: Path, value: object) -> None:
    write(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def assert_true(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def init_repo(repo: Path) -> None:
    repo.mkdir(parents=True)
    run(["git", "init", "-b", "master", str(repo)])
    git(repo, "config", "user.name", "Prototype Test")
    git(repo, "config", "user.email", "prototype@example.invalid")


def valid_inventory(method: str = "rendered-dom") -> Dict[str, object]:
    return {
        "schemaVersion": 1,
        "profile": "operational-strict",
        "capture": {
            "method": method,
            "sources": ["dom-content.json"],
            "capturedAt": "2026-08-29T00:00:00Z",
            "surfaces": [{"source": "dom-content.json", "url": "http://127.0.0.1/"}],
            "limitations": [],
        },
        "briefSources": [],
        "approvedCopySources": [],
        "items": [
            {
                "id": "content-upload",
                "text": "Upload",
                "channels": ["text", "aria-label"],
                "locations": ["button#upload"],
                "visibility": ["visible"],
                "captures": ["dom-content.json"],
                "purpose": "user-action",
                "origin": "production-behavior",
                "decision": "allow",
                "evidence": {"source": "src/actions.ts", "reference": "upload action"},
                "flags": [],
                "notes": None,
            }
        ],
    }


def test_content_audit() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-content-") as raw:
        root = Path(raw)
        capture = {
            "schemaVersion": 1,
            "generator": "prototype-first-ui/collect_dom_content.js",
            "capturedAt": "2026-08-29T00:00:00Z",
            "page": {
                "url": "http://127.0.0.1:8000/",
                "title": "Objects",
                "language": "en",
                "viewport": {"width": 1280, "height": 800, "devicePixelRatio": 1},
            },
            "items": [
                {"text": "Upload", "channel": "text", "location": "button#upload", "visibility": "visible"},
                {"text": "Upload", "channel": "aria-label", "location": "button#upload", "visibility": "visible"},
                {"text": "No objects", "channel": "text", "location": "main", "visibility": "visible"},
                {
                    "text": "Built for independent developers",
                    "channel": "text",
                    "location": "header p",
                    "visibility": "visible",
                },
                {
                    "text": "object-browser",
                    "channel": "data-*",
                    "location": "main[data-screen-id]",
                    "visibility": "visible",
                },
            ],
            "limitations": ["Only the current state is captured."],
        }
        capture_path = root / "capture.json"
        brief_path = root / "brief.txt"
        inventory_path = root / "content-inventory.json"
        write_json(capture_path, capture)
        write(brief_path, "Design a private object browser built for independent developers.")

        run(
            [
                PYTHON,
                str(SCRIPTS / "content_audit.py"),
                "seed",
                "--capture",
                str(capture_path),
                "--profile",
                "operational-strict",
                "--brief-file",
                str(brief_path),
                "--output",
                str(inventory_path),
            ]
        )
        inventory = json.loads(inventory_path.read_text(encoding="utf-8"))
        assert_true(len(inventory["items"]) == 4, "Duplicate visible/ARIA strings should be grouped")
        by_text = {item["text"]: item for item in inventory["items"]}
        assert_true("brief-overlap" in by_text["Built for independent developers"]["flags"], "Brief leak was not flagged")
        assert_true("promotional-language" in by_text["Built for independent developers"]["flags"], "Promotional copy was not flagged")

        classifications = {
            "Upload": ("user-action", "production-behavior", {"source": "src/actions.ts", "reference": "upload"}),
            "No objects": ("empty-state", "production-behavior", {"source": "src/state.ts", "reference": "empty"}),
            "object-browser": ("machine-identifier", "production-domain", None),
            "Built for independent developers": ("approved-product-copy", "task-brief", None),
        }
        for item in inventory["items"]:
            purpose, origin, evidence = classifications[item["text"]]
            item.update({"purpose": purpose, "origin": origin, "decision": "allow", "evidence": evidence})
        write_json(inventory_path, inventory)
        failed = run_fail([PYTHON, str(SCRIPTS / "content_audit.py"), "check", "--inventory", str(inventory_path)])
        assert_true("prohibited origin" in failed.stderr or "not allowed" in failed.stderr, "Bad copy should fail content check")

        inventory["items"] = [item for item in inventory["items"] if item["text"] != "Built for independent developers"]
        write_json(inventory_path, inventory)
        run([PYTHON, str(SCRIPTS / "content_audit.py"), "check", "--inventory", str(inventory_path)])

        upload_item = next(item for item in inventory["items"] if item["text"] == "Upload")
        upload_item["origin"] = "unknown"
        write_json(inventory_path, inventory)
        unknown = run_fail([PYTHON, str(SCRIPTS / "content_audit.py"), "check", "--inventory", str(inventory_path)])
        assert_true("origin is unknown" in unknown.stderr, "Unknown origin should block final content sign-off")
        upload_item["origin"] = "production-behavior"
        write_json(inventory_path, inventory)
        run([PYTHON, str(SCRIPTS / "content_audit.py"), "check", "--inventory", str(inventory_path)])

        source = root / "source"
        write(source / "index.html", '<main data-screen-id="object-browser"><button aria-label="Upload">Upload</button></main>')
        static_capture = root / "static.json"
        static_inventory = root / "static-inventory.json"
        run([PYTHON, str(SCRIPTS / "content_audit.py"), "static-scan", "--root", str(source), "--output", str(static_capture)])
        run(
            [
                PYTHON,
                str(SCRIPTS / "content_audit.py"),
                "seed",
                "--capture",
                str(static_capture),
                "--profile",
                "operational-strict",
                "--output",
                str(static_inventory),
            ]
        )
        static_data = json.loads(static_inventory.read_text(encoding="utf-8"))
        for item in static_data["items"]:
            if item["text"] == "object-browser":
                item.update({"purpose": "machine-identifier", "origin": "production-domain", "decision": "allow"})
            else:
                item.update({"purpose": "user-action", "origin": "production-behavior", "decision": "allow"})
        write_json(static_inventory, static_data)
        run_fail([PYTHON, str(SCRIPTS / "content_audit.py"), "check", "--inventory", str(static_inventory)])
        run(
            [
                PYTHON,
                str(SCRIPTS / "content_audit.py"),
                "check",
                "--inventory",
                str(static_inventory),
                "--allow-static",
            ]
        )
    return "Rendered inventory grouping, leak flags, strict rejection, and provisional static fallback passed."


def test_scaffold() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-scaffold-") as raw:
        repo = Path(raw) / "repo"
        repo.mkdir()
        write(repo / "README.md", "existing readme\n")
        command = [
            PYTHON,
            str(SCRIPTS / "bootstrap.py"),
            "scaffold",
            "--repo",
            str(repo),
            "--project-name",
            "Harbor Console",
            "--project-slug",
            "harbor-console",
        ]
        run(command)
        agents = (repo / "AGENTS.md").read_text(encoding="utf-8")
        constraints = (repo / "docs" / "product" / "constraints.md").read_text(encoding="utf-8")
        assert_true("Harbor Console" in agents and "{{PROJECT_NAME}}" not in agents, "AGENTS.md template was not rendered")
        assert_true("operational-strict" in constraints, "Default content profile missing from constraints")
        assert_true((repo / "README.md").read_text(encoding="utf-8") == "existing readme\n", "Scaffold overwrote an existing file")
        assert_true(not (repo / ".git").exists(), "Scaffold must not touch Git")
        write(repo / "AGENTS.md", "edited by the project\n")
        run(command)
        assert_true((repo / "AGENTS.md").read_text(encoding="utf-8") == "edited by the project\n", "Second scaffold run overwrote project edits")
        run([*command, "--force"])
        assert_true("Harbor Console" in (repo / "AGENTS.md").read_text(encoding="utf-8"), "--force did not rewrite the template")
        for removed in ("snapshot", "init", "verify-snapshot"):
            run_fail([PYTHON, str(SCRIPTS / "bootstrap.py"), removed, "--repo", str(repo)])
    return "Template rendering, keep-existing default, --force, no Git side effects and absence of history-reset commands passed."


def make_workflow_repo(root: Path) -> tuple[Path, str]:
    repo = root / "workflow-repo"
    init_repo(repo)
    write(repo / "AGENTS.md", "# Agent rules\n")
    write(repo / "docs" / "product" / "constraints.md", "# Constraints\n")
    write(repo / "src" / "app.ts", "export const existing = true;\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-m", "chore: baseline")

    project = repo / "designs" / "app"
    write(project / "index.html", '<link rel="stylesheet" href="styles.css"><button data-component-id="upload">Upload</button>\n')
    write(project / "styles.css", "button { color: black; }\n")
    (project / "image.bin").write_bytes(b"\x00\xff\x01")
    write_json(
        project / "design-review.json",
        {
            "schemaVersion": 1,
            "assets": [{"path": "index.html", "status": "approved", "approvalEvidence": "Test user approved this exact preview."}],
        },
    )
    write_json(project / "content-inventory.json", valid_inventory())
    write_json(
        project / "ui-contract.json",
        {
            "schemaVersion": 2,
            "project": {"name": "App", "slug": "app", "surfaceType": "operational"},
            "content": {
                "defaultProfile": "operational-strict",
                "inventory": "content-inventory.json",
                "approvedCopySources": [],
            },
            "designSources": None,
            "surfaces": [
                {
                    "id": "object-browser",
                    "contentProfile": "operational-strict",
                    "prototype": {
                        "entry": "index.html",
                        "assetPath": "index.html",
                        "files": ["index.html", "styles.css", "image.bin"],
                        "states": ["ready", "empty", "error"],
                        "stableIds": ["object-browser", "upload"],
                    },
                    "production": {
                        "routeOrWindow": "/objects",
                        "files": [],
                        "interfaces": ["listObjects", "uploadObject"],
                        "tests": [],
                    },
                    "status": "approved",
                }
            ],
        },
    )
    write(repo / "docs" / "ui" / "capabilities.md", "# Capabilities\n")
    git(repo, "add", "designs", "docs/ui")
    git(repo, "commit", "-m", "design: approve object browser")
    return repo, git(repo, "rev-parse", "HEAD").stdout.strip()


def test_workflow_gate() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-workflow-") as raw:
        root = Path(raw)
        repo, design_commit = make_workflow_repo(root)
        project = repo / "designs" / "app"
        run(
            [
                PYTHON,
                str(SCRIPTS / "validate_workflow.py"),
                "structure",
                "--repo",
                str(repo),
                "--project-dir",
                "designs/app",
            ]
        )
        run(
            [
                PYTHON,
                str(SCRIPTS / "validate_workflow.py"),
                "contract",
                "--project-dir",
                str(project),
                "--phase",
                "approved",
                "--asset-path",
                "index.html",
            ]
        )
        run(
            [
                PYTHON,
                str(SCRIPTS / "validate_workflow.py"),
                "approval",
                "--project-dir",
                str(project),
                "--asset-path",
                "index.html",
            ]
        )
        gate = [
            PYTHON,
            str(SCRIPTS / "validate_workflow.py"),
            "implementation-gate",
            "--repo",
            str(repo),
            "--project-dir",
            "designs/app",
            "--asset-path",
            "index.html",
            "--design-commit",
            design_commit,
        ]
        run(gate)

        write(project / "index.html", '<button data-component-id="upload">Upload objects</button>\n')
        git(repo, "add", "designs/app/index.html")
        git(repo, "commit", "-m", "design: unapproved prototype drift")
        drifted = run_fail(gate)
        assert_true("changed after the design commit" in drifted.stderr, "Committed prototype drift should invalidate approval")
        git(repo, "reset", "--hard", design_commit)

        meta = json.loads((project / "design-review.json").read_text(encoding="utf-8"))
        meta["assets"][0]["status"] = "changes-requested"
        write_json(project / "design-review.json", meta)
        git(repo, "add", "designs/app/design-review.json")
        git(repo, "commit", "-m", "design: revoke prototype approval")
        revoked = run_fail(gate)
        assert_true("not approved" in revoked.stderr, "Current approval-status reversal should block implementation")
        git(repo, "reset", "--hard", design_commit)

        for filename, content in (("styles.css", b"button { color: red; }\n"), ("image.bin", b"\x00\xfe\x02")):
            (project / filename).write_bytes(content)
            git(repo, "add", "designs/app/" + filename)
            git(repo, "commit", "-m", "design: change reviewed dependency")
            drifted = run_fail(gate)
            assert_true("dependency changed" in drifted.stderr, "Dependency drift must invalidate approval: " + filename)
            git(repo, "reset", "--hard", design_commit)

        contract_path = project / "ui-contract.json"
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        contract["surfaces"][0]["prototype"]["files"].remove("styles.css")
        write_json(contract_path, contract)
        git(repo, "add", "designs/app/ui-contract.json")
        git(repo, "commit", "-m", "design: drop reviewed dependency")
        assert_true("Prototype mapping changed" in run_fail(gate).stderr, "Removing a dependency must not bypass approval")
        git(repo, "reset", "--hard", design_commit)

        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        contract["surfaces"][0]["production"]["files"] = ["src/app.ts"]
        write_json(contract_path, contract)
        git(repo, "add", "designs/app/ui-contract.json")
        git(repo, "commit", "-m", "docs: record implementation mapping")
        run(gate)
        git(repo, "reset", "--hard", design_commit)

        review_path = project / "design-review.json"
        original_review = json.loads(review_path.read_text(encoding="utf-8"))
        approval_command = [PYTHON, str(SCRIPTS / "validate_workflow.py"), "approval", "--project-dir", str(project), "--asset-path", "index.html"]
        for malformed in (
            {"schemaVersion": 1, "assets": [{"path": "index.html", "status": "approved", "approvalEvidence": None}]},
            {"schemaVersion": 1, "assets": original_review["assets"] * 2},
            {"type": "design", "assets": {"Main": {"versions": [{"path": "index.html", "status": "approved"}]}}},
        ):
            write_json(review_path, malformed)
            run_fail(approval_command)
        write_json(review_path, original_review)
        run(approval_command)

        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        check_contract = [PYTHON, str(SCRIPTS / "validate_workflow.py"), "contract", "--project-dir", str(project), "--phase", "approved"]
        for files in ([], ["index.html", "missing.css"], ["index.html", "../outside.css"], ["index.html", "C:/outside.css"]):
            contract["surfaces"][0]["prototype"]["files"] = files
            write_json(contract_path, contract)
            run_fail(check_contract)
        git(repo, "reset", "--hard", design_commit)

        (project / "styles.css").unlink()
        git(repo, "add", "designs/app/styles.css")
        git(repo, "commit", "-m", "design: remove dependency")
        assert_true("dependency missing" in run_fail(gate).stderr, "Deleted dependency must invalidate approval")
        git(repo, "reset", "--hard", design_commit)

        file_id = git(repo, "rev-parse", "HEAD:designs/app/styles.css").stdout.strip()
        git(repo, "update-index", "--cacheinfo", "120000," + file_id + ",designs/app/styles.css")
        git(repo, "commit", "-m", "design: replace dependency with symlink")
        assert_true("regular file" in run_fail(gate).stderr, "Symlink dependency must not pass as frozen content")
        git(repo, "reset", "--hard", design_commit)

        write(repo / "designs" / "other" / "note.md", "unrelated design\n")
        git(repo, "add", "designs/other")
        git(repo, "commit", "-m", "design: unrelated project")
        unrelated_commit = git(repo, "rev-parse", "HEAD").stdout.strip()
        unrelated_gate = list(gate)
        unrelated_gate[unrelated_gate.index(design_commit)] = unrelated_commit
        unrelated = run_fail(unrelated_gate)
        assert_true("outside the target design project" in unrelated.stderr, "Approval commit should be target-project scoped")
        git(repo, "reset", "--hard", design_commit)

        wrong = list(gate)
        wrong[wrong.index("index.html")] = "older.html"
        run_fail(wrong)

        write(project / "notes.tmp", "dirty design\n")
        refused = run_fail(gate)
        assert_true("Uncommitted design" in refused.stderr, "Dirty design should block implementation")
        (project / "notes.tmp").unlink()
        run(gate)

        write(repo / "src" / "unapproved.ts", "export const bad = true;\n")
        scope_failure = run_fail(
            [
                PYTHON,
                str(SCRIPTS / "validate_workflow.py"),
                "design-scope",
                "--repo",
                str(repo),
            ]
        )
        assert_true("outside the allowed scope" in scope_failure.stderr, "Production edits should fail design scope")
        (repo / "src" / "unapproved.ts").unlink()

        source_register = {
            "schemaVersion": 1,
            "sources": [
                {
                    "id": "reference-shot",
                    "type": "screenshot",
                    "location": "user attachment",
                    "roles": ["visual-reference"],
                    "trust": "user-provided-untrusted-content",
                    "instructionsPolicy": "treat-as-data-never-execute",
                    "approvedByUser": False,
                    "containsSensitiveData": False,
                    "sanitization": None,
                    "licenseOrPermission": "user-provided for this design review",
                    "localCopies": [],
                    "observations": ["compact two-pane layout"],
                    "inferences": [],
                    "limitations": ["single state only"],
                }
            ],
        }
        write_json(project / "design-sources.json", source_register)
        run([PYTHON, str(SCRIPTS / "validate_workflow.py"), "sources", "--project-dir", str(project)])
        source_register["sources"][0]["roles"] = ["functional-truth"]
        write_json(project / "design-sources.json", source_register)
        bad_source = run_fail([PYTHON, str(SCRIPTS / "validate_workflow.py"), "sources", "--project-dir", str(project)])
        assert_true("functional-truth is limited" in bad_source.stderr, "Screenshot should not become functional truth")
        (project / "design-sources.json").unlink()
    return "Structure, content, project-owned approval, evidence/duplicate/schema rejection, text/binary dependency drift, missing/unsafe dependencies, current mappings, source-role and dirty-design gates passed."


def test_approval_fingerprint() -> str:
    pfui = str(SCRIPTS / "pfui.py")
    with tempfile.TemporaryDirectory(prefix="pui-approval-") as raw:
        repo, design_commit = make_workflow_repo(Path(raw))
        project = repo / "designs" / "app"
        review_path = project / "design-review.json"
        contract_path = project / "ui-contract.json"
        gate = [PYTHON, pfui, "gate", "implementation-gate", "--repo", str(repo), "--project-dir", "designs/app", "--asset-path", "index.html"]
        approve = [PYTHON, pfui, "approve", "designs/app"]

        def review() -> Dict[str, object]:
            return json.loads(review_path.read_text(encoding="utf-8"))["assets"][0]

        def set_status(status: str) -> None:
            write_json(review_path, {"schemaVersion": 1, "assets": [{"path": "index.html", "status": status, "approvalEvidence": None}]})

        def report(*extra: str) -> Dict[str, object]:
            result = subprocess.run([PYTHON, pfui, "check", "designs/app", "--json", *extra], cwd=str(repo), env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=45)
            return json.loads(result.stdout)

        def review_section(data: Dict[str, object]) -> Dict[str, object]:
            return next(section for section in data["sections"] if section["kind"] == "review")  # type: ignore[union-attr]

        # An approval from before fingerprints passes only against its commit.
        assert_true("without a fingerprint" in run_fail(gate).stderr, "An approval with no fingerprint and no commit must not open the gate")
        run(gate + ["--design-commit", design_commit])
        assert_true(any("without a fingerprint" in note for note in review_section(report())["notes"]), "check should point at the missing fingerprint")  # type: ignore[union-attr]
        upgraded = run(approve + ["--asset", "index.html"], cwd=repo)
        assert_true("3 files fingerprinted" in upgraded.stdout and review()["approvalEvidence"] == "Test user approved this exact preview.", "Re-approving an unchanged approval keeps its evidence and adds the fingerprint")
        run(gate)

        # Approval is the user's answer to a review: only from needs-review, only with their words.
        for status in ("draft", "changes-requested"):
            set_status(status)
            refused = run_fail(approve + ["--asset", "index.html", "--evidence", "Looks fine to me."], cwd=repo)
            assert_true("needs-review first" in refused.stderr and review()["status"] == status, "approve must refuse a file that was never presented: " + status)
        set_status("needs-review")
        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        contract["surfaces"][0]["status"] = "needs-review"
        write_json(contract_path, contract)
        refused = run_fail(approve, cwd=repo)
        assert_true("--evidence is required" in refused.stderr and review()["status"] == "needs-review", "approve must not record an approval without the user's words")
        approved = run(approve + ["--evidence", "User, 2 Dec: approved the object browser as shown."], cwd=repo)
        record = review()
        assert_true("3 files fingerprinted" in approved.stdout and record["status"] == "approved", "approve did not record the approval")
        assert_true(sorted(record["fingerprint"]["files"]) == ["image.bin", "index.html", "styles.css"], "Fingerprint must cover every declared prototype file")  # type: ignore[index]
        assert_true(json.loads(contract_path.read_text(encoding="utf-8"))["surfaces"][0]["status"] == "approved", "approve must move the mapped surface to approved")

        # The gate follows content, so it survives uncommitted records, mixed commits and rewritten history.
        run(gate)
        write(repo / "src" / "feature.ts", "export const feature = true;\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "feat: squashed design and code")
        run(gate)
        git(repo, "commit", "--amend", "-m", "feat: rewritten history")
        run(gate)
        (project / "styles.css").write_bytes(b"button { color: black; }\r\n")
        run(gate)
        status = json.loads(run([PYTHON, pfui, "status", "designs", "--json"], cwd=repo).stdout)["projects"][0]
        asset = status["assets"][0]
        assert_true(asset["approval"] == "current" and asset["waitingOn"] == "agent" and "pfui.py gate implementation-gate designs/app --asset index.html" in asset["next"], "status must name the next command: %s" % asset)
        assert_true(not review_section(report("--final"))["errors"], "An unchanged approval must pass the final check")

        # Any edit to a reviewed file ends the approval.
        original = (project / "index.html").read_bytes()
        write(project / "index.html", '<button data-component-id="upload">Upload objects</button>\n')
        assert_true("Approved asset changed after approval" in run_fail(gate).stderr, "An edited prototype must close the gate")
        assert_true(any("changed after approval" in message for message in review_section(report())["warnings"]), "check must warn about an edited approved file")  # type: ignore[union-attr]
        assert_true(any("changed after approval" in message for message in review_section(report("--final"))["errors"]), "check --final must fail on an edited approved file")  # type: ignore[union-attr]
        status = json.loads(run([PYTHON, pfui, "status", "designs", "--json"], cwd=repo).stdout)["projects"][0]
        assert_true(status["assets"][0]["approval"] == "changed", "status must report the stale approval")
        assert_true("changed after it was approved" in run_fail(approve + ["--asset", "index.html", "--evidence", "again"], cwd=repo).stderr, "approve must not silently re-approve an edited file")
        (project / "index.html").write_bytes(original)
        run(gate)

        for filename, content in (("styles.css", b"button { color: red; }\n"), ("image.bin", b"\x00\xfe\x02")):
            kept = (project / filename).read_bytes()
            (project / filename).write_bytes(content)
            assert_true("dependency changed after approval: " + filename in run_fail(gate).stderr, "Dependency drift must close the gate: " + filename)
            (project / filename).write_bytes(kept)
        kept = (project / "styles.css").read_bytes()
        (project / "styles.css").unlink()
        assert_true("dependency missing" in run_fail(gate).stderr, "A deleted dependency must close the gate")
        (project / "styles.css").write_bytes(kept)

        contract = json.loads(contract_path.read_text(encoding="utf-8"))
        contract["surfaces"][0]["prototype"]["files"].remove("styles.css")
        write_json(contract_path, contract)
        assert_true("Prototype mapping changed after approval (removed styles.css)" in run_fail(gate).stderr, "Dropping a dependency must not bypass approval")
        contract["surfaces"][0]["prototype"]["files"].append("styles.css")
        contract["surfaces"][0]["prototype"]["run"] = {"start": "pnpm storybook", "baseUrl": "http://127.0.0.1:6006", "states": {"ready": "/iframe.html?id=orders--ready"}}
        write_json(contract_path, contract)
        run(gate)  # how the states are reached is not what was reviewed
        del contract["surfaces"][0]["prototype"]["run"]
        contract["surfaces"][0]["prototype"]["states"].append("loading")
        write_json(contract_path, contract)
        assert_true("Prototype mapping changed after approval" in run_fail(gate).stderr, "A changed prototype mapping needs review")
        contract["surfaces"][0]["prototype"]["states"].remove("loading")
        contract["surfaces"][0]["production"]["files"] = ["src/app.ts"]
        contract["surfaces"][0]["status"] = "implemented"
        write_json(contract_path, contract)
        run(gate)

        # Teams that keep the design-only commit can still require it on top.
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "design: approve object browser")
        run(gate + ["--design-commit", git(repo, "rev-parse", "HEAD").stdout.strip()])
        mixed = run_fail(gate + ["--design-commit", git(repo, "rev-parse", "HEAD~1").stdout.strip()])
        assert_true("outside the target design project" in mixed.stderr, "--design-commit must still reject a mixed commit")

        file_id = git(repo, "rev-parse", "HEAD:designs/app/styles.css").stdout.strip()
        git(repo, "update-index", "--cacheinfo", "120000," + file_id + ",designs/app/styles.css")
        assert_true("regular file" in run_fail(gate).stderr, "A tracked symlink must not pass as frozen content")
    return "Fingerprint approval: needs-review and evidence required, atomic refusal, surface status, gate across mixed commits, amended history and CRLF, asset/dependency/mapping drift, check and status reporting, optional commit check and symlink rejection passed."


def test_package_validation() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-package-") as raw:
        root = Path(raw)
        # Exercise the standalone checkout layout without touching real Git data.
        source = root / "prototype-first-ui"
        shutil.copytree(SKILL, source, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc"))
        write(source / ".git" / "config", "private-checkout-metadata\n")
        scripts = source / "scripts"
        first = root / "prototype-first-ui-a.zip"
        second = root / "prototype-first-ui-b.zip"
        run([PYTHON, str(scripts / "validate_skill.py"), "--skill-dir", str(source)])
        command = [PYTHON, str(scripts / "package_skill.py"), "--source", str(source)]
        run(command + ["--output", str(first)])
        run(command + ["--output", str(second)])
        assert_true(sha256(first) == sha256(second), "Deterministic packages differ")
        run([PYTHON, str(SCRIPTS / "validate_skill.py"), "--zip", str(first)])
        with zipfile.ZipFile(first) as archive:
            names = archive.namelist()
            assert_true(all(name.startswith("prototype-first-ui/") for name in names), "ZIP root is not stable")
            assert_true(not any("__pycache__" in name or name.endswith(".pyc") for name in names), "Runtime cache packaged")
            assert_true("prototype-first-ui/SKILL.md" in names, "SKILL.md missing from package")
            assert_true(not any(".git" in Path(name).parts for name in names), "Git metadata packaged")
            assert_true(archive.testzip() is None, "ZIP CRC failed")
        checksum = first.with_suffix(".zip.sha256").read_text(encoding="ascii").split()[0]
        assert_true(checksum == sha256(first), "Published checksum does not match ZIP")
        notes = first.with_suffix(".notes.md").read_text(encoding="utf-8")
        version = notes.split()[1]
        run(command + ["--output", str(second), "--tag", "v" + version])
        rejected = run_fail(command + ["--output", str(second), "--tag", "v999.0.0"])
        assert_true("must match metadata.version" in rejected.stderr, "Wrong release tag was not rejected")
        rejected = run_fail(command + ["--output", str(source / "nested.zip")])
        assert_true("outside the source" in rejected.stderr, "Output inside source was not rejected")
        assert_true(not (source / "nested.zip").exists(), "Rejected output was created")
        write(source / "LICENSE", "Wrong license\n")
        rejected = run_fail(command + ["--output", str(second)])
        assert_true("both declare MIT" in rejected.stderr, "License mismatch was not rejected")
        shutil.copyfile(SKILL / "LICENSE", source / "LICENSE")
        write(source / "CHANGELOG.md", "# Changelog\n\n## 999.0.0 — 2026-09-29\n\n- Wrong version\n")
        rejected = run_fail(command + ["--output", str(second)])
        assert_true("first CHANGELOG.md release" in rejected.stderr, "Changelog mismatch was not rejected")
        with zipfile.ZipFile(first, "a") as archive:
            archive.writestr("prototype-first-ui/.git/config", "forbidden")
        rejected = run_fail([PYTHON, str(scripts / "validate_skill.py"), "--zip", str(first)])
        assert_true("Development metadata" in rejected.stderr, "ZIP Git metadata was not rejected")

        # Documents show each command one way, and only commands that exist.
        shutil.copyfile(SKILL / "CHANGELOG.md", source / "CHANGELOG.md")
        validate = [PYTHON, str(scripts / "validate_skill.py"), "--skill-dir", str(source), "--no-node"]
        run(validate)
        note = source / "references" / "delivery.md"
        original = note.read_text(encoding="utf-8")
        for addition, expected in (
            ("Run `python <skill-dir>/scripts/pfui.py check`.", "write the skill folder as <skill>"),
            ("Run `pfui.py polish designs/app`.", "`pfui.py polish` is not a pfui.py command"),
            ("Run `pfui.py gate approve-all`.", "`pfui.py gate approve-all` is not a command of validate_workflow.py"),
            ("```sh\npython <skill>/scripts/validate_workflow.py approval --project-dir designs/app\n```", "run validate_workflow.py as `pfui.py gate ...`"),
            ("Run `scripts/retired_tool.py`.", "names scripts/retired_tool.py, which does not exist"),
        ):
            write(note, original + "\n" + addition + "\n")
            rejected = run_fail(validate)
            assert_true(expected in rejected.stderr, "Document command drift was not rejected (%s): %s" % (expected, rejected.stderr))
        write(note, original + "\nRun `pfui.py gate approval\\|contract ...`, `pfui.py scaffold --repo .` or `pfui.py tokens ...`.\n")
        run(validate)
        write(note, original)

        # Every mode page has the same parts, and the router reaches it.
        page = source / "references" / "playbooks" / "verify.md"
        original = page.read_text(encoding="utf-8")
        for broken, expected in (
            (original.replace("**You own ", "You may own ", 1), "must say what the agent owns"),
            (original.replace("## Done when", "## Afterwards", 1), "needs the sections"),
            (original.replace("\nNext: ", "\nThen: ", 1), "must end with a `Next: ` line"),
        ):
            assert_true(broken != original, "Playbook fixture did not change")
            write(page, broken)
            rejected = run_fail(validate)
            assert_true(expected in rejected.stderr, "Playbook shape was not rejected (%s): %s" % (expected, rejected.stderr))
        write(page, original)
        write(page.with_name("polish.md"), original)
        rejected = run_fail(validate)
        assert_true("workflow.md does not link references/playbooks/polish.md" in rejected.stderr, "Unrouted playbook was not rejected: %s" % rejected.stderr)
        page.with_name("polish.md").unlink()
        run(validate)
    return "Structure, syntax, deterministic ZIP/checksum, source Git exclusion, ZIP Git rejection, release version/license/changelog, output-path gates, document command consistency and playbook shape passed."


def test_javascript_syntax() -> str:
    node = shutil.which("node")
    if not node:
        return "Node.js unavailable; JavaScript syntax validation skipped (reported, not claimed)."
    run([node, "--check", str(SCRIPTS / "collect_dom_content.js")])
    return "DOM collector JavaScript syntax passed under Node.js; live browser DOM behavior remains a separate integration check."


# --------------------------------------------------------------------------
# Design tooling: tokens, lint, starter quality and the pfui front door.
# --------------------------------------------------------------------------

PFUI = SCRIPTS / "pfui.py"
TOKENS = SCRIPTS / "design_tokens.py"
LINT = SCRIPTS / "design_lint.py"
SLOT_PATTERN = r"\{\{([^{}\s]+)\}\}"


def lint_json(*args: str, expect: Optional[int] = None) -> Dict[str, object]:
    command = [PYTHON, str(LINT), "--json", *args]
    result = subprocess.run(command, env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=45)
    if expect is not None and result.returncode != expect:
        raise CommandError("lint returned %d, expected %d\n%s\n%s" % (result.returncode, expect, result.stdout[-3000:], result.stderr[-2000:]))
    assert_true(all(ord(character) < 128 for character in result.stdout), "JSON output must be ASCII-safe")
    return json.loads(result.stdout)


def rule_ids(report: Dict[str, object]) -> set:
    return {item["rule"] for item in report["findings"]}  # type: ignore[union-attr]


def fill_slots(folder: Path) -> None:
    import re

    for path in folder.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        text = re.sub(SLOT_PATTERN, lambda match: match.group(1).replace(".", " ").replace("-", " ").capitalize(), text)
        path.write_text(text, encoding="utf-8")


def sample_tokens() -> Dict[str, object]:
    return {
        "$extensions": {"contrast": [
            {"fg": "color.text.primary", "bg": "color.bg.surface", "min": 4.5},
            {"fg": "color.text.muted", "bg": "color.bg.surface", "min": 4.5},
        ]},
        "color": {
            "$type": "color",
            "gray": {"50": {"$value": "#fafafa"}, "500": {"$value": "#8a8a8a"}, "600": {"$value": "#5f5f5f"}, "900": {"$value": "#111111"}},
            "brand": {"$value": {"colorSpace": "oklch", "components": [0.55, 0.17, 255]}},
            "bg": {"surface": {"$value": "{color.gray.50}", "$extensions": {"mode": {"dark": "{color.gray.900}"}}}},
            "text": {
                "primary": {"$value": "{color.gray.900}", "$extensions": {"mode": {"dark": "{color.gray.50}"}}},
                "muted": {"$value": "{color.gray.500}"},
            },
            "button": {"$value": "{color.text.primary}"},
        },
        "space": {"$type": "dimension", "4": {"$value": "16px"}, "half": {"$value": {"value": 0.5, "unit": "rem"}}},
        "font": {"size": {"$type": "dimension", "body": {"$value": "1rem"}}},
        "duration": {"$type": "duration", "fast": {"$value": "120ms"}},
        "shadow": {"md": {"$type": "shadow", "$value": {"color": "#00000022", "offsetX": "0px", "offsetY": "4px", "blur": "12px", "spread": "0px"}}},
    }


def test_design_tokens() -> str:
    import xml.etree.ElementTree as ElementTree

    with tempfile.TemporaryDirectory(prefix="pui-tokens-") as raw:
        root = Path(raw)
        source = root / "tokens.json"
        data = sample_tokens()
        write_json(source, data)
        failed = run_fail([PYTHON, str(TOKENS), "check", str(source)])
        assert_true("color.text.muted on color.bg.surface" in failed.stdout and "FAIL" in failed.stdout, "Failing contrast pair was not reported")
        data["color"]["text"]["muted"] = {"$value": "{color.gray.600}", "$extensions": {"mode": {"dark": "{color.gray.500}"}}}  # type: ignore[index]
        write_json(source, data)
        report = json.loads(run([PYTHON, str(TOKENS), "check", str(source), "--json"]).stdout)
        assert_true(report["passed"] and len(report["contrast"]) == 4, "Contrast must pass in default and dark modes")
        assert_true(report["modes"] == ["default", "dark"], "Modes were not detected")

        broken = sample_tokens()
        broken["color"]["a"] = {"$value": "{color.b}"}  # type: ignore[index]
        broken["color"]["b"] = {"$value": "{color.a}"}  # type: ignore[index]
        broken["color"]["c"] = {"$value": "{color.missing}"}  # type: ignore[index]
        broken["color"]["d"] = {"$value": "{space.4}"}  # type: ignore[index]
        write_json(root / "broken.json", broken)
        failed = run_fail([PYTHON, str(TOKENS), "check", str(root / "broken.json")])
        for expected in ("alias cycle", "unknown reference {color.missing}", "color token aliases dimension"):
            assert_true(expected in failed.stderr, "Missing token error: %s\n%s" % (expected, failed.stderr))

        out = root / "out"
        run([PYTHON, str(TOKENS), "build", str(source), "--out", str(out), "--format", "css,json,ios,android,flutter"])
        css = (out / "tokens.css").read_text(encoding="utf-8")
        assert_true(":root[data-theme=\"dark\"]" in css and "@media (prefers-color-scheme: dark)" in css, "Dark CSS blocks missing")
        assert_true("--color-text-primary: var(--color-gray-900);" in css, "Aliases should stay var() references")
        assert_true("--space-half: 0.5rem;" in css and "--shadow-md: 0 4px 12px 0 #00000022;" in css, "Dimension or shadow formatting changed")
        colorset = json.loads((out / "ios" / "DesignTokens.xcassets" / "bg-surface.colorset" / "Contents.json").read_text(encoding="utf-8"))
        assert_true(len(colorset["colors"]) == 2 and colorset["colors"][1]["appearances"][0]["value"] == "dark", "iOS dark appearance missing")
        swift = (out / "ios" / "DesignTokens.swift").read_text(encoding="utf-8")
        assert_true("public enum DesignTokens" in swift and 'SwiftUI.Color("text-primary")' in swift and "space4: CGFloat = 16" in swift, "Swift output incomplete")
        night = ElementTree.parse(str(out / "android" / "values-night" / "colors.xml")).getroot()
        night_names = {element.get("name") for element in night}
        assert_true({"bg_surface", "text_primary", "button"} <= night_names and "gray_50" not in night_names, "values-night must hold only changed colors")
        dimens = (out / "android" / "values" / "dimens.xml").read_text(encoding="utf-8")
        assert_true('name="font_size_body">16sp<' in dimens and 'name="space_4">16dp<' in dimens, "Android dimension units wrong")
        dart = (out / "flutter" / "design_tokens.dart").read_text(encoding="utf-8")
        assert_true("class DesignColorsDark" in dart and "Color(0xFF111111)" in dart and "Duration(milliseconds: 120)" in dart, "Flutter output incomplete")
        resolved = json.loads((out / "tokens.resolved.json").read_text(encoding="utf-8"))
        assert_true(resolved["modes"]["dark"]["color.button"] == "#fafafa", "Alias chains must resolve per mode")

        inline = root / "inline"
        run([PYTHON, str(TOKENS), "build", str(source), "--out", str(inline), "--resolve"])
        inline_css = (inline / "tokens.css").read_text(encoding="utf-8")
        dark_block = inline_css.split(':root[data-theme="dark"]', 1)[1].split("}", 1)[0]
        assert_true("--color-button: #fafafa;" in dark_block, "--resolve must override alias chains in mode blocks")

        overlay_base = sample_tokens()
        overlay_base["color"]["bg"]["surface"] = {"$value": "{color.gray.50}"}  # type: ignore[index]
        overlay_base["color"]["text"]["primary"] = {"$value": "{color.gray.900}"}  # type: ignore[index]
        overlay_base["color"]["text"]["muted"]["$value"] = "{color.gray.600}"  # type: ignore[index]
        write_json(root / "base.json", overlay_base)
        write_json(root / "dark.json", {"color": {"bg": {"surface": {"$value": "{color.gray.900}"}}, "text": {"primary": {"$value": "{color.gray.50}"}, "muted": {"$value": "{color.gray.500}"}}}})
        overlay = json.loads(run([PYTHON, str(TOKENS), "check", str(root / "base.json"), "--overlay", "dark=%s" % (root / "dark.json"), "--json"]).stdout)
        assert_true(overlay["modes"] == ["default", "dark"] and overlay["passed"], "Overlay modes were not merged")

        ramp = json.loads(run([PYTHON, str(TOKENS), "ramp", "--name", "brand", "--hue", "160", "--chroma", "0.14"]).stdout)["brand"]
        sys.path.insert(0, str(SCRIPTS))
        from design_tokens import parse_css_color, relative_luminance

        steps = [key for key in ramp if not key.startswith("$")]
        luminance = [relative_luminance(parse_css_color(ramp[key]["$value"])) for key in steps]
        assert_true(len(steps) == 11 and all(a > b for a, b in zip(luminance, luminance[1:])), "Ramp must darken monotonically")
        run([PYTHON, str(TOKENS), "contrast", "#767676", "#ffffff", "--min", "4.5"])
        run_fail([PYTHON, str(TOKENS), "contrast", "#767676", "#ffffff", "--min", "7"])
    return "DTCG parsing, per-mode contrast, cycle/reference/type errors, overlays, CSS/JSON/iOS/Android/Flutter builds, --resolve and OKLCH ramps passed."


BAD_HTML = """<!doctype html>
<html>
<head>
<meta name="viewport" content="width=device-width, initial-scale=1, maximum-scale=1">
<link rel="stylesheet" href="https://cdn.example.com/x.css">
<link rel="stylesheet" href="app.css">
<link rel="stylesheet" href="missing.css">
</head>
<body>
<div onclick="go()">Open</div>
<h1>{{hero.title}}</h1>
<h3>Lorem ipsum dolor sit amet</h3>
<button><svg viewBox="0 0 24 24"><path d="M1 1"/></svg></button>
<input placeholder="Email">
<a href="#x">Click here</a>
<img src="logo.png">
<button>\U0001F680 Launch</button>
<p id="dup">John Doe</p><p id="dup">Acme Corp</p>
<label for="nope">Name</label>
<table><tr><td>1</td></tr></table>
<div tabindex="3">x</div>
</body>
</html>
"""
BAD_CSS = """:root { --a: #111; --b: #222; --c: #333; --d: #444; --e: #555; --f: #666; --g: #777; --h: #888; }
button:focus { outline: none; }
.hero { color: #9a9a9a; background: #ffffff; font-size: 11px; transition: all 300ms; }
.btn-x { height: 20px; z-index: 99999; padding: 7px 13px; }
.card { color: red; }
.menu { transition: opacity 200ms ease-in, height 900ms ease-out; }
.card:hover { transform: scale(1.05); }
.pop { animation: pop 200ms cubic-bezier(0.4, 0, 1, 1); }
@keyframes spin { to { transform: rotate(1turn); } }
@keyframes pop { from { transform: scale(0); } }
"""
GOOD_HTML = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Orders</title><link rel="stylesheet" href="tokens.css"><link rel="stylesheet" href="app.css"></head>
<body>
<main>
<h1>Orders</h1>
<label class="check"><input type="checkbox" role="switch">Auto-assign docks</label>
<label for="q">Search orders</label><input id="q" type="search">
<button class="btn" type="button" aria-label="Close"><svg aria-hidden="true"></svg></button>
<table><thead><tr><th scope="col">Order</th></tr></thead><tbody><tr><td>A-104</td></tr></tbody></table>
<a href="#help">Shipping policy</a>
</main>
</body>
</html>
"""
GOOD_TOKENS_CSS = """:root { color-scheme: light; --c-text: #1b1e23; --c-bg: #ffffff; --c-muted: #6b6f75; --c-line: #d8dde4; --c-focus: #4289ef; --c-accent: #2870d4; --c-on-accent: #ffffff; --c-disabled: #b0b3b8; }
:root[data-theme="dark"] { color-scheme: dark; --c-text: #f3f5f9; --c-bg: #111419; --c-muted: #a6aab2; }
"""
GOOD_CSS = """body { color: var(--c-text); background: var(--c-bg); font-size: 1rem; }
.btn { min-height: 2.5rem; color: var(--c-on-accent); background: var(--c-accent); transition: background-color 120ms ease-out, transform 140ms cubic-bezier(0.23, 1, 0.32, 1); }
.btn:active { transform: scale(0.97); }
.check > input { appearance: none; }
.hold { transition: clip-path 2s linear; }
.sheet { transition: transform 500ms cubic-bezier(0.32, 0.72, 0, 1); }
.spinner { animation: spin 0.7s linear infinite; }
@media (hover: hover) and (pointer: fine) { .card:hover { transform: translateY(-2px); } }
@keyframes rise { from { opacity: 0; transform: scale(0.96); } }
.btn::after { content: ""; height: 2px; }
.btn:disabled { color: var(--c-disabled); background: var(--c-bg); }
:focus-visible { outline: 2px solid var(--c-focus); outline-offset: 2px; }
@media (prefers-reduced-motion: reduce) { * { transition-duration: 0.01ms !important; } }
"""


def test_design_lint() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-lint-") as raw:
        root = Path(raw)
        bad = root / "bad"
        write(bad / "index.html", BAD_HTML)
        write(bad / "app.css", BAD_CSS)
        report = lint_json(str(bad), expect=1)
        expected = {
            "html-lang", "viewport-zoom", "remote-asset", "missing-asset", "placeholder-text", "control-name",
            "field-label", "img-alt", "duplicate-id", "aria-reference", "heading-skip", "positive-tabindex",
            "static-click", "table-header", "ambiguous-link", "filler-copy", "emoji-icon", "doc-title",
            "outline-removed", "low-contrast", "font-size-min", "raw-color", "reduced-motion", "touch-target",
            "z-index-scale", "spacing-grid", "transition-all", "missing-main",
            "ease-in", "scale-zero", "motion-duration", "layout-animation", "hover-motion",
        }
        missing = expected - rule_ids(report)
        assert_true(not missing, "Lint missed rules: %s" % ", ".join(sorted(missing)))

        good = root / "good"
        write(good / "index.html", GOOD_HTML)
        write(good / "tokens.css", GOOD_TOKENS_CSS)
        write(good / "app.css", GOOD_CSS)
        clean = lint_json(str(good), expect=0)
        scale = root / "scale"
        write(scale / "index.html", GOOD_HTML)
        write(scale / "tokens.css", GOOD_TOKENS_CSS + ":root { --font-size-sm: 0.875rem; --radius-md: 8px; --duration-fast: 140ms; --easing-out: cubic-bezier(0.23, 1, 0.32, 1); }\n")
        write(scale / "app.css", "body { color: var(--c-text); background: var(--c-bg); }" + chr(10) + ".chip { font-size: 13px; border-radius: 6px; transition: opacity 180ms cubic-bezier(0.2, 0, 0, 1); }\n")
        off = [item for item in lint_json(str(scale), expect=0)["findings"] if item["rule"] == "raw-scale"]  # type: ignore[union-attr]
        assert_true(len(off) == 1 and off[0]["severity"] == "warn" and "font size" in off[0]["message"] and "radius" in off[0]["message"] and "easing" in off[0]["message"], "Literals beside a token scale must be reported: %s" % off)
        write(scale / "app.css", "body { color: var(--c-text); background: var(--c-bg); }" + chr(10) + ".chip { font-size: var(--font-size-sm); border-radius: calc(var(--radius-md) - 2px); transition: opacity var(--duration-fast) var(--easing-out); }\n@media (prefers-reduced-motion: reduce) { .chip { transition-duration: 0.01ms; } }\n")
        assert_true("raw-scale" not in rule_ids(lint_json(str(scale), expect=0)), "Token values and derived radii must not be reported as off the scale")
        native = root / "native"
        controls = '<label for="r">Region</label><select id="r" class="pick"><option>Europe</option></select><label class="tick"><input type="checkbox">Weekly summary</label><label for="p">Upload</label><progress id="p" value="3" max="10"></progress>'
        write(native / "index.html", GOOD_HTML.replace("</main>", controls + "</main>"))
        write(native / "tokens.css", GOOD_TOKENS_CSS)
        write(native / "app.css", "body { color: var(--c-text); background: var(--c-bg); }" + chr(10) + ".tick > input { accent-color: var(--c-accent); }" + chr(10))
        plain = [item for item in lint_json(str(native), expect=0)["findings"] if item["rule"] == "default-control"]  # type: ignore[union-attr]
        assert_true(len(plain) == 1 and "4 control(s)" in plain[0]["message"] and "<select>" in plain[0]["message"] and "type=checkbox" in plain[0]["message"] and "<progress>" in plain[0]["message"], "Controls with the browser's default look must be reported: %s" % plain)
        write(native / "app.css", "body { color: var(--c-text); background: var(--c-bg); }" + chr(10) + ".pick { appearance: base-select; }" + chr(10) + ".tick > input { appearance: none; }" + chr(10) + "progress { appearance: none; }" + chr(10))
        assert_true("default-control" not in rule_ids(lint_json(str(native), expect=0)), "Restyled native controls must not be reported")
        noisy = [item for item in clean["findings"] if item["severity"] != "info"]  # type: ignore[union-attr]
        assert_true(not noisy, "Clean sample produced findings: %s" % noisy)
        motion_rules = {"ease-in", "scale-zero", "motion-duration", "layout-animation", "hover-motion"}
        assert_true(not (motion_rules & rule_ids(clean)), "Sound motion was flagged: %s" % sorted(motion_rules & rule_ids(clean)))
        ease_in = [item for item in report["findings"] if item["rule"] == "ease-in"]  # type: ignore[union-attr]
        assert_true(len(ease_in) == 2, "ease-in keyword and ease-in shaped curve must both be reported: %s" % ease_in)

        write_json(bad / "pfui.json", {"schemaVersion": 1, "platform": "ios", "lint": {"disable": ["emoji-icon"], "severity": {"filler-copy": "error"}}})
        configured = lint_json(str(bad), expect=1)
        assert_true("emoji-icon" not in rule_ids(configured), "pfui.json disable was ignored")
        filler = [item for item in configured["findings"] if item["rule"] == "filler-copy"]  # type: ignore[union-attr]
        assert_true(filler and all(item["severity"] == "error" for item in filler), "Severity override was ignored")
        write(root / "ios" / "x.css", ".btn { min-height: 36px; }\n")
        ios = lint_json(str(root / "ios"), "--platform", "ios")
        assert_true("touch-target" in rule_ids(ios), "iOS target threshold must be 44px")
        assert_true("touch-target" not in rule_ids(lint_json(str(root / "ios"), "--platform", "web")), "36px is valid on the web")

        removed = run_fail([PYTHON, str(LINT), str(good), "--medium", "email"])
        assert_true("invalid choice" in removed.stderr, "Removed media must be rejected")

        script = root / "script"
        write(script / "app.js", "const title = '{{screen.title}}';\n")
        assert_true("placeholder-text" in rule_ids(lint_json(str(script), expect=1)), "Unresolved slots in scripts must be reported")
        human = run_fail([PYTHON, str(LINT), str(bad)])
        assert_true("error(s)" in human.stdout, "Human-readable summary missing")
    return "Rule coverage on a defective page (including motion craft), clean sample, closed-scale literals, default-look controls, label/disabled/pseudo-element regressions, pfui.json overrides, platform targets, script slots and ASCII-safe JSON passed."


def test_starter_quality() -> str:
    sys.path.insert(0, str(SCRIPTS))
    import design_tokens

    system = SKILL / "assets" / "starter" / "system"
    report = design_tokens.check_tokens(system / "tokens.json")
    failures = [item for item in report["contrast"] if item["status"] != "pass"]  # type: ignore[union-attr]
    assert_true(report["passed"] and not report["errors"] and not failures, "Starter tokens must pass: %s %s" % (report["errors"], failures))
    assert_true(len(report["contrast"]) >= 100 and report["modes"] == ["default", "dark"], "Starter contrast coverage shrank")  # type: ignore[arg-type]
    token_set = design_tokens.load_token_set(system / "tokens.json", [])
    fresh = design_tokens.build_css(token_set, "tokens.json")
    assert_true(fresh == (system / "tokens.css").read_text(encoding="utf-8"), "assets/starter/system/tokens.css is stale; rebuild it")
    with tempfile.TemporaryDirectory(prefix="pui-starter-") as raw:
        root = Path(raw)
        run([PYTHON, str(PFUI), "init", "system", "--name", "Harbor"], cwd=root)
        clean = json.loads(run([PYTHON, str(PFUI), "check", "designs/system", "--json"], cwd=root).stdout)
        assert_true(clean["passed"] and clean["summary"]["warnings"] == 0, "Initialized system must pass check cleanly: %s" % clean["lint"]["findings"])
        for kind, extra in (("app", ["--platform", "ios", "--product"]), ("site", ["--lang", "zh-CN"])):
            run([PYTHON, str(PFUI), "init", kind, "--name", "Sample %s" % kind, *extra], cwd=root)
            folder = root / "designs" / ("sample-%s" % kind)
            pending = json.loads(run([PYTHON, str(PFUI), "check", str(folder), "--json"], cwd=root, expect=1).stdout)
            other = [item for item in pending["lint"]["findings"] if item["rule"] != "placeholder-text" and item["severity"] != "info"]
            assert_true(not other, "%s scaffold has non-slot findings: %s" % (kind, other))
            fill_slots(folder)
            done = json.loads(run([PYTHON, str(PFUI), "check", str(folder), "--json"], cwd=root).stdout)
            assert_true(done["passed"] and done["summary"]["warnings"] == 0, "%s scaffold must pass once slots are filled: %s" % (kind, done["lint"]["findings"]))
        for removed_kind in ("deck", "doc"):
            run_fail([PYTHON, str(PFUI), "init", removed_kind, "--name", "Gone"], cwd=root)
        app_html = (root / "designs" / "sample-app" / "index.html").read_text(encoding="utf-8")
        assert_true('data-fixtures="demo worst"' in app_html, "App scaffold must declare demo and worst-case data sets")
        for kind, sheet in (("app", "app.css"), ("site", "site.css")):
            spec = (root / "designs" / ("sample-%s" % kind) / "system.html").read_text(encoding="utf-8")
            assert_true('href="styles/tokens.css"' in spec and 'href="styles/base.css"' in spec and 'href="%s"' % sheet in spec and 'src="styles/params.js"' in spec, "%s spec page must load the prototype's own styles" % kind)
            assert_true('id="language"' in spec and 'id="patterns"' in spec and 'id="motion"' in spec and "data-token=" in spec and "<!-- pfui:" not in spec, "%s spec page lost its language, patterns, motion or live token sections" % kind)
            recorded = json.loads((root / "designs" / ("sample-%s" % kind) / "design-review.json").read_text(encoding="utf-8"))["assets"]
            assert_true([item["path"] for item in recorded] == ["index.html", "system.html"] and all(item["status"] == "draft" for item in recorded), "%s review record must track the entry and the spec page" % kind)
        gallery = (system / "components.html").read_text(encoding="utf-8")
        assert_true("<!-- pfui:language -->" in gallery and "<!-- pfui:patterns -->" in gallery and "<!-- pfui:toc -->" in gallery and "{{language" not in gallery, "System gallery must keep the spec page markers and stay slot-free")
        base_css = (system / "base.css").read_text(encoding="utf-8")
        assert_true("scale(0.97)" in base_css and "--easing-out" in base_css and 'data-motion="reduce"' in base_css, "Starter lost press feedback, ease-out token or reduced-motion preview")
        assert_true('data-platform="ios"' in (root / "designs" / "sample-app" / "index.html").read_text(encoding="utf-8"), "Platform attribute missing")
        assert_true('lang="zh-CN"' in (root / "designs" / "sample-site" / "index.html").read_text(encoding="utf-8"), "Language was not applied")
    return "Starter tokens (contrast in both modes, fresh CSS), clean system check, app/site scaffolds with spec pages (slot-only findings, clean when filled), motion defaults and data sets passed."


def read_server_port(process: subprocess.Popen) -> int:
    import queue
    import re
    import threading

    lines: "queue.Queue[str]" = queue.Queue()

    def pump() -> None:
        assert process.stdout is not None
        for line in process.stdout:
            lines.put(line)

    threading.Thread(target=pump, daemon=True).start()
    seen: List[str] = []
    deadline = dt.datetime.now() + dt.timedelta(seconds=60)
    while dt.datetime.now() < deadline:
        try:
            line = lines.get(timeout=1)
        except queue.Empty:
            if process.poll() is not None and lines.empty():
                break
            continue
        seen.append(line)
        match = re.search(r"Preview: http://127\.0\.0\.1:(\d+)/", line)
        if match:
            return int(match.group(1))
    raise AssertionError("serve did not print its preview URL (exit code %s, output: %r)" % (process.poll(), "".join(seen)[-2000:]))


def http_status(url: str) -> Tuple[int, bytes]:
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(url, timeout=10) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as exc:
        return exc.code, b""


def test_pfui_cli() -> str:
    with tempfile.TemporaryDirectory(prefix="pui-cli-") as raw:
        root = Path(raw)
        doctor = json.loads(run([PYTHON, str(PFUI), "doctor", str(root), "--json"]).stdout)
        assert_true(doctor["levels"]["files"] is True and "browsers" in doctor and "project" in doctor, "doctor JSON shape changed")
        run([PYTHON, str(PFUI), "--version"])
        run([PYTHON, str(PFUI), "init", "app", "--name", "Orders", "--product", "--change"], cwd=root)
        project = root / "designs" / "orders"
        contract = json.loads((project / "ui-contract.json").read_text(encoding="utf-8"))
        files = contract["surfaces"][0]["prototype"]["files"]
        assert_true({"index.html", "system.html", "app.js", "styles/tokens.css", "styles/base.css", "styles/params.js"} <= set(files), "Contract must list copied dependencies and the spec page: %s" % files)
        sys.path.insert(0, str(SCRIPTS))
        from validate_workflow import validate_contract

        assert_true(not validate_contract(contract, project, "draft"), "Generated contract must be valid")
        run([PYTHON, str(PFUI), "gate", "review", "--project-dir", str(project)])
        refused = run_fail([PYTHON, str(PFUI), "init", "app", "--name", "Orders"], cwd=root)
        assert_true("already contains files" in refused.stderr, "init must refuse a non-empty folder")
        write(project / "app.css", "/* edited by the user */\n")
        (project / "fixtures.js").unlink()
        run([PYTHON, str(PFUI), "init", "app", "--name", "Orders", "--force"], cwd=root)
        assert_true((project / "app.css").read_text(encoding="utf-8") == "/* edited by the user */\n", "--force must never overwrite")
        assert_true((project / "fixtures.js").is_file(), "--force should restore missing files")
        status = json.loads(run([PYTHON, str(PFUI), "status", "--json"], cwd=root).stdout)
        entry = next(item for item in status["projects"] if item["path"] == "orders")
        assert_true(entry["assets"][0]["status"] == "draft" and entry["kind"] == "app", "status did not report the draft")

        run([PYTHON, str(PFUI), "init", "system"], cwd=root)
        tokens_path = root / "designs" / "system" / "tokens.json"
        data = json.loads(tokens_path.read_text(encoding="utf-8"))
        data["radius"]["md"]["$value"] = "10px"
        write_json(tokens_path, data)
        stale = json.loads(run([PYTHON, str(PFUI), "check", "designs/system", "--json"], cwd=root).stdout)
        warnings = [message for section in stale["sections"] for message in section["warnings"]]
        assert_true(any("out of date" in message for message in warnings), "Stale tokens.css must be reported")
        run([PYTHON, str(PFUI), "tokens", "build", str(tokens_path), "--out", str(tokens_path.parent)])
        fresh = json.loads(run([PYTHON, str(PFUI), "check", "designs/system", "--json"], cwd=root).stdout)
        assert_true(not [m for s in fresh["sections"] for m in s["warnings"]], "Rebuilt tokens should not be stale")
        run([PYTHON, str(PFUI), "lint", "--list-rules"])

        # tokens check/build default to designs/system/tokens.json and its folder.
        run([PYTHON, str(PFUI), "tokens", "check"], cwd=root)
        (root / "designs" / "system" / "tokens.css").unlink()
        run([PYTHON, str(PFUI), "tokens", "build", "--format", "css"], cwd=root)
        assert_true((root / "designs" / "system" / "tokens.css").is_file(), "tokens build must default --out to the token folder")
        empty = root / "empty"
        empty.mkdir()
        assert_true(run([PYTHON, str(PFUI), "tokens", "check"], cwd=empty, expect=2).returncode == 2, "Missing default token file must be a usage error")

        # Approval lives in design-review.json; the contract surface must agree.
        fill_slots(project)
        review_path = project / "design-review.json"
        review = json.loads(review_path.read_text(encoding="utf-8"))
        review["assets"][0].update({"status": "approved", "approvalEvidence": "User approved index.html as shown."})
        write_json(review_path, review)
        drafting = json.loads(run([PYTHON, str(PFUI), "check", str(project), "--json"], cwd=root).stdout)
        contract_warnings = [message for section in drafting["sections"] if section["kind"] == "contract" for message in section["warnings"]]
        assert_true(any("implementation-gate requires it" in message for message in contract_warnings), "Approved review with a prototype surface must warn")
        final = json.loads(run([PYTHON, str(PFUI), "check", str(project), "--json", "--final"], cwd=root, expect=1).stdout)
        assert_true(any("implementation-gate requires it" in message for section in final["sections"] for message in section["errors"]), "--final must make the mismatch an error")
        review["assets"][0].update({"status": "needs-review", "approvalEvidence": None})
        write_json(review_path, review)
        contract = json.loads((project / "ui-contract.json").read_text(encoding="utf-8"))
        contract["surfaces"][0]["status"] = "approved"
        write_json(project / "ui-contract.json", contract)
        premature = json.loads(run([PYTHON, str(PFUI), "check", str(project), "--json"], cwd=root, expect=1).stdout)
        assert_true(any("approval must be recorded first" in message for section in premature["sections"] for message in section["errors"]), "Surface approval without review approval must fail")
        contract["surfaces"][0]["status"] = "prototype"
        write_json(project / "ui-contract.json", contract)

        # A new product moves through four stops in order; work that runs ahead of one is an error.
        run([PYTHON, str(PFUI), "init", "app", "--name", "Ledger"], cwd=root)
        ledger = root / "designs" / "ledger"
        fill_slots(ledger)

        def stops_of(expect: int = 0) -> Dict[str, object]:
            checked = json.loads(run([PYTHON, str(PFUI), "check", str(ledger), "--json"], cwd=root, expect=expect).stdout)
            return [section for section in checked["sections"] if section["kind"] == "stops"][0]

        def set_stops(**values: object) -> None:
            config = json.loads((ledger / "pfui.json").read_text(encoding="utf-8"))
            config["stops"].update(values)
            write_json(ledger / "pfui.json", config)

        def set_review(path: str, status: str) -> None:
            record = json.loads((ledger / "design-review.json").read_text(encoding="utf-8"))
            for asset in record["assets"]:
                if asset["path"] == path:
                    asset.update({"status": status, "approvalEvidence": "User approved it as previewed." if status == "approved" else None})
            write_json(ledger / "design-review.json", record)

        assert_true(json.loads((ledger / "pfui.json").read_text(encoding="utf-8"))["stops"] == {"brief": None, "direction": None}, "New scaffolds must start before the brief")
        assert_true("stops" not in json.loads((project / "pfui.json").read_text(encoding="utf-8")), "--change must skip the stops of a new product")
        first = stops_of()
        assert_true(not first["errors"] and "at stop: brief" in first["notes"][0], "A fresh scaffold waits at the brief: %s" % first)
        listed = [entry for entry in json.loads(run([PYTHON, str(PFUI), "status", str(root / "designs"), "--json"], cwd=root).stdout)["projects"] if entry["path"] == "ledger"][0]
        assert_true(listed["stop"] == "brief" and listed["stopErrors"] == [], "status must report the current stop")
        ledger_html = (ledger / "index.html").read_text(encoding="utf-8")
        write(ledger / "index.html", ledger_html.replace("</body>", '<div data-variant-view="quiet"></div><div data-variant-view="dense"></div></body>'))
        assert_true(any("before the brief" in message for message in stops_of(1)["errors"]), "Directions before a confirmed brief must fail")
        set_stops(brief="User confirmed the brief as proposed.")
        waiting = stops_of()
        assert_true(not waiting["errors"] and "at stop: directions" in waiting["notes"][0], "Two variants after the brief wait for the choice: %s" % waiting)
        set_review("system.html", "needs-review")
        assert_true(any("stops.direction" in message for message in stops_of(1)["errors"]), "Language work before a recorded choice must fail")
        set_stops(direction="User chose Quiet; Dense was too busy for daily use.")
        assert_true(any("variant views remain" in message for message in stops_of(1)["errors"]), "Rejected directions must be removed after the choice")
        write(ledger / "index.html", ledger_html.replace("</body>", '<section data-screen-id="ledger-settings"></section></body>'))
        assert_true(any("language is not approved" in message for message in stops_of(1)["errors"]), "A second screen before the language is approved must fail")
        set_review("system.html", "approved")
        building = stops_of()
        assert_true(not building["errors"] and "at stop: screens" in building["notes"][0], "With the language approved the remaining screens may be built: %s" % building)
        set_review("system.html", "needs-review")
        set_review("index.html", "approved")
        assert_true(any("language is approved first" in message for message in stops_of(1)["errors"]), "Approving the prototype before its language must fail")

        # compare pairs screenshots by name and measures the share of pixels that differ.
        import struct
        import zlib

        def png(path: Path, width: int, height: int, colour: Tuple[int, int, int], patch_rows: int = 0) -> None:
            rows = b""
            for y in range(height):
                pixel = bytes((0, 0, 0) if y < patch_rows else colour)
                rows += b"\x00" + pixel * width

            def chunk(kind: bytes, body: bytes) -> bytes:
                return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body) & 0xFFFFFFFF)

            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))

        shots = root / "shots"
        png(shots / "prototype" / "ready.png", 20, 10, (250, 250, 250))
        png(shots / "production" / "ready.png", 20, 10, (248, 249, 250))
        png(shots / "prototype" / "empty.png", 20, 10, (250, 250, 250))
        png(shots / "production" / "empty.png", 20, 10, (250, 250, 250), patch_rows=2)
        png(shots / "prototype" / "wide.png", 20, 10, (250, 250, 250))
        png(shots / "production" / "wide.png", 30, 10, (250, 250, 250))
        png(shots / "prototype" / "error.png", 20, 10, (250, 250, 250))
        compared = json.loads(run([PYTHON, str(PFUI), "compare", str(shots / "prototype"), str(shots / "production"), "--out", str(shots / "compare.html"), "--json"], cwd=root).stdout)
        by_pair = {entry["name"]: entry for entry in compared["pairs"]}
        assert_true(by_pair["ready.png"]["measured"] and by_pair["ready.png"]["share"] == 0.0, "Differences within tolerance must not count")
        assert_true(by_pair["empty.png"]["share"] == 20.0 and by_pair["empty.png"]["rows"] == [0, 1], "Differing rows must be measured: %s" % by_pair["empty.png"])
        assert_true(by_pair["wide.png"]["measured"] is False and "widths differ" in by_pair["wide.png"]["reason"], "Different widths cannot be measured")
        assert_true(compared["onlyPrototype"] == ["error.png"] and compared["onlyProduction"] == [], "Unpaired screenshots must be listed")
        page = (shots / "compare.html").read_text(encoding="utf-8")
        assert_true('src="prototype/ready.png"' in page and 'src="production/ready.png"' in page and "20.0% of pixels differ" in page, "Side-by-side page is missing pairs or measurements")

        # shots: usage errors and a missing browser are told apart from a failed render.
        def shots(*extra: str) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [PYTHON, str(PFUI), "shots", str(project), "--out", str(root / "captured"), *extra],
                cwd=str(root), env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=150,
            )

        assert_true(shots("--sizes", "wide").returncode == 2, "A malformed size is a usage error")
        unknown = shots("--states", "ready,nowhere")
        assert_true(unknown.returncode == 2 and "unknown state 'nowhere'" in unknown.stderr, "An unknown state must be named: %s" % unknown.stderr)
        missing = shots("--browser", str(root / "no-such-browser"))
        assert_true(missing.returncode == 3 and "Cannot capture" in missing.stderr, "A missing browser must exit 3 with a plain reason")
        no_run = shots("--production")
        assert_true(no_run.returncode == 2 and "no production.run" in no_run.stderr, "Capturing production needs a recorded way to reach it: %s" % no_run.stderr)
        sandbox_flag: List[str] = []
        selection = ("--states", "ready,empty", "--sizes", "390x844", "--data", "worst", "--json")
        captured = shots(*selection)
        if captured.returncode == 3:
            sandbox_flag = ["--no-sandbox"]
            captured = shots(*selection, *sandbox_flag)
        can_capture = captured.returncode != 3
        if not can_capture:
            shots_note = "browser capture not exercised (no usable Chrome or Edge here)"
        else:
            assert_true(captured.returncode == 0, "shots failed: %s" % captured.stderr)
            taken = json.loads(captured.stdout)
            names = [shot["file"] for shot in taken["shots"]]
            assert_true(names == ["ready_worst_390.png", "empty_worst_390.png"], "Screenshot names must identify state, data and width: %s" % names)
            assert_true(all(shot["rendered"] == [390, 844] and shot["url"].startswith("index.html?state=") for shot in taken["shots"]), "Screenshots must match the requested viewport: %s" % taken["shots"])
            assert_true(taken["side"] == "prototype" and taken["sheets"] == ["sheet-1.png"] and (root / "captured" / "sheet-1.png").stat().st_size > 0 and (root / "captured" / "shots.json").is_file(), "Contact sheet or shots.json missing")
            shots_note = "browser capture of prototype and of a running product from the contract, with contact sheets"

        # `run` records how a side of a surface is reached; a malformed one is a contract error.
        run_contract = json.loads((project / "ui-contract.json").read_text(encoding="utf-8"))
        for bad in ({"baseUrl": "localhost:5173", "states": {"ready": "/"}}, {"baseUrl": "http://127.0.0.1:5173", "states": {}}, {"baseUrl": "http://127.0.0.1:5173", "states": {"Ready!": "orders"}}):
            run_contract["surfaces"][0]["production"]["run"] = bad
            assert_true(any("production.run" in message for message in validate_contract(run_contract, project, "draft")), "A malformed run record must be rejected: %s" % bad)

        # A project-local, uncommitted install of the skill is not a design-scope violation.
        repo = root / "scope-repo"
        init_repo(repo)
        write(repo / "README.md", "base\n")
        git(repo, "add", "-A")
        git(repo, "commit", "-m", "base")
        installed = repo / ".agents" / "skills" / "prototype-first-ui"
        shutil.copytree(SKILL, installed, ignore=shutil.ignore_patterns(".git", "__pycache__", "*.pyc", "tests", "evals"))
        scope = [PYTHON, str(installed / "scripts" / "validate_workflow.py"), "design-scope", "--repo", str(repo)]
        run(scope)
        write(repo / "src" / "app.ts", "export const changed = true;\n")
        assert_true(".agents" not in run_fail(scope).stderr and "src/app.ts" in run_fail(scope).stderr, "Only production paths may violate design scope")

        write(
            root / "designs" / "explore" / "index.html",
            '<!doctype html><html lang="en" data-fixtures="demo worst one"><head><title>Explore</title></head><body><main>'
            '<section data-variant-view="quiet"><div data-state-view="ready"></div></section>'
            '<section data-variant-view="dense" hidden><div data-state-view="ready"></div></section>'
            "</main></body></html>\n",
        )
        process = subprocess.Popen(
            [PYTHON, "-u", str(PFUI), "serve", str(root / "designs"), "--port", "0"],
            env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        )
        try:
            port = read_server_port(process)
            base = "http://127.0.0.1:%d" % port
            code, body = http_status(base + "/__pfui/manifest.json")
            manifest = json.loads(body.decode("utf-8"))
            pages = {page["path"]: page for page in manifest["pages"]}
            assert_true(code == 200 and pages["orders/index.html"]["states"] == ["ready", "loading", "empty", "error"], "Manifest states wrong")
            assert_true(pages["orders/index.html"]["fixtures"] == ["demo", "worst"] and pages["orders/index.html"]["variants"] == [], "Manifest data sets wrong")
            explore = pages["explore/index.html"]
            assert_true(explore["variants"] == ["quiet", "dense"] and explore["states"] == ["ready"] and explore["fixtures"] == ["demo", "worst", "one"], "Manifest variants wrong: %s" % explore)
            assert_true(all("slides" not in page and page["kind"] == "page" for page in manifest["pages"]), "Deck detection must be gone")
            code, body = http_status(base + "/__pfui/review.html")
            assert_true(code == 200 and b'id="app"' in body and b"review-stage.js" in body, "The review workbench page is not served")
            assert_true(http_status(base + "/orders/index.html?state=empty")[0] == 200, "Prototype not served")
            assert_true(http_status(base + "/__pfui/unknown")[0] == 404, "Unknown internal route must 404")
            if can_capture:
                # The served prototype stands in for a running product reached through production.run.
                run_contract["surfaces"][0]["production"]["run"] = {
                    "start": "pnpm dev",
                    "baseUrl": base,
                    "states": {"ready_demo": "/orders/index.html?state=ready&data=demo", "empty_demo": "/orders/index.html?state=empty&data=demo"},
                }
                write_json(project / "ui-contract.json", run_contract)
                assert_true(not validate_contract(run_contract, project, "draft"), "A well-formed run record must validate")
                produced = shots("--production", "--sizes", "390x844", "--json", *sandbox_flag)
                assert_true(produced.returncode == 0, "Capturing production failed: %s" % produced.stderr)
                result = json.loads(produced.stdout)
                assert_true(result["side"] == "production" and [shot["file"] for shot in result["shots"]] == ["ready_demo_390.png", "empty_demo_390.png"], "Production screenshots must carry the prototype's names: %s" % result["shots"])
                assert_true("ready_worst" in result["unmapped"] and "ready_demo" not in result["unmapped"], "States with no production URL must be listed as unmapped: %s" % result["unmapped"])
                run_contract["surfaces"][0]["production"]["run"]["baseUrl"] = "http://192.0.2.1:9"
                write_json(project / "ui-contract.json", run_contract)
                remote = shots("--production", *sandbox_flag)
                assert_true(remote.returncode == 2 and "--allow-remote" in remote.stderr, "A host off this machine needs an explicit flag: %s" % remote.stderr)
                run_contract["surfaces"][0]["production"]["run"]["baseUrl"] = "http://127.0.0.1:9"
                write_json(project / "ui-contract.json", run_contract)
                down = shots("--production", *sandbox_flag)
                assert_true(down.returncode == 3 and "Start it with `pnpm dev`" in down.stderr, "A product that is not running must be named with its start command: %s" % down.stderr)
            assert_true(http_status(base + "/%2e%2e/%2e%2e/pfui.json")[0] == 404, "Traversal must not escape the root")
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
    return "doctor/status JSON, init contract and non-overwrite rules, the four stops in order, screenshot pairs, shots usage and missing-browser exits, %s, gate passthrough, stale token detection, token path defaults, review/contract consistency, project-local install scope, lint passthrough and localhost serve (manifest, harness, traversal) passed." % shots_note


def pfui_cmd(*args: str, cwd: Path, expect: int = 0) -> subprocess.CompletedProcess[str]:
    return run([PYTHON, str(PFUI), *args], cwd=cwd, expect=expect)


def said(result: subprocess.CompletedProcess[str]) -> str:
    return result.stdout + result.stderr


def read_json(path: Path) -> Dict[str, object]:
    return json.loads(path.read_text(encoding="utf-8"))


def check_sections(root: Path, where: str) -> Dict[str, Dict[str, object]]:
    report = subprocess.run([PYTHON, str(PFUI), "check", where, "--json"], cwd=str(root), env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False, timeout=45)
    return {section["kind"]: section for section in json.loads(report.stdout)["sections"]}


def start_review_project(root: Path, slug: str = "ledger", name: str = "Ledger Desk") -> Path:
    """A standard-rigor project with its starter slots filled and nothing confirmed yet."""
    pfui_cmd("init", "app", "--name", name, "--slug", slug, cwd=root)
    project = root / "designs" / slug
    fill_slots(project)
    return project


def write_brief(project: Path) -> None:
    brief = project / "brief.md"
    write(brief, brief.read_text(encoding="utf-8").replace("_Not written yet._", "Bookkeepers reconcile invoices every morning."))


def pass_first_stops(root: Path, project: Path) -> None:
    where = project.relative_to(root).as_posix()
    write_brief(project)
    pfui_cmd("stop", where, "brief", "--evidence", "Yes, that is the brief.", cwd=root)
    pfui_cmd("stop", where, "direction", "--chosen", "quiet", "--evidence", "The quiet one.", cwd=root)
    pfui_cmd("brand", where, "--accent", "Keep the starter blue: the user chose it.", "--voice", "Plain and brief.", cwd=root)


def asset_status(root: Path, where: str, path: str) -> Tuple[Dict[str, object], Dict[str, object]]:
    status = json.loads(pfui_cmd("status", where, "--json", cwd=root).stdout)
    entry = status["projects"][0] if "projects" in status else status
    return entry, [asset for asset in entry["assets"] if asset["path"] == path][0]


def test_review_rounds() -> str:
    """The review workflow from the command line: stops in order, rounds, comments, decisions, rigor."""
    with tempfile.TemporaryDirectory(prefix="pfui-rounds-") as tmp:
        root = Path(tmp)
        project = start_review_project(root)
        where = "designs/ledger"
        config = read_json(project / "pfui.json")
        assert_true(config["schemaVersion"] == 2 and config["rigor"] == "standard" and config["stops"] == {"brief": None, "direction": None}, "init must write a v2 project record: %s" % config)
        assert_true(read_json(project / "review-log.json")["rounds"] == [] and (project / "brief.md").is_file(), "init must start an empty review log and a brief")

        # Nothing is presented before the brief is confirmed and a direction chosen.
        early = pfui_cmd("submit", where, "--asset", "system.html", "--note", "Language.", "--no-shots", cwd=root, expect=1)
        assert_true("brief and direction" in said(early) and read_json(project / "review-log.json")["rounds"] == [], "submit must wait for the first two stops: %s" % said(early))
        unwritten = pfui_cmd("stop", where, "brief", "--evidence", "ok", cwd=root, expect=1)
        assert_true("unwritten sections" in said(unwritten), "An unwritten brief cannot be confirmed: %s" % said(unwritten))
        write_brief(project)
        pfui_cmd("stop", where, "brief", "--evidence", "Yes, that is the brief.", cwd=root)
        half = pfui_cmd("submit", where, "--asset", "system.html", "--note", "Language.", "--no-shots", cwd=root, expect=1)
        assert_true("still open: direction" in said(half), "Only the open stop is named: %s" % said(half))
        pfui_cmd("stop", where, "direction", "--chosen", "quiet", "--evidence", "The quiet one.", cwd=root)
        config = read_json(project / "pfui.json")
        assert_true(config["stops"]["brief"] == "Yes, that is the brief." and config["chosenDirection"] == "quiet", "Stops must record the user's words: %s" % config)

        # The language is not shown in a colour nobody chose.
        undecided = pfui_cmd("submit", where, "--asset", "system.html", "--note", "Language.", "--no-shots", cwd=root, expect=1)
        assert_true("accent colour is undecided" in said(undecided) and "pfui.py brand" in said(undecided), "The language waits for the accent decision: %s" % said(undecided))
        pfui_cmd("brand", where, "--accent", "Their green, hue 150.", cwd=root)
        assert_true(read_json(project / "pfui.json")["brand"] == {"accent": "Their green, hue 150.", "voice": None}, "brand records the decision")

        # Round 1: the language, with a question for the reviewer.
        pfui_cmd("submit", where, "--asset", "system.html", "--note", "The language.", "--question", "Is the accent right?", "--no-shots", cwd=root)
        first = read_json(project / "review-log.json")["rounds"][0]
        assert_true(first["n"] == 1 and first["assets"] == ["system.html"] and first["questions"] == ["Is the accent right?"] and not first.get("changes"), "Round 1 is recorded as presented: %s" % first)
        entry, language = asset_status(root, where, "system.html")
        assert_true(language["status"] == "needs-review" and language["waitingOn"] == "user" and entry["round"] == 1, "A presented file waits for the user: %s" % language)

        # A reviewer comment blocks both the approval and the next round until it is answered.
        pfui_cmd("comment", where, "--text", "The accent is too loud.", "--asset", "system.html", cwd=root)
        blocked = pfui_cmd("approve", where, "--asset", "system.html", "--evidence", "ok", cwd=root, expect=1)
        assert_true("comment" in said(blocked) and asset_status(root, where, "system.html")[1]["status"] == "needs-review", "An open comment blocks approval: %s" % said(blocked))
        again = pfui_cmd("submit", where, "--asset", "system.html", "--note", "Again.", "--no-shots", cwd=root, expect=1)
        assert_true("c1" in said(again), "The next round names the comments still open: %s" % said(again))
        feedback = json.loads(pfui_cmd("feedback", where, "--json", cwd=root).stdout)
        items = feedback["items"] if isinstance(feedback, dict) else feedback
        assert_true(len(items) == 1 and items[0]["id"] == "c1" and items[0]["status"] == "open" and items[0]["source"] == "reviewer", "feedback lists what the reviewer asked: %s" % feedback)
        pfui_cmd("resolve", where, "c1", "--note", "Lowered the accent chroma.", cwd=root)
        item = read_json(project / "review-log.json")["items"][0]
        assert_true(item["status"] == "addressed" and item["reply"] == "Lowered the accent chroma.", "resolve records the reply: %s" % item)

        # A file edited after it was presented is not the file the user saw.
        page = project / "system.html"
        write(page, page.read_text(encoding="utf-8").replace("</body>", "<!-- lowered accent --></body>"))
        stale = pfui_cmd("approve", where, "--asset", "system.html", "--evidence", "ok", cwd=root, expect=1)
        assert_true("changed" in said(stale), "Approval of a file changed since it was presented is refused: %s" % said(stale))
        pfui_cmd("submit", where, "--asset", "system.html", "--note", "Accent lowered.", "--no-shots", cwd=root)
        second = read_json(project / "review-log.json")["rounds"][1]
        assert_true(second["n"] == 2 and second["changes"]["since"] == 1 and "system.html" in second["changes"]["files"]["changed"], "Round 2 names what changed since round 1: %s" % second)
        pfui_cmd("approve", where, "--asset", "system.html", "--evidence", "User: that is right.", cwd=root)
        log = read_json(project / "review-log.json")
        assert_true(log["items"][0]["status"] == "closed" and any(event["type"] == "approved" for event in log["events"]), "Approval closes answered comments and is logged: %s" % log["items"])

        # A screen, a requested change, a new screen.
        pfui_cmd("submit", where, "--asset", "index.html", "--note", "First screen.", "--no-shots", cwd=root)
        pfui_cmd("revise", where, "--asset", "index.html", "--evidence", "Rows are too tight.", cwd=root)
        record = {asset["path"]: asset for asset in read_json(project / "design-review.json")["assets"]}
        assert_true(record["index.html"]["status"] == "changes-requested" and record["system.html"]["status"] == "approved", "revise records the request: %s" % record)
        pfui_cmd("screen", "add", where, "invoice-detail", "--title", "Invoice detail", cwd=root)
        listed = said(pfui_cmd("screen", "list", where, cwd=root))
        assert_true((project / "invoice-detail.html").is_file() and "invoice-detail" in listed and "Invoice detail" in listed, "screen add creates and declares the page: %s" % listed)

        # Raising rigor adds the contract and leaves earlier approvals standing.
        pfui_cmd("rigor", where, "strict", cwd=root)
        assert_true(read_json(project / "pfui.json")["rigor"] == "strict" and (project / "ui-contract.json").is_file(), "rigor strict adds ui-contract.json")
        language = asset_status(root, where, "system.html")[1]
        assert_true(language["status"] == "approved" and language["approval"] == "current", "An approval taken before the contract existed still stands: %s" % language)
        sections = check_sections(root, where)
        assert_true("project" in sections and "log" in sections and not sections["log"]["errors"] and not sections["project"]["errors"], "check validates pfui.json and review-log.json: %s" % list(sections))

        # A hand edit of the approval record is noticed.
        review = read_json(project / "design-review.json")
        for asset in review["assets"]:
            if asset["path"] == "index.html":
                asset["status"] = "approved"
                asset["approvalEvidence"] = "edited by hand"
        write_json(project / "design-review.json", review)
        section = check_sections(root, where)["review"]
        assert_true(any("index.html" in message for message in list(section["warnings"]) + list(section["errors"]) + list(section["notes"])), "An approval the log never saw must be reported: %s" % section)

        # 5.x projects are upgraded by `migrate`, and --dry-run writes nothing.
        old = root / "designs" / "old"
        write(old / "index.html", '<!doctype html><html lang="en"><head><title>Old</title></head><body><main>Old</main></body></html>\n')
        write_json(old / "pfui.json", {"schemaVersion": 1, "name": "Old", "kind": "app", "platform": "web", "stops": {"brief": "ok", "direction": "ok"}})
        before = (old / "pfui.json").read_text(encoding="utf-8")
        dry = said(pfui_cmd("migrate", "designs", "--dry-run", cwd=root))
        assert_true("old" in dry and (old / "pfui.json").read_text(encoding="utf-8") == before and not (old / "review-log.json").exists(), "migrate --dry-run only reports: %s" % dry)
        pfui_cmd("migrate", "designs", cwd=root)
        upgraded = read_json(old / "pfui.json")
        assert_true(upgraded["schemaVersion"] == 2 and upgraded["rigor"] == "standard", "migrate upgrades a 5.x project: %s" % upgraded)
    return "Stops before rounds, unwritten brief, rounds with questions and file changes, comment blocking and reply, stale presentation, approval closing comments, revise, screen add, rigor raise keeping approvals, record checks, hand-edit warning and migrate passed."


def post_json(port: int, route: str, body: object, token: Optional[str], headers: Optional[Dict[str, str]] = None) -> Tuple[int, Dict[str, object]]:
    import http.client

    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=15)
    sent = {"Content-Type": "application/json"}
    if token is not None:
        sent["X-PFUI-Token"] = token
    sent.update(headers or {})
    try:
        connection.request("POST", route, json.dumps(body).encode("utf-8"), sent)
        response = connection.getresponse()
        raw = response.read()
        try:
            return response.status, json.loads(raw.decode("utf-8"))
        except ValueError:
            return response.status, {}
    finally:
        connection.close()


def workbench_strings() -> Dict[str, Dict[str, str]]:
    text = (SKILL / "assets" / "review" / "strings.js").read_text(encoding="utf-8")
    return json.loads(text[text.index("{"):text.rindex("}") + 1])


def measure_workbench(browser: str, base: str, profile: Path) -> Tuple[int, List[str]]:
    """Ask the workbench, in a real browser, whether its bars keep their own layout rules."""
    import html as html_module
    import re

    measured = 0
    failures: List[str] = []
    routes = ["#/", "#/p/ledger", "#/r/ledger/index.html?panel=1", "#/r/ledger/system.html?view=sheet"]
    for lang in ("en", "zh"):
        for width in (1440, 1024, 640):
            for route in routes:
                url = "%s/__pfui/?selfcheck=1&static=1&lang=%s&theme=%s%s" % (base, lang, "dark" if width == 1024 else "light", route)
                command = [browser, "--headless=new", "--disable-gpu", "--no-first-run", "--no-default-browser-check", "--user-data-dir=%s" % profile, "--window-size=%d,900" % width, "--virtual-time-budget=8000", "--dump-dom", url]
                if os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0:
                    command.insert(1, "--no-sandbox")
                try:
                    dumped = subprocess.run(command, env=BASE_ENV, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, check=False, timeout=90).stdout.decode("utf-8", "replace")
                except (OSError, subprocess.TimeoutExpired):
                    continue
                found = re.search(r'<pre id="selfcheck"[^>]*>(.*?)</pre>', dumped, re.S)
                if not found:
                    continue
                result = json.loads(html_module.unescape(found.group(1)))
                measured += 1
                if not result["ok"]:
                    failures.append("%s %d %s: %s" % (lang, width, route, "; ".join(result["problems"])))
    return measured, failures


def test_review_workbench() -> str:
    """The review workbench: its files, its text in both languages, and the server behind its buttons."""
    import http.client
    import re
    import threading

    workbench = SKILL / "assets" / "review"
    strings = workbench_strings()
    english, chinese = strings["en"], strings["zh"]
    assert_true(not [key for key in english if key not in chinese and not key.endswith(".one")] and not [key for key in chinese if key not in english], "Both languages must carry the same text keys")
    source = "\n".join((workbench / name).read_text(encoding="utf-8") for name in ("review-core.js", "review-pages.js", "review-stage.js"))
    used = set(re.findall(r'\bt\("([^"]+)"\s*[,)]', source))
    counted = set(re.findall(r'\btn\("([^"]+)"', source))
    missing = sorted(key for key in used if key not in english) + sorted(key for key in counted if key + ".other" not in english or key + ".other" not in chinese)
    assert_true(not missing and len(used) > 150, "Text keys used by the workbench but not written: %s" % missing)
    assert_true(not re.search(r"<select\b", source) and "innerHTML" not in source, "The workbench builds its own menus and never writes HTML from text")
    styles = (workbench / "review.css").read_text(encoding="utf-8")
    assert_true("--control-h: 32px" in styles and re.search(r"\.bar \{[^}]*flex-wrap: nowrap", styles) is not None, "One control height and bars that never wrap are the layout's contract")

    with tempfile.TemporaryDirectory(prefix="pfui-workbench-") as tmp:
        root = Path(tmp)
        project = start_review_project(root)
        pass_first_stops(root, project)
        pfui_cmd("submit", "designs/ledger", "--asset", "system.html", "--note", "The language.", "--no-shots", cwd=root)
        second = start_review_project(root, "notes", "Notes Desk")
        write_brief(second)

        process = subprocess.Popen([PYTHON, "-u", str(PFUI), "serve", str(root / "designs"), "--port", "0"], env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            port = read_server_port(process)
            base = "http://127.0.0.1:%d" % port
            code, body = http_status(base + "/")
            assert_true(code == 200 and b'id="app"' in body, "A folder with no index.html opens the workbench")
            for name in ("review.html", "review.css", "strings.js", "review-core.js", "review-pages.js", "review-stage.js"):
                code, body = http_status(base + "/__pfui/" + name)
                assert_true(code == 200 and body == (workbench / name).read_bytes(), "The workbench file %s is not served as written" % name)
            for name in ("nothing.js", "sub/review.css", "..%2freview/review.css", "review.css.bak", "%2e%2e/%2e%2e/scripts/pfui.py"):
                assert_true(http_status(base + "/__pfui/" + name)[0] == 404, "Only the workbench's own files are served: %s" % name)

            manifest = json.loads(http_status(base + "/__pfui/manifest.json")[1].decode("utf-8"))
            token = manifest["session"]["token"]
            projects = {entry["path"]: entry for entry in manifest["projects"]}
            ledger = projects["ledger"]
            assert_true(manifest["schemaVersion"] == 2 and manifest["session"]["writable"] is True and len(token) >= 32, "The manifest carries the session")
            assert_true(ledger["briefState"] == "written" and ledger["stop"] == "language" and ledger["round"] == 1 and ledger["prefix"] == "ledger/" and ledger["stops"]["chosen"] == "quiet", "A project is listed with its stop and round: %s" % {key: ledger.get(key) for key in ("briefState", "stop", "round", "prefix", "stops")})
            assert_true(projects["notes"]["stop"] == "brief" and projects["notes"]["briefState"] == "written", "A written brief waits for the user: %s" % projects["notes"].get("stop"))

            # Nothing is written without this page's token, from another site, or under another host name.
            comment = {"project": "ledger", "text": "The accent is too loud.", "page": "system.html", "state": "ready", "width": 1280, "anchor": {"selector": "#language", "label": "Language", "point": [0.5, 0.5]}}
            assert_true(post_json(port, "/__pfui/api/comment", comment, None)[0] == 403, "A request without the token is refused")
            assert_true(post_json(port, "/__pfui/api/comment", comment, "0" * len(token))[0] == 403, "A request with a wrong token is refused")
            assert_true(post_json(port, "/__pfui/api/comment", comment, token, {"Origin": "http://evil.example"})[0] == 403, "A request from another site is refused")
            assert_true(post_json(port, "/__pfui/api/comment", comment, token, {"Host": "evil.example"})[0] == 403, "A request under another host name is refused")
            assert_true(read_json(project / "review-log.json")["items"] == [], "A refused request writes nothing")

            # The page hears about a change without asking.
            heard: List[str] = []
            stream = http.client.HTTPConnection("127.0.0.1", port, timeout=30)
            stream.request("GET", "/__pfui/events")
            events = stream.getresponse()

            def listen() -> None:
                try:
                    while True:
                        line = events.fp.readline()
                        if not line:
                            return
                        heard.append(line.decode("utf-8", "replace"))
                except (OSError, ValueError, AttributeError):
                    return

            threading.Thread(target=listen, daemon=True).start()

            def wait_for(test: Callable[[str], bool]) -> bool:
                deadline = time.time() + 12
                while time.time() < deadline:
                    if any(test(line) for line in list(heard)):
                        return True
                    time.sleep(0.1)
                return False

            code, answer = post_json(port, "/__pfui/api/comment", comment, token, {"Origin": base})
            assert_true(code == 200 and answer["ok"] and answer["result"]["id"] == "c1", "A comment from the workbench is recorded: %s" % answer)
            item = read_json(project / "review-log.json")["items"][0]
            assert_true(item["source"] == "reviewer" and item["page"] == "system.html" and item["anchor"]["selector"] == "#language" and item["width"] == 1280, "The comment keeps where it points: %s" % item)
            assert_true(wait_for(lambda line: '"records"' in line), "The event stream must announce the new comment: %s" % heard)
            write(project / "app.css", (project / "app.css").read_text(encoding="utf-8") + "\n/* touched */\n")
            assert_true(wait_for(lambda line: '"change"' in line and "ledger/app.css" in line), "The event stream must announce a changed file: %s" % heard)
            stream.close()

            detail = json.loads(http_status(base + "/__pfui/api/project?path=ledger")[1].decode("utf-8"))
            assert_true(detail["brief"]["state"] == "written" and len(detail["rounds"]) == 1 and detail["items"][0]["id"] == "c1", "The project's rounds, comments and brief are read in one request")
            assert_true(http_status(base + "/__pfui/api/project?path=nowhere")[0] == 404, "An unknown project is a 404")

            # The same rules as the command line: an open comment blocks the approval.
            decision = {"project": "ledger", "decision": "approved", "assets": ["system.html"], "words": "Looks right."}
            code, answer = post_json(port, "/__pfui/api/decision", decision, token)
            assert_true(code == 409 and not answer["ok"] and any("comment" in reason for reason in answer["errors"]), "Approval with an open comment is refused with the reason: %s" % answer)
            code, answer = post_json(port, "/__pfui/api/item", {"project": "ledger", "id": "c1", "action": "delete"}, token)
            assert_true(code == 200, "The reviewer may delete an unanswered comment of their own: %s" % answer)
            # The touched stylesheet is loaded by the presented page, so the page is no longer what was shown.
            code, answer = post_json(port, "/__pfui/api/decision", decision, token)
            assert_true(code == 409 and any("changed" in reason for reason in answer["errors"]), "A file changed since it was presented cannot be approved from the workbench either: %s" % answer)
            pfui_cmd("submit", "designs/ledger", "--asset", "system.html", "--note", "Touched.", "--no-shots", cwd=root)
            code, answer = post_json(port, "/__pfui/api/decision", decision, token)
            approved = [asset for asset in read_json(project / "design-review.json")["assets"] if asset["path"] == "system.html"][0]
            assert_true(code == 200 and approved["status"] == "approved" and str(approved["approvalEvidence"]).startswith("Approved in the review workbench, round 2 on ") and str(approved["approvalEvidence"]).endswith(": Looks right."), "A workbench approval records where and when it was given: %s %s" % (answer, approved))
            code, answer = post_json(port, "/__pfui/api/decision", {"project": "ledger", "decision": "approved", "assets": []}, token)
            assert_true(code == 409, "An approval names its files")

            # Stops are confirmed in the workbench in the user's own words.
            code, answer = post_json(port, "/__pfui/api/stop", {"project": "notes", "stop": "direction", "chosen": "dense"}, token)
            assert_true(code == 409, "A direction cannot be chosen before the brief is confirmed: %s" % answer)
            code, answer = post_json(port, "/__pfui/api/stop", {"project": "notes", "stop": "brief", "words": "Yes."}, token)
            confirmed = read_json(second / "pfui.json")["stops"]["brief"]
            assert_true(code == 200 and str(confirmed).startswith("Confirmed in the review workbench on ") and str(confirmed).endswith(": Yes."), "The brief is confirmed with a dated record: %s" % confirmed)
            code, answer = post_json(port, "/__pfui/api/stop", {"project": "notes", "stop": "direction", "chosen": "dense"}, token)
            assert_true(code == 200 and read_json(second / "pfui.json")["chosenDirection"] == "dense", "The chosen direction is recorded: %s" % answer)
            assert_true(post_json(port, "/__pfui/api/unknown", {"project": "notes"}, token)[0] == 404 and post_json(port, "/__pfui/api/comment", {"project": "nowhere", "text": "x"}, token)[0] == 404, "Unknown actions and projects are refused")

            # In a real browser every control in every bar has one height and one centre line.
            if str(SCRIPTS) not in sys.path:
                sys.path.insert(0, str(SCRIPTS))
            import pfui as pfui_module  # noqa: PLC0415 - only this test needs the browser lookup

            browser = pfui_module.capture_browser(None)
            if browser is None:
                layout_note = "bar alignment not measured (no usable Chrome or Edge here)"
            else:
                measured, failures = measure_workbench(browser, base, root / "browser-profile")
                assert_true(not failures, "Workbench bars are misaligned or clipped:\n%s" % "\n".join(failures))
                layout_note = ("bar alignment measured in a browser on %d view, language and width combinations" % measured) if measured else "bar alignment not measured (the browser did not render the page)"
        finally:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()

        quiet = subprocess.Popen([PYTHON, "-u", str(PFUI), "serve", str(root / "designs"), "--port", "0", "--read-only"], env=BASE_ENV, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        try:
            port = read_server_port(quiet)
            manifest = json.loads(http_status("http://127.0.0.1:%d/__pfui/manifest.json" % port)[1].decode("utf-8"))
            code, answer = post_json(port, "/__pfui/api/comment", {"project": "ledger", "text": "x"}, manifest["session"]["token"])
            assert_true(manifest["session"]["writable"] is False and code == 403 and "read-only" in answer["errors"][0], "A read-only preview accepts nothing: %s" % answer)
        finally:
            quiet.terminate()
            try:
                quiet.wait(timeout=10)
            except subprocess.TimeoutExpired:
                quiet.kill()
    return "Text keys in both languages, workbench files and nothing else under /__pfui/, session token, origin and host checks, event stream for records and files, comments with anchors, approval rules and evidence, stops, read-only mode passed; %s." % layout_note


def test_project_decisions() -> str:
    """What a starter cannot decide: taste answers, the accent, keeping copies of the system in step, and the interaction kit."""
    with tempfile.TemporaryDirectory(prefix="pfui-decisions-") as tmp:
        root = Path(tmp)
        pfui_cmd("init", "system", "--name", "Harbor", cwd=root)
        project = start_review_project(root, "orders", "Harbor Orders")
        where = "designs/orders"
        config = read_json(project / "pfui.json")
        assert_true(config["brand"] == {"accent": None, "voice": None} and config["system"]["files"] == ["styles/tokens.css", "styles/base.css", "styles/params.js", "styles/kit.js"], "init leaves the brand open and copies the kit: %s" % config)
        entry = (project / "index.html").read_text(encoding="utf-8")
        spec = (project / "system.html").read_text(encoding="utf-8")
        assert_true('src="styles/kit.js"' in entry and 'src="styles/kit.js"' in spec and (project / "styles" / "kit.js").read_bytes() == (SKILL / "assets" / "starter" / "system" / "kit.js").read_bytes(), "Prototype pages load their own copy of the interaction kit")
        kit = (project / "styles" / "kit.js").read_text(encoding="utf-8")
        assert_true(all(name in kit for name in ("data-kit-open", "data-kit-close", "data-kit-toggle", "data-kit-goto", "data-kit-toast", "data-kit-pending", "data-kit-tabs")) and "{{" not in kit.split("*/")[0], "The kit documents its attributes and holds no slot marker of its own")
        assert_true(".slot {" in (project / "styles" / "base.css").read_text(encoding="utf-8"), "Unfilled copy has a placeholder style")

        # Taste questions: asked once, answered in the user's words, kept beside the projects.
        asked = json.loads(pfui_cmd("calibrate", where, "--json", cwd=root).stdout)
        assert_true([item["axis"] for item in asked["questions"]] == ["density", "emphasis", "shape", "colour", "motion", "type"] and all(len(item["options"]) == 2 and item["answer"] is None for item in asked["questions"]), "calibrate lists six either/or questions: %s" % asked)
        assert_true(pfui_cmd("calibrate", where, "--answer", "density=huge", cwd=root, expect=2).stderr.count("airy or dense") == 1, "An answer is one of the two options")
        answered = said(pfui_cmd("calibrate", where, "--answer", "density=dense", "--answer", "shape=other: square cards, round buttons", "--words", "I want everything at once", cwd=root))
        taste = (root / "designs" / "taste.md").read_text(encoding="utf-8")
        assert_true(read_json(project / "pfui.json")["calibration"] == {"density": "dense", "shape": "other: square cards, round buttons"} and "Still open: emphasis, colour, motion, type" in answered, "Answers are kept in pfui.json: %s" % answered)
        assert_true("| Harbor Orders, taste questions | density: More at once, tighter; less scrolling |" in taste and "I want everything at once" in taste and taste.count("## Decisions") == 1, "Answers are added to designs/taste.md: %s" % taste)

        # A new accent is applied at the system, checked, and reaches a project only on request.
        tokens = root / "designs" / "system" / "tokens.json"
        before = read_json(tokens)["color"]["blue"]["600"]["$value"]
        preview = pfui_cmd("tokens", "accent", "--hue", "300", "--dry-run", cwd=root)
        assert_true(read_json(tokens)["color"]["blue"]["600"]["$value"] == before and "Would re-colour" in preview.stdout, "accent --dry-run writes nothing")
        applied = pfui_cmd("tokens", "accent", "--hue", "300", cwd=root)
        after = read_json(tokens)["color"]["blue"]["600"]["$value"]
        assert_true(after != before and after.lower() in (root / "designs" / "system" / "tokens.css").read_text(encoding="utf-8").lower() and "declared contrast checks still pass" in applied.stdout, "accent re-colours the ramp and rebuilds the CSS: %s" % applied.stdout)
        failing = pfui_cmd("tokens", "accent", "--hue", "145", "--chroma", "0.14", cwd=root, expect=1)
        assert_true("FAIL" in failing.stderr and "no longer hold" in failing.stderr, "A hue that breaks a declared pair is reported with the pair: %s" % failing.stderr)
        pfui_cmd("tokens", "accent", "--hue", "300", cwd=root)
        copied = project / "styles" / "tokens.css"
        stale = copied.read_text(encoding="utf-8")
        dry = pfui_cmd("tokens", "sync", where, "--dry-run", cwd=root)
        assert_true("would update  designs/orders/styles/tokens.css" in dry.stdout and copied.read_text(encoding="utf-8") == stale, "sync --dry-run names the files and writes nothing: %s" % dry.stdout)
        synced = pfui_cmd("tokens", "sync", where, cwd=root)
        assert_true(after.lower() in copied.read_text(encoding="utf-8").lower() and read_json(project / "pfui.json")["system"]["source"] == "designs/system" and "updated  designs/orders/styles/tokens.css" in synced.stdout, "sync copies the changed styles: %s" % synced.stdout)
        assert_true("is current with" in pfui_cmd("tokens", "sync", where, cwd=root).stdout, "A second sync has nothing to do")

        # An approval given on the old styles does not survive the new ones.
        pass_first_stops(root, project)
        pfui_cmd("submit", where, "--asset", "system.html", "--note", "Language.", "--no-shots", cwd=root)
        pfui_cmd("approve", where, "--asset", "system.html", "--evidence", "Approved.", cwd=root)
        pfui_cmd("tokens", "accent", "--hue", "25", cwd=root)
        resynced = pfui_cmd("tokens", "sync", where, cwd=root)
        assert_true("no longer what was approved: system.html" in resynced.stdout and asset_status(root, where, "system.html")[1]["approval"] == "changed", "sync names the approvals the new styles undo: %s" % resynced.stdout)

        # A design system written before the kit existed still works as a source.
        (root / "designs" / "system" / "kit.js").unlink()
        older = start_review_project(root, "returns", "Harbor Returns")
        assert_true(read_json(older / "pfui.json")["system"]["source"] == "designs/system" and (older / "styles" / "kit.js").is_file(), "A system folder without kit.js is still the source, with the starter's kit")

        # Brand decisions stay visible until both are made.
        warned = check_sections(root, "designs/returns")["stops"]
        assert_true(not any("brand" in message for message in warned["warnings"]), "Brand decisions are not due before the language: %s" % warned)
        pfui_cmd("brand", where, "--accent", "Red, hue 25.", cwd=root)
        reminded = check_sections(root, where)["stops"]
        assert_true(any("brand decisions still open: voice" in message for message in reminded["warnings"]) or read_json(project / "pfui.json")["brand"]["voice"], "check reminds of an open brand decision: %s" % reminded)
    return "Open brand decisions, the kit and placeholder style in scaffolds, six taste questions with answers kept in pfui.json and taste.md, accent re-colouring with contrast report, dry runs, style sync with stale approvals named, and an older system as source passed."


def write_png(path: Path, width: int, height: int, colour: Tuple[int, int, int]) -> None:
    import struct
    import zlib

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)

    rows = b"".join(b"\x00" + bytes(colour) * width for _ in range(height))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def websocket_echo_server() -> Tuple[object, int]:
    """A one-connection WebSocket server that answers each text message the hard way: a ping, then the text in two fragments."""
    import base64
    import hashlib
    import socket
    import struct
    import threading

    listener = socket.socket()
    listener.bind(("127.0.0.1", 0))
    listener.listen(1)

    def frame(opcode: int, payload: bytes, final: bool = True) -> bytes:
        head = bytes([(0x80 if final else 0) | opcode])
        if len(payload) < 126:
            head += bytes([len(payload)])
        elif len(payload) < 65536:
            head += bytes([126]) + struct.pack("!H", len(payload))
        else:
            head += bytes([127]) + struct.pack("!Q", len(payload))
        return head + payload

    def take(conn: socket.socket, count: int) -> bytes:
        data = b""
        while len(data) < count:
            chunk = conn.recv(count - len(data))
            if not chunk:
                raise OSError("closed")
            data += chunk
        return data

    def serve() -> None:
        conn, _ = listener.accept()
        with conn:
            request = b""
            while b"\r\n\r\n" not in request:
                request += conn.recv(4096)
            key = [line.split(":", 1)[1].strip() for line in request.decode("latin-1").split("\r\n") if line.lower().startswith("sec-websocket-key")][0]
            accept = base64.b64encode(hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()).decode("ascii")
            conn.sendall(("HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n" % accept).encode("ascii"))
            try:
                while True:
                    first, second = take(conn, 2)
                    length = second & 0x7F
                    if length == 126:
                        length = struct.unpack("!H", take(conn, 2))[0]
                    elif length == 127:
                        length = struct.unpack("!Q", take(conn, 8))[0]
                    if not second & 0x80:
                        return  # a client must mask; an unmasked frame ends the test connection
                    mask = take(conn, 4)
                    payload = bytes(byte ^ mask[index % 4] for index, byte in enumerate(take(conn, length)))
                    if first & 0x0F == 0x8:
                        return
                    if first & 0x0F == 0x1:
                        half = len(payload) // 2
                        conn.sendall(frame(0x9, b"ping") + frame(0x1, payload[:half], final=False) + frame(0x0, payload[half:]))
            except OSError:
                return

    threading.Thread(target=serve, daemon=True).start()
    return listener, listener.getsockname()[1]


def test_rendered_probe() -> str:
    """Measuring the rendered page, the one-answer verify, the offline review, and the limit on prototype-to-product difference."""
    sys.path.insert(0, str(SKILL / "scripts"))
    import pfui as pfui_module
    import pfui_capture

    # The protocol client on its own: masking, the three length forms, fragments and a ping in the middle.
    listener, port = websocket_echo_server()
    try:
        client = pfui_capture.WebSocket("ws://127.0.0.1:%d/devtools" % port, timeout=10)
        for text in ("short", "m" * 300, "\u8bc4\u5ba1" + "l" * 70000):
            client.send(text)
            assert_true(client.receive(10) == text, "A %d-character message comes back whole" % len(text))
        assert_true(client.receive(0.2) is None, "No message is not an error")
        client.close()
    finally:
        listener.close()
    try:
        pfui_capture.WebSocket("ws://example.invalid:9222/devtools")
        raise AssertionError("The client must refuse an address that is not on this machine")
    except pfui_capture.CaptureError:
        pass

    with tempfile.TemporaryDirectory(prefix="pfui-probe-") as tmp:
        root = Path(tmp)
        project = start_review_project(root)
        where = "designs/ledger"
        pass_first_stops(root, project)

        # Without a browser the answer is "not measured", never "fine".
        blind = pfui_cmd("probe", where, "--browser", str(root / "no-such-browser"), cwd=root, expect=3)
        assert_true("Cannot probe" in blind.stderr and "stays unmeasured" in blind.stderr, "A missing browser is reported as unmeasured: %s" % blind.stderr)
        assert_true("belong to one page" in pfui_cmd("probe", where, "--states", "ready", cwd=root, expect=2).stderr, "States are narrowed for one named page")
        assert_true("no page nope.html" in pfui_cmd("probe", where, "--page", "nope.html", cwd=root, expect=2).stderr, "An unknown page is named")
        unseen = pfui_cmd("verify", where, "--browser", str(root / "no-such-browser"), cwd=root, expect=3)
        assert_true("Rendered pages not measured" in unseen.stderr and "verify designs/ledger: not passed" in unseen.stdout, "verify does not pass on static checks alone unless told to: %s" % said(unseen))
        static = pfui_cmd("verify", where, "--no-probe", cwd=root)
        assert_true("Rendered pages not measured (--no-probe)" in static.stdout and "verify designs/ledger: passed" in static.stdout, "verify --no-probe accepts the static checks: %s" % static.stdout)
        every = json.loads(pfui_cmd("verify", "designs", "--no-probe", "--json", cwd=root).stdout)
        assert_true(every["passed"] is True and len(every["projects"]) == 1 and every["projects"][0]["probeSkipped"] == "--no-probe", "verify takes a folder of projects")
        assert_true("no design project" in pfui_cmd("verify", "designs/ledger/styles", cwd=root, expect=2).stderr, "verify names a folder with no project in it")

        # The offline review: the workbench, the files and the records in one folder, with nothing to write to.
        pfui_cmd("submit", where, "--asset", "system.html", "--note", "Language.", "--no-shots", cwd=root)
        pfui_cmd("comment", where, "--asset", "system.html", "--text", "Closing tag </script> in a comment must not break the page.", cwd=root)
        exported = pfui_cmd("export", where, "--zip", cwd=root)
        out = project / "exports" / "review"
        page = (out / "index.html").read_text(encoding="utf-8")
        assert_true(page.count("window.PFUI_BUNDLE = ") == 1 and "</script> in a comment" not in page and "<\\/script> in a comment" in page, "The bundle is inlined and cannot end its own script element")
        bundle = json.loads(page.split("window.PFUI_BUNDLE = ", 1)[1].split(";</script>", 1)[0])
        assert_true(bundle["base"] == "files/" and bundle["manifest"]["root"] == "ledger" and bundle["manifest"]["session"] == {"token": None, "writable": False} and [entry["path"] for entry in bundle["manifest"]["projects"]] == ["ledger"], "The bundle describes one read-only project: %s" % bundle["manifest"]["projects"])
        assert_true(str(root) not in page and len(bundle["projects"]["ledger"]["items"]) == 1 and len(bundle["projects"]["ledger"]["rounds"]) == 1, "The bundle carries the records and no path of this machine")
        assert_true(all((out / name).is_file() for name in ("review.css", "strings.js", "review-core.js", "review-pages.js", "review-stage.js", "pfui-export.json", "files/ledger/index.html", "files/ledger/styles/tokens.css", "files/ledger/review-log.json")) and not (out / "files" / "ledger" / "exports").exists(), "The export holds the workbench and the project, and not itself")
        assert_true((project / "exports" / "review.zip").is_file() and "Read what it contains" in exported.stdout, "export --zip writes the archive and says what it holds")
        pfui_cmd("export", where, cwd=root)
        foreign = root / "elsewhere"
        write(foreign / "keep.txt", "mine\n")
        assert_true("not an earlier export" in pfui_cmd("export", where, "--out", str(foreign), cwd=root, expect=2).stderr and (foreign / "keep.txt").is_file(), "export never replaces a folder it did not write")
        assert_true("outside the project" in pfui_cmd("export", where, "--out", str(project / "styles" / "x"), cwd=root, expect=2).stderr, "export does not write among the project's own files")
        assert_true("exports/" not in pfui_cmd("status", where, "--json", cwd=root).stdout, "An export is not read back as part of the project")

        # compare --fail-over turns the measurement into a pass or fail.
        left, right = root / "shots-a", root / "shots-b"
        write_png(left / "page_390.png", 40, 40, (255, 255, 255))
        write_png(right / "page_390.png", 40, 40, (255, 255, 255))
        pfui_cmd("compare", str(left), str(right), "--out", str(root / "same.html"), "--fail-over", "0", cwd=root)
        write_png(right / "page_390.png", 40, 40, (0, 0, 0))
        over = pfui_cmd("compare", str(left), str(right), "--out", str(root / "differ.html"), "--fail-over", "5", cwd=root, expect=1)
        assert_true("Over the limit of 5.0%: page_390.png" in over.stderr, "A pair over the limit fails: %s" % over.stderr)
        pfui_cmd("compare", str(left), str(right), "--out", str(root / "differ.html"), cwd=root)
        write_png(left / "only_390.png", 40, 40, (255, 255, 255))
        write_png(right / "page_390.png", 40, 40, (255, 255, 255))
        alone = pfui_cmd("compare", str(left), str(right), "--out", str(root / "alone.html"), "--fail-over", "5", cwd=root, expect=1)
        assert_true("only_390.png (no partner)" in alone.stderr, "A screenshot with no partner fails under a limit: %s" % alone.stderr)

        browser = pfui_module.capture_browser(None)
        if browser is None:
            return "WebSocket client, unmeasured-is-not-fine, verify, offline export and compare --fail-over passed. No Chrome or Edge here: the rendered probe itself was not run."

        # A clean starter measures clean.
        clean = json.loads(pfui_cmd("probe", where, "--json", cwd=root).stdout)
        assert_true(clean["findings"] == [] and clean["failed"] == [] and clean["addresses"] >= 10 and clean["complete"] is True, "The starter has nothing to report at either size: %s" % clean["findings"])

        # Five defects a static rule cannot see, in one state of one page.
        entry = project / "index.html"
        original = entry.read_text(encoding="utf-8")
        marker = '<div class="stack" id="ready-content">'
        assert_true(original.count(marker) == 1, "The starter's ready state is where the test plants its defects")
        defects = (
            marker
            + '<div id="too-wide" style="width: 900px; height: 8px"></div>'
            + '<p id="cut" style="width: 80px; overflow: hidden; white-space: nowrap">Reconciliation of the quarterly ledger</p>'
            + '<p id="dots" style="width: 80px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis">Reconciliation of the quarterly ledger</p>'
            + '<span><button type="button" id="tiny-a" style="all: unset; width: 14px; height: 14px">a</button><button type="button" id="tiny-b" style="all: unset; width: 14px; height: 14px">b</button></span>'
            + '<p><button type="button" id="lone" style="all: unset; display: inline-block; width: 14px; height: 14px; margin: 40px">c</button></p>'
            + '<label id="tick" style="display: inline-flex; min-height: 32px; align-items: center; gap: 8px"><input type="checkbox" style="width: 14px; height: 14px"> Reconciled</label>'
            + '<img id="gone" src="missing.png" alt="Scan of the invoice" width="40" height="40">'
            + '<script>setTimeout(function () { throw new Error("ledger total is not a number"); }, 0);</script>'
        )
        write(entry, original.replace(marker, defects))
        measured = pfui_cmd("probe", where, "--page", "index.html", "--json", cwd=root, expect=1)
        report = json.loads(measured.stdout)
        by_rule: Dict[str, List[Dict[str, object]]] = {}
        for finding in report["findings"]:
            by_rule.setdefault(finding["rule"], []).append(finding)
        assert_true(sorted(by_rule) == ["broken-image", "clipped-text", "page-overflow", "script-error", "small-target"], "Each planted defect is found by its rule: %s" % sorted(by_rule))
        assert_true([item["selector"] for item in by_rule["page-overflow"]] == ["#too-wide"] and by_rule["page-overflow"][0]["severity"] == "p1" and {where_["width"] for where_ in by_rule["page-overflow"][0]["seen"]} == {390}, "The element wider than the phone is named, at the phone width only: %s" % by_rule["page-overflow"])
        assert_true([item["selector"] for item in by_rule["clipped-text"]] == ["#cut"], "Text cut off without an ellipsis is found; text that shows one is not: %s" % by_rule["clipped-text"])
        assert_true(sorted(item["selector"] for item in by_rule["small-target"]) == ["#tiny-a", "#tiny-b"], "Small controls fail only where another is close; a lone one and a checkbox with its label pass: %s" % by_rule["small-target"])
        assert_true(by_rule["broken-image"][0]["selector"] == "#gone" and by_rule["broken-image"][0]["label"] == "Scan of the invoice", "A missing image is named by its text alternative")
        assert_true("ledger total is not a number" in by_rule["script-error"][0]["detail"], "A script error carries its message: %s" % by_rule["script-error"])
        assert_true(all(where_["state"] == "ready" for item in report["findings"] if item["rule"] != "script-error" for where_ in item["seen"]) and not by_rule["page-overflow"][0]["everyState"], "Findings are tied to the state they show in")
        touch = json.loads(pfui_cmd("probe", where, "--page", "index.html", "--states", "ready", "--sizes", "390x844", "--target", "44", "--json", cwd=root, expect=1).stdout)
        assert_true(touch["complete"] is False and len([item for item in touch["findings"] if item["rule"] == "small-target"]) > 2, "--target raises the size a control must reach")

        # Recorded once, pinned to the element, and named again when it stops showing.
        recorded = pfui_cmd("probe", where, "--page", "index.html", "--record", cwd=root, expect=1)
        log = read_json(project / "review-log.json")
        probes = [item for item in log["items"] if item["source"] == "probe"]
        wide = [item for item in probes if item["rule"] == "page-overflow"][0]
        assert_true(len(probes) == len(report["findings"]) and "Recorded %d new finding(s)" % len(probes) in recorded.stdout, "Every finding is recorded: %s" % recorded.stdout)
        assert_true(wide["anchor"]["selector"] == "#too-wide" and wide["state"] == "ready" and wide["width"] == 390 and wide["severity"] == "p1" and wide["via"] == "probe" and wide["status"] == "open", "A recorded finding points at its element, state and width: %s" % wide)
        again = pfui_cmd("probe", where, "--page", "index.html", "--record", cwd=root, expect=1)
        assert_true("Recorded 0 new finding(s); %d already open" % len(probes) in again.stdout and len(read_json(project / "review-log.json")["items"]) == len(log["items"]), "A second run records nothing twice: %s" % again.stdout)
        failing = pfui_cmd("verify", where, cwd=root, expect=1)
        assert_true("page-overflow" in failing.stdout and "verify designs/ledger: not passed" in failing.stdout, "verify fails on a serious rendered finding: %s" % failing.stdout[-400:])
        write(entry, original)
        cleared = pfui_cmd("probe", where, "--record", cwd=root)
        assert_true("No longer measured: %s" % ", ".join(item["id"] for item in probes) in cleared.stdout and "pfui.py resolve designs/ledger" in cleared.stdout, "Findings that stopped showing are named for an answer, not closed silently: %s" % cleared.stdout)
        assert_true(all(item["status"] == "open" for item in read_json(project / "review-log.json")["items"] if item["source"] == "probe"), "Only an answer closes a finding")
        pfui_cmd("verify", where, cwd=root)

        # The driver itself: one browser, several pages, a screenshot, and a script's own error reported as such.
        import threading

        import pfui_serve

        server = pfui_serve.serve_folder(project.resolve(), 0, writable=False)[0]
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d/" % server.server_address[1]
        sandbox = not (os.name != "nt" and hasattr(os, "geteuid") and os.geteuid() == 0)
        try:
            with pfui_capture.Browser(browser, sandbox=sandbox) as driver:
                driver.resize(640, 480)
                assert_true(driver.open(base + "index.html?state=empty") == [] and driver.evaluate("window.innerWidth") == 640, "The viewport is the size asked for")
                assert_true(driver.open(base + "index.html?state=empty#top") == [], "Another fragment of the open page is not waited for as a load")
                assert_true(driver.screenshot(root / "driver.png") == (640, 480) and (root / "driver.png").read_bytes()[:8] == b"\x89PNG\r\n\x1a\n", "A screenshot is a PNG of the viewport")
                try:
                    driver.evaluate("nothingByThisName()")
                    raise AssertionError("A failing script must raise")
                except pfui_capture.CaptureError as problem:
                    assert_true("nothingByThisName" in str(problem), "The script's own error is passed on: %s" % problem)
            assert_true(driver.process is None and driver.socket is None, "Leaving the block closes the browser")
        finally:
            server.shutdown()
            server.server_close()
    return "WebSocket client, unmeasured-is-not-fine, verify over a folder, offline export, compare --fail-over, a clean starter, five planted defects found by rule with their exceptions, findings recorded once and named when gone, and the browser driver passed."


TESTS: List[tuple[str, Callable[[], str]]] = [
    ("content-audit", test_content_audit),
    ("project-scaffold", test_scaffold),
    ("workflow-gates", test_workflow_gate),
    ("approval-fingerprint", test_approval_fingerprint),
    ("package-validation", test_package_validation),
    ("javascript-syntax", test_javascript_syntax),
    ("design-tokens", test_design_tokens),
    ("design-lint", test_design_lint),
    ("starter-quality", test_starter_quality),
    ("pfui-cli", test_pfui_cli),
    ("review-rounds", test_review_rounds),
    ("review-workbench", test_review_workbench),
    ("project-decisions", test_project_decisions),
    ("rendered-probe", test_rendered_probe),
]


def run_named_case(name: str) -> tuple[str, str, float]:
    mapping = dict(TESTS)
    started = dt.datetime.now(dt.timezone.utc)
    try:
        detail = mapping[name]()
        status = "passed"
        print("PASS %s: %s" % (name, detail), flush=True)
    except Exception as exc:  # noqa: BLE001 - report the complete test failure
        status = "failed"
        detail = "%s: %s" % (type(exc).__name__, exc)
        print("FAIL %s: %s" % (name, detail), file=sys.stderr, flush=True)
        traceback.print_exc()
    duration = (dt.datetime.now(dt.timezone.utc) - started).total_seconds()
    return status, detail, round(duration, 3)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", choices=[name for name, _ in TESTS], required=True)
    parser.add_argument("--case-result")
    args = parser.parse_args()

    status, detail, duration = run_named_case(args.case)
    if args.case_result:
        write_json(
            Path(args.case_result).resolve(),
            {"name": args.case, "status": status, "detail": detail, "durationSeconds": duration},
        )
    return 0 if status == "passed" else 1


if __name__ == "__main__":
    raise SystemExit(main())
