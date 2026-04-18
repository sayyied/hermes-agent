"""Dead Code Detection Guardrail

Detects when the agent writes Python code with functions/classes that are
never called outside their definition file. Prevents dead code from shipping.

Uses AST parsing for definition extraction and grep for cross-file reference
checking. Integrates with the post_tool_call hook in model_tools.py.
"""

import ast
import logging
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import List, Optional, Set, Tuple

logger = logging.getLogger(__name__)

HERMES_HOME = Path(__file__).parent.parent  # hermes-agent/


@dataclass
class DeadCodeViolation:
    """A definition that appears to be unused."""
    name: str
    kind: str  # "function" or "class"
    line: int
    file: str
    call_sites: List[str] = field(default_factory=list)

    @property
    def is_dead(self) -> bool:
        return len(self.call_sites) == 0

    def summary(self) -> str:
        if self.is_dead:
            return (
                f"⚠️ DEAD CODE: {self.kind} '{self.name}' (line {self.line}) "
                f"in {self.file} — no references found outside definition"
            )
        return (
            f"✓ {self.kind} '{self.name}' — {len(self.call_sites)} call site(s)"
        )


@dataclass
class DeadCodeReport:
    """Results of a dead code scan."""
    filepath: str
    new_definitions: List[DeadCodeViolation] = field(default_factory=list)

    @property
    def has_dead_code(self) -> bool:
        return any(v.is_dead for v in self.new_definitions)

    @property
    def dead_code(self) -> List[DeadCodeViolation]:
        return [v for v in self.new_definitions if v.is_dead]

    def summary(self) -> str:
        if not self.new_definitions:
            return f"✓ No new definitions in {self.filepath}"
        lines = [f"Dead code scan: {self.filepath}"]
        for v in self.new_definitions:
            lines.append(f"  {v.summary()}")
        return "\n".join(lines)


def _extract_definitions(source: str) -> Set[str]:
    """Extract top-level function and class names from Python source."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return set()

    names = set()
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(node.name)
        elif isinstance(node, ast.ClassDef):
            names.add(node.name)
    return names


def _extract_definitions_with_lines(source: str) -> List[Tuple[str, str, int]]:
    """Extract definitions with type and line number."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []

    defs = []
    for node in ast.iter_child_nodes(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            defs.append((node.name, "function", node.lineno))
        elif isinstance(node, ast.ClassDef):
            defs.append((node.name, "class", node.lineno))
    return defs


def _grep_references(
    name: str,
    project_root: Path,
    exclude_file: str
) -> List[str]:
    """Search project for references to a name outside the definition file."""
    try:
        result = subprocess.run(
            [
                "grep", "-rn", "--include=*.py",
                f"\\b{name}\\b",
                str(project_root),
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if result.returncode != 0:
            return []

        # Filter: exclude the definition file, imports of the name, and
        # lines that are just definitions
        call_sites = []
        for line in result.stdout.strip().split("\n"):
            if not line:
                continue
            filepath = line.split(":")[0]
            if filepath == exclude_file:
                continue
            # Skip pure import lines
            content = line.split(":", 2)[-1].strip() if ":" in line else ""
            if content.startswith(("import ", "from ", "#")):
                continue
            call_sites.append(line)

        return call_sites
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return []


def detect_new_definitions(
    filepath: str,
    before_content: Optional[str],
    after_content: str,
    project_root: Optional[Path] = None,
) -> DeadCodeReport:
    """
    Compare file before/after and check if new definitions are called.

    Args:
        filepath: Path to the modified file
        before_content: File content before modification (None = new file)
        after_content: File content after modification
        project_root: Root directory to search for references

    Returns:
        DeadCodeReport with results
    """
    if project_root is None:
        project_root = HERMES_HOME

    report = DeadCodeReport(filepath=filepath)

    # Get definitions before and after
    before_defs = _extract_definitions(before_content) if before_content else set()
    after_defs_with_lines = _extract_definitions_with_lines(after_content)
    after_def_names = {name for name, _, _ in after_defs_with_lines}

    # Find NEW definitions
    new_def_names = after_def_names - before_defs
    if not new_def_names:
        return report

    # For each new definition, check if it's referenced elsewhere
    for name, kind, line in after_defs_with_lines:
        if name not in new_def_names:
            continue

        call_sites = _grep_references(name, project_root, filepath)

        report.new_definitions.append(DeadCodeViolation(
            name=name,
            kind=kind,
            line=line,
            file=filepath,
            call_sites=call_sites,
        ))

    return report


def check_file_for_dead_code(
    filepath: str,
    project_root: Optional[Path] = None,
) -> DeadCodeReport:
    """
    Check an existing file for dead code (all definitions, not just new ones).

    Args:
        filepath: Path to the Python file
        project_root: Root directory to search for references

    Returns:
        DeadCodeReport with results
    """
    if project_root is None:
        project_root = HERMES_HOME

    path = Path(filepath)
    if not path.exists():
        return DeadCodeReport(filepath=filepath)

    content = path.read_text()
    defs_with_lines = _extract_definitions_with_lines(content)

    report = DeadCodeReport(filepath=filepath)

    for name, kind, line in defs_with_lines:
        call_sites = _grep_references(name, project_root, filepath)
        report.new_definitions.append(DeadCodeViolation(
            name=name,
            kind=kind,
            line=line,
            file=filepath,
            call_sites=call_sites,
        ))

    return report


def should_check_file(tool_name: str, function_args: dict) -> Optional[str]:
    """
    Determine if a tool call should trigger dead code checking.

    Returns the filepath if this tool call modifies a Python file, else None.
    """
    if tool_name == "write_file":
        path = function_args.get("path", "")
        if path.endswith(".py"):
            return path

    if tool_name == "patch":
        path = function_args.get("path", "")
        if path.endswith(".py"):
            return path

    if tool_name == "execute_code":
        # execute_code writes to temp files, skip
        return None

    return None


# Cache of file contents before modification (for diff-based detection)
_file_cache: dict = {}


def on_post_tool_call(
    tool_name: str,
    function_args: dict,
    result: str,
    **kwargs,
) -> Optional[str]:
    """
    Hook called after a tool completes. Checks for dead code in Python files.

    Returns a warning string if dead code is detected, else None.
    """
    filepath = should_check_file(tool_name, function_args)
    if filepath is None:
        return None

    # Resolve relative paths
    path = Path(filepath)
    if not path.is_absolute():
        path = HERMES_HOME / filepath

    if not path.exists():
        return None

    try:
        after_content = path.read_text()
    except (OSError, IOError):
        return None

    before_content = _file_cache.get(str(path))

    # Run detection
    report = detect_new_definitions(
        filepath=str(path),
        before_content=before_content,
        after_content=after_content,
        project_root=HERMES_HOME,
    )

    # Update cache
    _file_cache[str(path)] = after_content

    if report.has_dead_code:
        warnings = []
        for v in report.dead_code:
            warnings.append(v.summary())
        warning_text = "\n".join(warnings)
        logger.warning(f"Dead code detected in {filepath}:\n{warning_text}")
        return warning_text

    return None
