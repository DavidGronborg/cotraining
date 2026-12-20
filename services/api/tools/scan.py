"""The clock/random guard (AC-X4) and the literal scan (AC-X1).

Both are ``ast`` walks, so a mention in a docstring or comment never trips them and an aliased
import (``from datetime import datetime as dt; dt.now()``) does not escape them.

Run: ``uv run python -m tools.scan [--root <services/api dir>]``. Prints one line per finding
(``path:line: CODE detail``) and exits 1 on any finding, 0 when clean.

Codes:
    CR001  import of a clock or random module in the domain
    CR002  use of a wall-clock or global-random function in the domain
    CR003  dynamic import in the domain (it would hide the two above)
    LIT001 a settings default written as a numeric literal outside ``cotraining/settings.py``
"""

from __future__ import annotations

import argparse
import ast
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

API_ROOT = Path(__file__).resolve().parent.parent

# Domain roots, relative to services/api: the ARCHITECTURE package and SPEC AC-X4's literal path.
DOMAIN_ROOTS = ("cotraining/domain", "domain")
LITERAL_EXEMPT = frozenset({"cotraining/settings.py"})

BANNED_MODULES = ("random", "secrets", "time", "numpy.random")
BANNED_NAMES = frozenset(
    {
        "datetime.datetime.now",
        "datetime.datetime.utcnow",
        "datetime.datetime.today",
        "datetime.datetime.fromtimestamp",
        "datetime.datetime.utcfromtimestamp",
        "datetime.date.today",
        "datetime.date.fromtimestamp",
        # unresolved fallbacks: a bare ``datetime``/``date`` name with no import in the file
        "datetime.now",
        "datetime.utcnow",
        "datetime.today",
        "date.today",
        "os.urandom",
        "os.getrandom",
        "uuid.uuid1",
        "uuid.uuid4",
    }
)
DYNAMIC_IMPORTS = frozenset({"__import__", "importlib.import_module", "importlib.__import__"})


@dataclass(frozen=True, slots=True)
class Finding:
    path: Path
    line: int
    code: str
    detail: str

    def render(self, base: Path) -> str:
        try:
            shown = self.path.relative_to(base).as_posix()
        except ValueError:
            shown = self.path.as_posix()
        return f"{shown}:{self.line}: {self.code} {self.detail}"


def domain_roots(api_root: Path = API_ROOT, *, include_missing: bool = False) -> list[Path]:
    roots = [api_root / rel for rel in DOMAIN_ROOTS]
    return roots if include_missing else [r for r in roots if r.is_dir()]


def _python_files(roots: Iterable[Path]) -> list[Path]:
    files: list[Path] = []
    for root in roots:
        if root.is_file() and root.suffix == ".py":
            files.append(root)
        elif root.is_dir():
            files.extend(p for p in sorted(root.rglob("*.py")) if "__pycache__" not in p.parts)
    return files


def _is_banned_module(dotted: str) -> bool:
    return any(dotted == m or dotted.startswith(m + ".") for m in BANNED_MODULES)


def _is_banned_name(dotted: str) -> bool:
    return dotted in BANNED_NAMES or _is_banned_module(dotted)


def _dotted(node: ast.expr) -> str | None:
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if isinstance(node, ast.Name):
        parts.append(node.id)
        return ".".join(reversed(parts))
    return None


def _aliases(tree: ast.Module) -> dict[str, str]:
    aliases: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if a.asname:
                    aliases[a.asname] = a.name
                else:
                    top = a.name.split(".")[0]
                    aliases[top] = top
        elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            for a in node.names:
                aliases[a.asname or a.name] = f"{node.module}.{a.name}"
    return aliases


def _resolve(dotted: str, aliases: Mapping[str, str]) -> str:
    head, _, rest = dotted.partition(".")
    resolved = aliases.get(head, head)
    return f"{resolved}.{rest}" if rest else resolved


def _scan_file_clock_random(path: Path) -> list[Finding]:
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    aliases = _aliases(tree)
    seen: set[tuple[int, str]] = set()
    out: list[Finding] = []

    def add(line: int, code: str, detail: str) -> None:
        if (line, detail) not in seen:
            seen.add((line, detail))
            out.append(Finding(path, line, code, detail))

    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                if _is_banned_module(a.name):
                    add(node.lineno, "CR001", f"import {a.name}")
        elif isinstance(node, ast.ImportFrom) and node.module:
            for a in node.names:
                full = f"{node.module}.{a.name}"
                if _is_banned_module(node.module) or _is_banned_name(full):
                    add(node.lineno, "CR001", f"from {node.module} import {a.name}")
        elif isinstance(node, ast.Attribute | ast.Name):
            dotted = _dotted(node)
            if dotted is None:
                continue
            resolved = _resolve(dotted, aliases)
            if resolved in DYNAMIC_IMPORTS:
                add(node.lineno, "CR003", f"dynamic import via {dotted}")
            elif resolved in BANNED_NAMES or (
                "." in resolved and _is_banned_module(resolved) and resolved not in BANNED_MODULES
            ):
                add(node.lineno, "CR002", f"{dotted} resolves to {resolved}")
    return sorted(out, key=lambda f: (f.line, f.code, f.detail))


def scan_clock_random(roots: Sequence[Path]) -> list[Finding]:
    """Every wall-clock read, global-random use or dynamic import under the domain roots."""
    findings: list[Finding] = []
    for path in _python_files(roots):
        findings.extend(_scan_file_clock_random(path))
    return findings


def scan_literals(
    root: Path,
    *,
    base: Path,
    defaults: frozenset[int | float],
    allowed_values: Mapping[int | float, str],
    allowed_sites: Mapping[tuple[str, int | float], str],
    exempt: frozenset[str] = LITERAL_EXEMPT,
) -> list[Finding]:
    """Every int or float literal under ``root`` equal to a settings default, outside the exempt
    files, the allowed values and the allowed sites. Paths are compared relative to ``base``."""
    findings: list[Finding] = []
    for path in _python_files([root]):
        rel = path.relative_to(base).as_posix()
        if rel in exempt:
            continue
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant):
                continue
            value = node.value
            if isinstance(value, bool) or not isinstance(value, int | float):
                continue
            if value not in defaults or value in allowed_values:
                continue
            if (rel, value) in allowed_sites:
                continue
            findings.append(
                Finding(path, node.lineno, "LIT001", f"{value!r} is a settings default")
            )
    return sorted(findings, key=lambda f: (f.path.as_posix(), f.line))


def main(argv: Sequence[str] | None = None) -> int:
    from cotraining.settings import settings_default_values
    from tools.scan_allowlist import ALLOWED_SITES, ALLOWED_VALUES

    parser = argparse.ArgumentParser(prog="python -m tools.scan", description=__doc__)
    parser.add_argument("--root", type=Path, default=API_ROOT, help="the services/api directory")
    args = parser.parse_args(argv)
    api_root: Path = args.root.resolve()

    findings = scan_clock_random(domain_roots(api_root))
    findings += scan_literals(
        api_root / "cotraining",
        base=api_root,
        defaults=settings_default_values(),
        allowed_values=ALLOWED_VALUES,
        allowed_sites=ALLOWED_SITES,
    )
    for f in findings:
        print(f.render(api_root))
    if findings:
        print(f"scan: {len(findings)} finding(s)", file=sys.stderr)
        return 1
    print("scan: clean (clock/random guard and literal scan)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
