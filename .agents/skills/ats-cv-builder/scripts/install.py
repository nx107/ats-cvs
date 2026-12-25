#!/usr/bin/env python3
"""Universal installer for the ats-cv-builder skill across popular AI agents & IDEs.

Zero external dependencies (Python 3.10+ stdlib only).

Examples:
  python3 .agents/skills/ats-cv-builder/scripts/install.py --list
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target hermes
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target openclaw
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target pi
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target claude-code
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target cursor --project /path/to/repo
  python3 .agents/skills/ats-cv-builder/scripts/install.py --all-detected --dry-run
  python3 .agents/skills/ats-cv-builder/scripts/install.py --target chat --print-prompt
"""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


SKILL_NAME = "ats-cv-builder"
SKILL_SRC = Path(__file__).resolve().parent.parent
REPO_ROOT = SKILL_SRC.parents[2]
INTEGRATIONS_DIR = REPO_ROOT / "integrations"


@dataclass(frozen=True)
class TargetSpec:
    key: str
    display_name: str
    kind: str  # "skill_dir" | "rule_and_skill" | "prompt"
    global_home: str | None  # Home directory relative to ~ used for auto-detection
    global_dest: str | None  # Relative to ~
    project_dest: str | None  # Relative to --project
    rule_src: str | None = None  # Filename under integrations/
    rule_project_dest: str | None = None  # Relative to --project
    notes: str = ""


TARGETS: dict[str, TargetSpec] = {
    "claude-code": TargetSpec(
        key="claude-code",
        display_name="Claude Code",
        kind="skill_dir",
        global_home=".claude",
        global_dest=".claude/skills/ats-cv-builder",
        project_dest=".claude/skills/ats-cv-builder",
        notes="Discovered automatically via ~/.claude/skills/ or <project>/.claude/skills/",
    ),
    "codex": TargetSpec(
        key="codex",
        display_name="OpenAI Codex CLI",
        kind="skill_dir",
        global_home=".codex",
        global_dest=".codex/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        notes="Discovered via ~/.codex/skills/ or <project>/.agents/skills/",
    ),
    "gemini": TargetSpec(
        key="gemini",
        display_name="Gemini CLI / Antigravity",
        kind="skill_dir",
        global_home=".gemini",
        global_dest=".gemini/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        notes="Discovered via ~/.gemini/skills/ or <project>/.agents/skills/",
    ),
    "antigravity": TargetSpec(
        key="antigravity",
        display_name="Antigravity (Global Config)",
        kind="skill_dir",
        global_home=".gemini/config",
        global_dest=".gemini/config/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        notes="Global Antigravity discovery path ~/.gemini/config/skills/",
    ),
    "hermes": TargetSpec(
        key="hermes",
        display_name="Hermes Agent",
        kind="skill_dir",
        global_home=".hermes",
        global_dest=".hermes/skills/ats-cv-builder",
        project_dest=".hermes/skills/ats-cv-builder",
        notes="Discovered via ~/.hermes/skills/ (run `hermes skills trust` for project-local skills)",
    ),
    "openclaw": TargetSpec(
        key="openclaw",
        display_name="OpenClaw",
        kind="skill_dir",
        global_home=".openclaw",
        global_dest=".openclaw/skills/ats-cv-builder",
        project_dest="skills/ats-cv-builder",
        notes="Discovered via ~/.openclaw/skills/ (verify with `openclaw skills list`)",
    ),
    "pi": TargetSpec(
        key="pi",
        display_name="Pi Coding Agent",
        kind="skill_dir",
        global_home=".pi",
        global_dest=".pi/agent/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        notes="Discovered via ~/.pi/agent/skills/ (invoke directly with `/skill:ats-cv-builder`)",
    ),
    "opencode": TargetSpec(
        key="opencode",
        display_name="OpenCode",
        kind="skill_dir",
        global_home=".config/opencode",
        global_dest=".config/opencode/skills/ats-cv-builder",
        project_dest=".opencode/skills/ats-cv-builder",
        notes="Discovered via ~/.config/opencode/skills/ or <project>/.opencode/skills/",
    ),
    "cursor": TargetSpec(
        key="cursor",
        display_name="Cursor",
        kind="rule_and_skill",
        global_home=".cursor",
        global_dest=".cursor/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        rule_src="cursor-rule.mdc",
        rule_project_dest=".cursor/rules/ats-cv-builder.mdc",
        notes="Installs skill package + .cursor/rules/ats-cv-builder.mdc when --project is set",
    ),
    "windsurf": TargetSpec(
        key="windsurf",
        display_name="Windsurf",
        kind="rule_and_skill",
        global_home=".codeium/windsurf",
        global_dest=".codeium/windsurf/skills/ats-cv-builder",
        project_dest=".agents/skills/ats-cv-builder",
        rule_src="windsurf-rule.md",
        rule_project_dest=".windsurf/rules/ats-cv-builder.md",
        notes="Installs skill package + .windsurf/rules/ats-cv-builder.md when --project is set",
    ),
    "copilot": TargetSpec(
        key="copilot",
        display_name="GitHub Copilot",
        kind="rule_and_skill",
        global_home=None,
        global_dest=None,
        project_dest=".github/skills/ats-cv-builder",
        rule_src="copilot-instructions.md",
        rule_project_dest=".github/copilot-instructions.md",
        notes="Project install: .github/skills/ats-cv-builder + .github/copilot-instructions.md",
    ),
    "cline": TargetSpec(
        key="cline",
        display_name="Cline",
        kind="rule_and_skill",
        global_home=None,
        global_dest=None,
        project_dest=".agents/skills/ats-cv-builder",
        rule_src="windsurf-rule.md",
        rule_project_dest=".clinerules/ats-cv-builder.md",
        notes="Project install: .clinerules/ats-cv-builder.md + .agents/skills/ats-cv-builder",
    ),
    "roo": TargetSpec(
        key="roo",
        display_name="Roo Code",
        kind="rule_and_skill",
        global_home=None,
        global_dest=None,
        project_dest=".agents/skills/ats-cv-builder",
        rule_src="windsurf-rule.md",
        rule_project_dest=".roo/rules/ats-cv-builder.md",
        notes="Project install: .roo/rules/ats-cv-builder.md + .agents/skills/ats-cv-builder",
    ),
    "grokbot": TargetSpec(
        key="grokbot",
        display_name="GrokBot",
        kind="prompt",
        global_home=None,
        global_dest=None,
        project_dest=None,
        rule_src="grokbot-skill.md",
        notes="Paste integrations/grokbot-skill.md into GrokBot skills or bot instructions",
    ),
    "chat": TargetSpec(
        key="chat",
        display_name="ChatGPT / Claude / Gemini / Grok / Perplexity / DeepSeek",
        kind="prompt",
        global_home=None,
        global_dest=None,
        project_dest=None,
        rule_src="universal-system-prompt.md",
        notes="Paste integrations/universal-system-prompt.md into Custom GPT, Project, Gem, or Space",
    ),
}


def install_dir(src: Path, dst: Path, copy_mode: bool, dry_run: bool) -> str:
    src_resolved = src.resolve()
    same_target = dst.exists() and dst.resolve() == src_resolved
    if same_target and not dst.is_symlink():
        return f"SKIP (already canonical source): {dst}"
    if same_target and dst.is_symlink() and not copy_mode:
        return f"SKIP (already symlinked to canonical source): {dst}"
    action = "COPY" if copy_mode else "SYMLINK"
    if dry_run:
        return f"[DRY-RUN] {action} {src} -> {dst}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.is_symlink() or dst.is_file():
        dst.unlink()
    elif dst.is_dir():
        shutil.rmtree(dst)
    if copy_mode:
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__", "*.py[cod]", ".DS_Store"))
    else:
        os.symlink(src, dst)
    return f"OK ({action}): {dst}"


def install_rule(src: Path, dst: Path, dry_run: bool) -> str:
    if not src.is_file():
        return f"WARN: Rule template missing: {src}"
    # Shared repo-wide Copilot instructions file: append instead of overwriting user content.
    if dst.name == "copilot-instructions.md" and dst.is_file():
        existing = dst.read_text(encoding="utf-8")
        if "# GitHub Copilot Instructions — ATS-CVs" in existing or "ats-cv-builder/SKILL.md" in existing:
            return f"SKIP (already present in {dst.name}): {dst}"
        if dry_run:
            return f"[DRY-RUN] APPEND RULE {src.name} -> {dst}"
        addition = src.read_text(encoding="utf-8").strip()
        sep = "\n\n---\n\n" if existing.strip() else ""
        dst.write_text(existing.rstrip() + sep + addition + "\n", encoding="utf-8")
        return f"OK (APPENDED RULE): {dst}"
    if dry_run:
        return f"[DRY-RUN] WRITE RULE {src.name} -> {dst}"
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)
    return f"OK (RULE): {dst}"


def run_target(
    spec: TargetSpec,
    home_dir: Path,
    project_dir: Path | None,
    copy_mode: bool,
    dry_run: bool,
    print_prompt: bool,
) -> int:
    print(f"\n==> {spec.display_name} ({spec.key})")

    if spec.kind == "prompt":
        prompt_path = INTEGRATIONS_DIR / (spec.rule_src or "")
        if not prompt_path.is_file():
            print(f"ERROR: Prompt file not found: {prompt_path}", file=sys.stderr)
            return 1
        print(f"Prompt file: {prompt_path}")
        print(f"Usage: {spec.notes}")
        if print_prompt:
            print("\n" + prompt_path.read_text(encoding="utf-8"))
        return 0

    if project_dir is not None:
        if spec.project_dest:
            dst = project_dir / spec.project_dest
            print("  " + install_dir(SKILL_SRC, dst, copy_mode=copy_mode, dry_run=dry_run))
        if spec.rule_src and spec.rule_project_dest:
            print("  " + install_rule(INTEGRATIONS_DIR / spec.rule_src, project_dir / spec.rule_project_dest, dry_run=dry_run))
    else:
        if not spec.global_dest:
            print(f"  INFO: '{spec.key}' requires --project <dir> (project-scoped integration).")
            print(f"  Tip: re-run with `--target {spec.key} --project /path/to/repo`")
            return 0
        dst = home_dir / spec.global_dest
        print("  " + install_dir(SKILL_SRC, dst, copy_mode=copy_mode, dry_run=dry_run))

    if spec.notes:
        print(f"  Note: {spec.notes}")
    return 0


def list_targets() -> None:
    print("Supported AI platforms and agents:\n")
    for key, spec in TARGETS.items():
        scope = "global & project" if (spec.global_dest and spec.project_dest) else (
            "project (--project)" if spec.project_dest else "copy-paste prompt"
        )
        print(f"  {key:<13}  {spec.display_name:<48}  [{scope}]")


def main() -> int:
    parser = argparse.ArgumentParser(description="Install ats-cv-builder into popular AI agents, IDEs, and chat apps.")
    parser.add_argument("--list", action="store_true", help="List all supported targets")
    parser.add_argument(
        "--target",
        action="append",
        choices=sorted(TARGETS.keys()),
        help="Target AI platform (may be passed multiple times)",
    )
    parser.add_argument(
        "--all-detected",
        action="store_true",
        help="Install globally into all detected local agent home directories (~/.claude, ~/.hermes, ~/.openclaw, ~/.pi, etc.)",
    )
    parser.add_argument("--project", type=Path, default=None, help="Install into a specific project workspace instead of global home")
    parser.add_argument("--home", type=Path, default=Path.home(), help="Override home directory (useful for testing)")
    parser.add_argument("--copy", action="store_true", help="Copy files instead of creating a symlink")
    parser.add_argument("--dry-run", action="store_true", help="Preview actions without modifying files")
    parser.add_argument("--print-prompt", action="store_true", help="Print full prompt text for chat/grokbot targets")
    args = parser.parse_args()

    if args.list:
        list_targets()
        return 0

    selected: list[TargetSpec] = []
    if args.all_detected:
        for spec in TARGETS.values():
            if spec.global_home and (args.home / spec.global_home).exists():
                selected.append(spec)
        if not selected:
            print(f"No existing agent home directories detected under {args.home}. Use --target <name> explicitly.")
            return 0
    elif args.target:
        selected = [TARGETS[t] for t in args.target]
    else:
        parser.print_help()
        return 1

    rc = 0
    for spec in selected:
        res = run_target(
            spec,
            home_dir=args.home,
            project_dir=args.project,
            copy_mode=args.copy,
            dry_run=args.dry_run,
            print_prompt=args.print_prompt,
        )
        rc = rc or res
    return rc


if __name__ == "__main__":
    raise SystemExit(main())
