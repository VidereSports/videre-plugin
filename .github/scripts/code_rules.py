"""
Author: Dylan Drummey
Created: 2026-05-14
Last updated: 2026-12-20
Description: Canonical code-rules checker shared by every Videre repository.
"""

import argparse
import ast
import base64
import fnmatch
import json
import math
import re
import subprocess
import sys
import tokenize
import tomllib
from dataclasses import dataclass, fields
from datetime import date
from io import StringIO
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    """Store repository-specific values for the common rule set.

    Defaults are the strictest behavior any Videre repository ran before this
    checker was unified. A repository loosens a rule only by naming the
    setting in ``[tool.videre_code_rules]`` of its pyproject.toml (or the
    ``videre_code_rules`` object of package.json when it has no pyproject).
    """

    formatter: str = "black"
    check_prefixes: tuple[str, ...] = ("src", "scripts", "tests")
    production_prefixes: tuple[str, ...] = ("src/", "scripts/")
    config_suffixes: tuple[str, ...] = (".yaml", ".yml", ".toml", ".ini", ".cfg")
    exclusions: tuple[str, ...] = (".github/scripts/code_rules.py",)
    source_roots: tuple[str, ...] = ("src", "tests", "test", ".github")
    source_suffixes: tuple[str, ...] = (
        ".py",
        ".rs",
        ".go",
        ".js",
        ".mjs",
        ".cjs",
        ".jsx",
        ".ts",
        ".tsx",
    )
    entry_points: tuple[str, ...] = ()
    external_api: tuple[str, ...] = ()
    dormant: tuple[dict, ...] = ()
    require_hydra_layout: bool = False
    require_common_modeling_layout: bool = False
    max_file_lines: int = 300
    max_class_lines: int = 200
    max_method_lines: int = 40
    max_methods_per_class: int = 8
    max_private_methods_per_class: int = 3
    max_helper_methods_per_class: int = 0
    max_arguments: int = 6
    max_branches_per_method: int = 8
    max_returns_per_method: int = 3
    max_inline_comments: int = 0
    max_test_files: int = 7
    max_tests_per_file: int = 8
    max_files_per_directory: int = 12
    uncapped_directories: tuple[str, ...] = ("tests",)
    foldered_directories: tuple[str, ...] = ()
    foldered_allowed_files: tuple[str, ...] = ("__init__.py", "main.py", "app.py")
    max_line_length: int = 0
    import_line_length: int = 88
    run_verbs: tuple[str, ...] = ("forecast", "evaluate", "report", "train")
    allowed_numeric_literals: tuple[float, ...] = (-1, 0, 1, 2, 3, 4, 0.5, 100, 1000)
    forbidden_file_names: tuple[str, ...] = (
        "config.py",
        "_config.py",
        "manifest.py",
        "_manifest.py",
    )
    forbidden_name_terms: tuple[str, ...] = ("manifest", "provenance")
    ban_nonstandard_names: bool = True
    min_name_length: int = 3
    name_abbreviations: tuple[str, ...] = (
        "arr:array",
        "buf:buffer",
        "cfg:config",
        "cnt:count",
        "col:column",
        "cols:columns",
        "conn:connection",
        "ctx:context",
        "cur:current",
        "curr:current",
        "df:frame",
        "fn:function",
        "func:function",
        "idx:index",
        "msg:message",
        "msgs:messages",
        "num:number",
        "obj:object",
        "prev:previous",
        "res:result",
        "ret:returned",
        "tmp:temporary",
        "val:value",
        "vals:values",
    )
    name_acronyms: tuple[str, ...] = (
        "api",
        "ci",
        "cpu",
        "crps",
        "csv",
        "dag",
        "db",
        "dst",
        "ehd",
        "gguf",
        "gh",
        "gpu",
        "grpo",
        "http",
        "id",
        "json",
        "llm",
        "lora",
        "mtp",
        "ok",
        "ot",
        "pit",
        "qb",
        "rb",
        "sft",
        "sql",
        "te",
        "url",
        "wr",
        "yaml",
    )
    extra_name_acronyms: tuple[str, ...] = ()
    exempt_names: tuple[str, ...] = (
        "self",
        "cls",
        "args",
        "kwargs",
        "tmp_path",
        "tmp_path_factory",
    )
    predicate_words: tuple[str, ...] = (
        "is",
        "are",
        "has",
        "have",
        "can",
        "should",
        "was",
        "were",
        "will",
        "needs",
        "does",
        "did",
        "allows",
        "includes",
        "contains",
        "matches",
        "holds",
        "fits",
        "uses",
        "supports",
        "requires",
        "accepts",
        "exists",
        "equals",
        "covers",
        "serves",
        "carries",
        "ban",
        "require",
        "allow",
    )
    banned_name_words: tuple[str, ...] = ("gate", "hierarchical", "scaffold")
    generic_name_words: tuple[str, ...] = (
        "cache",
        "content",
        "data",
        "handler",
        "helper",
        "helpers",
        "info",
        "input",
        "item",
        "items",
        "manager",
        "obj",
        "output",
        "payload",
        "processor",
        "response",
        "result",
        "results",
        "store",
        "stuff",
        "temp",
        "thing",
        "things",
        "util",
        "utils",
        "value",
        "values",
        "warehouse",
        "wrapper",
    )
    generic_name_verbs: tuple[str, ...] = (
        "compute",
        "do",
        "execute",
        "handle",
        "perform",
        "process",
    )
    qualifier_name_words: tuple[str, ...] = ("actual", "final", "new")
    filler_name_words: tuple[str, ...] = ("my", "some", "the")
    type_name_words: tuple[str, ...] = (
        "array",
        "bool",
        "dataframe",
        "dict",
        "float",
        "int",
        "list",
        "str",
        "tuple",
    )
    forbidden_modules: tuple[str, ...] = ("importlib",)
    banned_terms: tuple[str, ...] = (
        "provenance",
        "claude",
        "anthropic",
        "generated by",
        "co-author",
        "coauthor",
        "ai-generated",
        "ai generated",
    )
    text_hygiene: bool = True
    src_modules_are_local: bool = True
    require_docstring_period: bool = True
    require_run_methods: bool = False
    allow_dataclasses: bool = False
    relax_constants_module: bool = False
    private_method_free_modules: tuple[str, ...] = ("module.py",)
    ban_hashing: bool = True
    ban_loose_get: bool = True
    ban_local_imports: bool = True
    ban_local_function_imports: bool = True
    ban_walrus: bool = True
    ban_underscore_arguments: bool = True
    ban_capitalized_variables: bool = True
    ban_mock_terms_in_production: bool = True
    stub_factories: tuple[str, ...] = (
        "SimpleNamespace",
        "Mock",
        "MagicMock",
        "NonCallableMock",
        "AsyncMock",
        "create_autospec",
    )
    ban_function_replacement: bool = True
    ban_callable_arguments: bool = True
    ban_dynamic_classes: bool = True
    ban_single_use_helpers: bool = False
    ban_tuple_attribute_assignment: bool = True
    ban_foreign_attribute_assignment: bool = True
    ban_subclass_overrides: bool = True
    stand_in_terms: tuple[str, ...] = (
        "recording",
        "scripted",
        "walked",
        "canned",
        "stand_in",
        "double",
        "fake",
        "stub",
        "dummy",
    )
    extra_stand_in_terms: tuple[str, ...] = (
        "broken",
        "stalled",
        "stalling",
        "preloaded",
        "flaky",
        "failing",
    )
    ban_duck_typed_classes: bool = True
    conftest_class: str = "Conftest"
    fixtures_in_conftest_only: bool = True
    mock_terms: tuple[str, ...] = (
        "mock",
        "mocker",
        "monkeypatch",
        "patch",
        "fake",
        "stub",
        "spy",
        "dummy",
    )
    hashing_exempt: tuple[str, ...] = ()
    scan_secrets: bool = True
    secret_allowed_globs: tuple[str, ...] = ()
    ban_env_files: bool = True
    ban_example_files: bool = True
    ban_conflict_markers: bool = True
    max_file_bytes: int = 1_048_576
    large_file_allowed_globs: tuple[str, ...] = (
        "package-lock.json",
        "*.lock",
        "tests/fixtures/*",
        "tests/data/*",
    )
    binary_allowed_globs: tuple[str, ...] = (
        "tests/fixtures/*",
        "tests/data/*",
        "public/*",
        "*/assets/*",
    )
    web_file_naming: str = "any"
    enforce_directory_names: bool = True
    naming_exempt_globs: tuple[str, ...] = (".github/*",)
    javascript: str = "auto"
    eslint: str = "eslint@10.8.1"
    eslint_config: str = "eslint.code-rules.config.mjs"
    javascript_source_dirs: tuple[str, ...] = ("src", "public")
    javascript_test_dirs: tuple[str, ...] = ("tests", "test")
    javascript_test_patterns: tuple[str, ...] = ("test_*.js", "*.test.js")
    max_javascript_test_files: int = 8
    max_javascript_tests_per_file: int = 8
    max_javascript_files_per_directory: int = 12
    javascript_forbidden_names: tuple[str, ...] = ("config.js", "_config.js")
    javascript_double_terms: tuple[str, ...] = (
        "mock",
        "mocker",
        "patch",
        "fake",
        "stub",
        "spy",
        "dummy",
    )
    javascript_ban_console: bool = True

    @classmethod
    def load(cls, root: Path) -> "Settings":
        """Load overrides from pyproject.toml, or package.json when it has none."""
        values = cls.read_values(root)
        valid = {item.name for item in fields(cls)}
        unknown = sorted(set(values) - valid)
        if unknown:
            raise ValueError(f"unknown code-rule setting(s): {', '.join(unknown)}")
        converted = {
            key: tuple(value) if isinstance(value, list) else value
            for key, value in values.items()
        }
        return cls(**converted)

    @staticmethod
    def read_values(root: Path) -> dict:
        """Return the raw settings block of the repository, or an empty one."""
        pyproject = root / "pyproject.toml"
        if pyproject.exists():
            tool = tomllib.loads(pyproject.read_text(encoding="utf-8")).get("tool", {})
            values = dict(
                tool.get("videre_code_rules", tool.get("videre-code-rules", {}))
            )
            formatter_length = tool.get("ruff", tool.get("black", {})).get(
                "line-length"
            )
            if formatter_length and "import_line_length" not in values:
                values["import_line_length"] = formatter_length
            return values
        package = root / "package.json"
        if package.exists():
            return dict(
                json.loads(package.read_text(encoding="utf-8")).get(
                    "videre_code_rules", {}
                )
            )
        return {}


def is_dataclass(node: ast.ClassDef) -> bool:
    """Return whether a class is a dataclass.

    A dataclass declares its fields as annotated class-level assignments and
    takes an ``__init__`` the decorator writes, so both of those read as rule
    violations on a class that is correct. Its generated ``__eq__``,
    ``__hash__`` and ``asdict`` are also load-bearing in this codebase, since
    ``asdict`` feeds artifact identity, so the class cannot be rewritten to
    satisfy the rules.

    Args:
        node (ast.ClassDef): The class to inspect.

    Returns:
        bool: True when any decorator is a dataclass decorator.
    """
    for decorator in node.decorator_list:
        target = decorator.func if isinstance(decorator, ast.Call) else decorator
        if isinstance(target, ast.Name) and target.id == "dataclass":
            return True
        if isinstance(target, ast.Attribute) and target.attr == "dataclass":
            return True
    return False


class CodeRules:
    """Validate changed Python files with one strict rule set."""

    header_keys = ("Author", "Created", "Last updated", "Description")
    function_nodes = (ast.FunctionDef, ast.AsyncFunctionDef)
    mutable_nodes = (ast.Dict, ast.List, ast.Set)
    required_modeling_paths = (
        "common/data/collators",
        "common/data/dataloaders",
        "common/data/datasets",
        "common/nn/backbones",
        "common/nn/heads",
        "common/nn/layers",
        "common/nn/losses",
        "common/transforms",
        "common/tuning",
    )
    hashing_imports = ("hashlib", "md5", "sha1", "sha256", "blake2", "uuid4")
    hashing_name_pattern = re.compile(r"sha256|sha1|md5|checksum|digest|_hash|hash_")
    emoji_pattern = re.compile(
        "[\U0001f300-\U0001faff\u2600-\u27bf\u2b00-\u2bff\ufe0f]"
    )
    trailing_pattern = re.compile(r"[ \t]+$")
    tab_pattern = re.compile("\t")

    def __init__(self, root: Path, paths: list[Path], settings: Settings, fix: bool):
        """Create a repository validator."""
        self.root = root
        self.paths = paths
        self.settings = settings
        self.fix = fix
        self.local_packages = (
            {
                path.stem if path.is_file() else path.name
                for path in (root / "src").iterdir()
                if settings.src_modules_are_local
                and (path.is_dir() or path.suffix == ".py")
            }
            if (root / "src").is_dir()
            else set()
        ) | {"tests"}
        self.violations: list[tuple[Path, int, str]] = []
        self.surfaces: list[tuple[str, dict[str, tuple[str, ...]]]] | None = None

    def run(self) -> int:
        """Run repository, file, class, method, and formatter checks."""
        if not self.paths:
            print("No Python files selected for code-rule checks.")
            return 0
        self.check_repository()
        self.check_directories()
        for path in self.paths:
            if path.suffix in self.settings.config_suffixes:
                self.check_config(path)
            else:
                self.check_file(path)
        for path, line, message in sorted(
            self.violations, key=lambda item: (str(item[0]), item[1], item[2])
        ):
            display = (
                path.relative_to(self.root) if path.is_relative_to(self.root) else path
            )
            print(f"{display}:{line}: {message}")
        if self.violations:
            print(f"Code-rule checks failed with {len(self.violations)} violation(s).")
            return 1
        print(f"Code-rule checks passed for {len(self.paths)} file(s).")
        return 0

    def check_repository(self) -> None:
        """Check rules that apply to the repository layout."""
        if any(self.is_test(path) for path in self.paths):
            test_files = (
                sorted((self.root / "tests").rglob("test_*.py"))
                if (self.root / "tests").exists()
                else []
            )
            if len(test_files) > self.settings.max_test_files:
                self.add(
                    self.root / "tests",
                    1,
                    f"repository has {len(test_files)} test files; maximum is "
                    f"{self.settings.max_test_files}",
                )
        for folder in self.settings.foldered_directories:
            self.check_foldered(self.root / folder)
        if self.settings.require_hydra_layout:
            for name in (
                "src/main.py",
                "src/conf/config.yaml",
                "src/conf/action",
            ):
                if not (self.root / name).exists():
                    self.add(self.root / name, 1, "required Hydra path is missing")

    def check_foldered(self, directory: Path) -> None:
        """Require every file in a foldered directory to sit in a subfolder.

        Only the names in ``foldered_allowed_files`` may sit directly in the
        directory, so code is grouped by subject in subfolders instead of
        piling up loose at the package root.
        """
        relative = directory.relative_to(self.root).as_posix()
        if not directory.is_dir():
            self.add(directory, 1, f"foldered directory {relative} is missing")
            return
        allowed = set(self.settings.foldered_allowed_files) | {".DS_Store"}
        for item in sorted(directory.iterdir()):
            if item.is_file() and item.name not in allowed:
                self.add(
                    item,
                    1,
                    f"{item.name} must sit in a subfolder of {relative}; only "
                    f"{', '.join(self.settings.foldered_allowed_files)} may sit "
                    "loose there",
                )

    def check_config(self, path: Path) -> None:
        """Require a production configuration file to sit under ``src/conf``.

        A Rust crate manifest must sit at its crate root, so ``Cargo.toml`` is
        the crate's build definition rather than configuration.
        """
        relative = path.relative_to(self.root)
        production = relative.as_posix().startswith(self.settings.production_prefixes)
        manifest = relative.name == "Cargo.toml"
        if production and not manifest and relative.parts[:2] != ("src", "conf"):
            self.add(path, 1, "configuration files must live under src/conf")

    def check_directories(self) -> None:
        """Cap the files held directly in the folder of every selected file.

        ``__init__.py`` is not counted, and the uncapped folders (the test
        root, which ``max_test_files`` already caps) are skipped, so packages
        break down into subfolders instead of growing flat.
        """
        cap = self.settings.max_files_per_directory
        for directory in sorted({path.parent for path in self.paths}):
            relative = directory.relative_to(self.root).as_posix()
            if relative in self.settings.uncapped_directories:
                continue
            held = [
                item
                for item in directory.iterdir()
                if item.is_file() and item.name not in ("__init__.py", ".DS_Store")
            ]
            if cap and len(held) > cap:
                self.add(
                    directory,
                    1,
                    f"folder holds {len(held)} files; maximum is {cap}; split it "
                    "into subfolders",
                )

    def check_file(self, path: Path) -> None:
        """Run all applicable checks against one file."""
        relative = path.relative_to(self.root).as_posix()
        if relative in self.settings.exclusions:
            return
        source = path.read_text(encoding="utf-8")
        lines = source.splitlines()
        if path.name in self.settings.forbidden_file_names:
            self.add(
                path,
                1,
                f"{path.name} is forbidden; use declarative configuration or "
                "a constants module",
            )
        if path.name != "__init__.py" and not re.fullmatch(
            r"[a-z][a-z0-9_]*\.py", path.name
        ):
            self.add(path, 1, "Python file names must use lower-case snake_case")
        self.check_file_name_terms(path)
        self.check_text_hygiene(path, source, lines)
        if (
            self.settings.require_common_modeling_layout
            and path.name != "__init__.py"
            and "/common/" in f"/{relative}"
        ):
            common_tail = relative.split("/common/", 1)[1]
            if not any(
                common_tail == f"{name}.py" or common_tail.startswith(f"{name}/")
                for name in self.required_modeling_paths
            ):
                self.add(
                    path,
                    1,
                    "common modeling utilities must use the required data, nn, "
                    "transforms, or tuning hierarchy",
                )
        if len(lines) > self.settings.max_file_lines:
            self.add(
                path,
                self.settings.max_file_lines + 1,
                f"file has {len(lines)} lines; maximum is "
                f"{self.settings.max_file_lines}",
            )
        self.check_header(path, lines)
        self.check_comments(path, source, lines)
        self.check_banned_terms(path, lines)
        try:
            tree = ast.parse(source)
        except SyntaxError as error:
            self.add(path, error.lineno or 1, f"syntax error: {error.msg}")
            return
        self.check_imports(path, tree, lines)
        self.check_blank_lines(path, tree)
        self.check_forbidden_terms(path, tree)
        self.check_hashing(path, tree, relative)
        self.check_suppressions(path, tree)
        if self.settings.fixtures_in_conftest_only:
            self.check_fixtures(path, tree, relative)
        if self.is_test(path):
            self.check_test_file(path, tree)
            return
        if path.name == "__init__.py":
            self.check_init(path, tree)
            return
        if self.settings.ban_mock_terms_in_production:
            self.check_mock_terms(path, tree)
        if relative.startswith(self.settings.production_prefixes):
            self.check_production_file(path, tree, relative)

    def check_header(self, path: Path, lines: list[str]) -> None:
        """Require a complete and valid metadata docstring."""
        if not lines or lines[0].strip() not in {'"""', "'''"}:
            self.add(path, 1, "file must start with a metadata docstring")
            return
        quote = lines[0].strip()
        end = next(
            (
                index
                for index, line in enumerate(lines[1:16], 1)
                if line.strip() == quote
            ),
            None,
        )
        if end is None:
            self.add(path, 1, "metadata header must close within 15 lines")
            return
        values: dict[str, str] = {}
        for line in lines[1:end]:
            if ":" in line:
                key, value = line.split(":", 1)
                values[key.strip()] = value.strip()
        missing = [key for key in self.header_keys if not values.get(key)]
        if missing:
            self.add(path, 1, f"metadata header is missing: {', '.join(missing)}")
        for key in ("Created", "Last updated"):
            if values.get(key):
                try:
                    date.fromisoformat(values[key])
                except ValueError:
                    self.add(path, 1, f"{key} must use YYYY-MM-DD")
        if values.get("Created") and values.get("Last updated"):
            try:
                if date.fromisoformat(values["Last updated"]) < date.fromisoformat(
                    values["Created"]
                ):
                    self.add(path, 1, "Last updated cannot be before Created")
            except ValueError:
                pass

    def check_banned_terms(self, path: Path, lines: list[str]) -> None:
        """Flag banned words anywhere in a scanned file."""
        for term in self.settings.banned_terms:
            for line_number, line in enumerate(lines, 1):
                if term in line.casefold():
                    self.add(
                        path,
                        line_number,
                        f"forbidden term '{term}' is not allowed in code",
                    )
                    break

    def check_comments(self, path: Path, source: str, lines: list[str]) -> None:
        """Reject comment clutter and stale-work markers."""
        try:
            comments = [
                token
                for token in tokenize.generate_tokens(StringIO(source).readline)
                if token.type == tokenize.COMMENT
            ]
        except tokenize.TokenError as error:
            self.add(path, error.args[1][0], f"token error: {error.args[0]}")
            return
        inline = [
            token
            for token in comments
            if lines[token.start[0] - 1][: token.start[1]].strip()
        ]
        standalone = [token for token in comments if token not in inline]
        if standalone:
            self.add(
                path,
                standalone[0].start[0],
                "standalone comments are not allowed; write clear code or a docstring",
            )
        if len(inline) > self.settings.max_inline_comments:
            self.add(
                path,
                inline[self.settings.max_inline_comments].start[0],
                (
                    "inline comments are not allowed; refactor for clarity"
                    if self.settings.max_inline_comments == 0
                    else f"file has more than {self.settings.max_inline_comments} "
                    "inline comments"
                ),
            )
        for token in comments:
            if re.search(r"\b(TODO|FIXME|HACK|XXX)\b", token.string, re.IGNORECASE):
                self.add(
                    path, token.start[0], "unfinished-work markers are not allowed"
                )

    def check_imports(self, path: Path, tree: ast.Module, lines: list[str]) -> None:
        """Enforce PEP 8 import position, grouping, and alphabetic order."""
        imports = [
            node for node in tree.body if isinstance(node, (ast.Import, ast.ImportFrom))
        ]
        seen_code = False
        ordered: list[ast.Import | ast.ImportFrom] = []
        for node in tree.body:
            if (
                self.is_docstring(node)
                or isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
            ):
                continue
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                if seen_code:
                    self.add(
                        path, node.lineno, "imports must be at the top of the file"
                    )
                ordered.append(node)
            else:
                seen_code = True
        tests_root = self.root / "tests"
        local_test_modules = (
            {file.stem for file in tests_root.glob("*.py")} - {"__init__"}
            if tests_root.exists()
            else set()
        )
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.level == 0
                and node.module is not None
                and node.module.split(".", 1)[0] in local_test_modules
            ):
                self.add(
                    path,
                    node.lineno,
                    "repo-root imports are not allowed; import the package path",
                )
            if isinstance(node, ast.ImportFrom) and node.level:
                self.add(path, node.lineno, "relative imports are not allowed")
            module = node.module if isinstance(node, ast.ImportFrom) else None
            if module is None and isinstance(node, ast.Import):
                module = node.names[0].name if node.names else None
            if (
                module
                and module.count(".") > 1
                and path.name != "__init__.py"
                and module.split(".", 1)[0] in self.local_packages
                and not module.endswith("constants")
                and not any(
                    module.startswith(entry) for entry in self.settings.external_api
                )
            ):
                self.add(
                    path,
                    node.lineno,
                    "imports must only go down two package levels",
                )
            if isinstance(node, ast.ImportFrom) and any(
                alias.name == "*" for alias in node.names
            ):
                self.add(path, node.lineno, "wildcard imports are not allowed")
            if isinstance(node, ast.Import) and len(node.names) > 1:
                self.add(path, node.lineno, "put each import on its own line")
            if (
                self.settings.ban_local_imports
                and isinstance(node, (ast.Import, ast.ImportFrom))
                and node not in imports
            ):
                self.add(path, node.lineno, "local imports are not allowed")
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self.check_import_source(path, node)
        self.check_combined_imports(path, imports)
        if path.name != "main.py":
            for node in ast.walk(tree):
                if isinstance(node, CodeRules.function_nodes) and node.name == "main":
                    self.add(
                        path,
                        node.lineno,
                        "only main.py may define main; name this for what it does",
                    )
        else:
            self.check_main_calls(path, tree)
        if path.name == "module.py" or path.name.endswith("_module.py"):
            self.check_module_actions(path, tree)
        groups = [self.import_group(node) for node in ordered]
        if groups != sorted(groups):
            self.add(
                path,
                ordered[0].lineno if ordered else 1,
                "imports must be grouped: standard library, third party, local",
            )
        for group in range(3):
            nodes = [node for node in ordered if self.import_group(node) == group]
            rendered = [ast.unparse(node) for node in nodes]
            if rendered != sorted(rendered, key=str.casefold):
                self.add(
                    path,
                    nodes[0].lineno,
                    "imports must be alphabetized inside each PEP 8 group",
                )
            for first, second in zip(nodes, nodes[1:], strict=False):
                if second.lineno > (first.end_lineno or first.lineno) + 1:
                    self.add(
                        path,
                        second.lineno,
                        "do not put blank lines inside an import group",
                    )
        for first, second in zip(ordered, ordered[1:], strict=False):
            if (
                self.import_group(first) != self.import_group(second)
                and second.lineno == (first.end_lineno or first.lineno) + 1
            ):
                self.add(
                    path,
                    second.lineno,
                    "separate PEP 8 import groups with one blank line",
                )

    def check_combined_imports(
        self, path: Path, imports: list[ast.Import | ast.ImportFrom]
    ) -> None:
        """Flag imports from one module that would fit on one line but do not."""
        statements_by_module: dict[str, list[ast.ImportFrom]] = {}
        for node in imports:
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                statements_by_module.setdefault(node.module, []).append(node)
        for module, statements in statements_by_module.items():
            names = [
                alias.name if alias.asname is None else f"{alias.name} as {alias.asname}"
                for statement in statements
                for alias in statement.names
            ]
            combined = f"from {module} import {', '.join(names)}"
            is_split = len(statements) > 1 or (
                statements[0].end_lineno or statements[0].lineno
            ) > statements[0].lineno
            if is_split and len(combined) <= self.settings.import_line_length:
                self.add(
                    path,
                    statements[0].lineno,
                    f"combine the imports from '{module}' into one line",
                )

    def check_module_actions(self, path: Path, tree: ast.Module) -> None:
        """Let a module.py or *_module.py class expose only registered run_ verbs."""
        verbs = {f"run_{verb}" for verb in self.settings.run_verbs}
        for node in tree.body:
            if not isinstance(node, ast.ClassDef):
                continue
            for item in node.body:
                if (
                    isinstance(item, CodeRules.function_nodes)
                    and not item.name.startswith("_")
                    and item.name not in verbs
                ):
                    self.add(
                        path,
                        item.lineno,
                        f"{node.name}.{item.name} must be one of "
                        f"{', '.join(sorted(verbs))}; register a new verb in "
                        "run_verbs",
                    )

    def check_main_calls(self, path: Path, tree: ast.Module) -> None:
        """Let main.py functions call only run_ methods, classes and getattr."""
        for function in tree.body:
            if not isinstance(function, CodeRules.function_nodes):
                continue
            for statement in function.body:
                for node in ast.walk(statement):
                    if not isinstance(node, ast.Call):
                        continue
                    callee = node.func
                    allowed = (
                        isinstance(callee, ast.Call)
                        or isinstance(callee, ast.Attribute)
                        and callee.attr.startswith("run_")
                        or isinstance(callee, ast.Name)
                        and (callee.id == "getattr" or callee.id[:1].isupper())
                    )
                    if not allowed:
                        self.add(
                            path,
                            node.lineno,
                            "main.py may only call run_ methods of the module.py class",
                        )

    def check_import_source(
        self, path: Path, node: ast.Import | ast.ImportFrom
    ) -> None:
        """Reject imports from main.py, banned modules and local functions."""
        names = (
            [alias.name for alias in node.names]
            if isinstance(node, ast.Import)
            else [node.module or ""]
        )
        for name in names:
            root = name.split(".", 1)[0]
            imported_names = (
                [f"{name}.{alias.name}" for alias in node.names]
                if isinstance(node, ast.ImportFrom)
                else [name]
            )
            leaves = [item.split(".")[-1] for item in [name, *imported_names]]
            parents = [item.split(".") for item in [name, *imported_names]]
            if (
                path.name != "main.py"
                and not self.is_test(path)
                and any("module" in parts for parts in parents)
            ):
                self.add(
                    path,
                    node.lineno,
                    "only main.py and tests may import module.py",
                )
            if (
                path.name != "module.py"
                and not self.is_test(path)
                and any(leaf.endswith("_module") for leaf in leaves)
            ):
                self.add(
                    path,
                    node.lineno,
                    "only module.py and tests may import a *_module.py submodule",
                )
            if name == "main" or name.startswith(("main.", "src.main")):
                self.add(
                    path,
                    node.lineno,
                    "do not import from main.py; it only runs modules, so import "
                    "the module that defines what you need",
                )
            if root in self.settings.forbidden_modules:
                self.add(
                    path,
                    node.lineno,
                    f"module '{root}' is not allowed; import a supported "
                    "interface instead",
                )
        if not (
            self.settings.ban_local_function_imports
            and isinstance(node, ast.ImportFrom)
            and node.module
            and node.module.split(".", 1)[0] in self.local_packages
            and not node.module.endswith("constants")
        ):
            return
        package = self.root / "src" / Path(*node.module.split("."))
        for alias in node.names:
            submodule = (package / f"{alias.name}.py").is_file() or (
                package / alias.name
            ).is_dir()
            if alias.name[:1].islower() and alias.name != "constants" and not submodule:
                self.add(
                    path,
                    node.lineno,
                    f"do not import '{alias.name}' from local module "
                    f"'{node.module}'; use a class or move the value to "
                    "constants.py",
                )

    def import_group(self, node: ast.Import | ast.ImportFrom) -> int:
        """Return the PEP 8 group number for an import."""
        name = node.names[0].name if isinstance(node, ast.Import) else node.module or ""
        root = name.split(".", 1)[0]
        if root in sys.stdlib_module_names:
            return 0
        if root in self.local_packages:
            return 2
        return 1

    def check_hashing(self, path: Path, tree: ast.Module, relative: str) -> None:
        """Ban digest-derived identity in favour of inspectable structure.

        A digest answers "are these two things the same?" by erasing the
        things, so two configs that disagree come back as two opaque strings
        instead of two readable records. Config identity, artifact lineage, and
        cache keys all get asked that question by an operator holding one of
        the objects, so they are built from the content itself. The two
        exempted files hash to do a different job -- derive a deterministic
        seed, and detect a regression -- which is not identity.

        Args:
            path (Path): The file to inspect.
            tree (ast.Module): The parsed module.
            relative (str): The file path relative to the repository root.
        """
        if not self.settings.ban_hashing or relative in self.settings.hashing_exempt:
            return
        for node in ast.walk(tree):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                self.check_hashing_import(path, node)
                continue
            name = self.identifier_name(node)
            term = self.hashed_name(name) if name else ""
            if term:
                self.add(
                    path,
                    getattr(node, "lineno", 1),
                    f"'{name}' is {term} identity, which is not allowed; use the "
                    "content it stood for",
                )

    def check_hashing_import(self, path: Path, node: ast.AST) -> None:
        """Reject one import statement that pulls in a digest library.

        Args:
            path (Path): The file to inspect.
            node (ast.AST): The import node to check.
        """
        roots = [alias.name.split(".", 1)[0] for alias in node.names]
        if isinstance(node, ast.ImportFrom) and node.module:
            roots.append(node.module.split(".", 1)[0])
        banned = sorted({root for root in roots if root in self.hashing_imports})
        if banned:
            self.add(
                path,
                node.lineno,
                f"import of digest library '{', '.join(banned)}' is not allowed; "
                "use the content it stood for",
            )

    def hashed_name(self, name: str) -> str:
        """Return the digest term inside an identifier, or an empty string.

        Args:
            name (str): The identifier to inspect.

        Returns:
            str: The matched digest term, or "" when the name carries none.
        """
        match = self.hashing_name_pattern.search(name.casefold())
        return match.group(0) if match else ""

    @staticmethod
    def identifier_name(node: ast.AST) -> str:
        """Return the identifier a node binds, or an empty string.

        Args:
            node (ast.AST): The node to inspect.

        Returns:
            str: The bound identifier, or "" when the node binds no name.
        """
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return node.attr
        if isinstance(node, ast.arg):
            return node.arg
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            return node.name
        if isinstance(node, ast.keyword) and node.arg:
            return node.arg
        return ""

    def check_suppressions(self, path: Path, tree: ast.Module) -> None:
        """Reject type, lint, and coverage escape hatches."""
        source = path.read_text(encoding="utf-8")
        for line_number, line in enumerate(source.splitlines(), 1):
            if re.search(
                r"#\s*(noqa|type:\s*ignore|pylint:|pragma:\s*no cover)",
                line,
                re.IGNORECASE,
            ):
                self.add(
                    path,
                    line_number,
                    "lint, type, and coverage suppressions are not allowed",
                )
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.ImportFrom)
                and node.module == "__future__"
                and any(alias.name == "annotations" for alias in node.names)
            ):
                self.add(
                    path,
                    node.lineno,
                    "postponed annotations are not allowed on Python 3.11+",
                )

    def check_init(self, path: Path, tree: ast.Module) -> None:
        """Keep package initializers limited to explicit exports."""
        for node in tree.body:
            export = isinstance(node, ast.Assign) and all(
                isinstance(target, ast.Name) and target.id == "__all__"
                for target in node.targets
            )
            if not (
                self.is_docstring(node)
                or export
                or isinstance(node, (ast.Import, ast.ImportFrom))
            ):
                self.add(
                    path,
                    node.lineno,
                    "__init__.py may contain only imports and __all__",
                )

    def check_production_file(
        self, path: Path, tree: ast.Module, relative: str
    ) -> None:
        """Enforce class-only production modules and strict constants placement."""
        classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
        if len(classes) > 1 and not self.is_exempt_constants(path):
            self.add(
                path,
                classes[1].lineno,
                "production modules may contain only one primary class",
            )
        is_constants = path.name == "constants.py"
        for node in tree.body:
            if self.is_docstring(node) or isinstance(
                node, (ast.Import, ast.ImportFrom, ast.ClassDef)
            ):
                continue
            if isinstance(node, self.function_nodes):
                identity = f"{relative}:{node.name}"
                if identity not in self.settings.entry_points:
                    self.add(
                        path,
                        node.lineno,
                        "standalone production functions are not allowed",
                    )
                self.check_method(path, node)
                continue
            if isinstance(node, (ast.Assign, ast.AnnAssign)):
                self.check_module_assignment(path, node, is_constants)
                continue
            if isinstance(node, ast.If) and self.is_main_guard(node):
                continue
            self.add(
                path,
                node.lineno,
                "production statements must be inside the primary class",
            )
        for class_node in classes:
            self.check_class(path, class_node)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id == "print"
            ):
                self.add(
                    path,
                    node.lineno,
                    "print is not allowed in production; use the shared logger",
                )
            if (
                self.settings.ban_loose_get
                and isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "get"
            ):
                self.add(
                    path,
                    node.lineno,
                    "loose .get() access is not allowed; use an explicit typed "
                    "contract",
                )
            if isinstance(node, ast.ExceptHandler) and (
                node.type is None
                or isinstance(node.type, ast.Name)
                and node.type.id in {"Exception", "BaseException"}
            ):
                self.add(
                    path, node.lineno, "bare or broad exception handling is not allowed"
                )
            if (
                isinstance(node, ast.Pass)
                or isinstance(node, ast.Constant)
                and node.value is NotImplemented
            ):
                self.add(path, node.lineno, "placeholder code is not allowed")
            if isinstance(node, ast.Lambda):
                self.add(
                    path,
                    node.lineno,
                    "lambdas are not allowed; use a named class method",
                )
            if self.settings.ban_walrus and isinstance(node, ast.NamedExpr):
                self.add(
                    path,
                    node.lineno,
                    "assignment expressions are not allowed; use a named variable",
                )
            if isinstance(node, (ast.Global, ast.Nonlocal)):
                self.add(path, node.lineno, "global and nonlocal state are not allowed")
            if isinstance(node, ast.Assert):
                self.add(path, node.lineno, "assert is not allowed in production code")
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Name)
                and node.func.id in {"eval", "exec"}
            ):
                self.add(path, node.lineno, f"{node.func.id} is not allowed")
            if (
                isinstance(node, ast.Name)
                and node.id == "Any"
                or isinstance(node, ast.Attribute)
                and node.attr == "Any"
            ):
                self.add(path, node.lineno, "Any is not allowed; use a precise type")

    def check_module_assignment(
        self, path: Path, node: ast.Assign | ast.AnnAssign, is_constants: bool
    ) -> None:
        """Allow lower-case immutable values only in constants.py."""
        targets = node.targets if isinstance(node, ast.Assign) else [node.target]
        names = [target.id for target in targets if isinstance(target, ast.Name)]
        if not is_constants:
            self.add(
                path,
                node.lineno,
                "module values belong in constants.py or declarative configuration",
            )
        for name in names:
            if any(character.isupper() for character in name):
                self.add(
                    path, node.lineno, f"capitalized constant '{name}' is not allowed"
                )
        value = node.value
        if is_constants and isinstance(value, self.mutable_nodes):
            self.add(path, node.lineno, "constants must be immutable")

    def check_class(self, path: Path, node: ast.ClassDef) -> None:
        """Check class size, content, method order, and documentation."""
        length = (node.end_lineno or node.lineno) - node.lineno + 1
        if length > self.settings.max_class_lines and not self.is_exempt_constants(
            path
        ):
            self.add(
                path,
                node.lineno,
                f"class has {length} lines; maximum is {self.settings.max_class_lines}",
            )
        docstring = ast.get_docstring(node) or ""
        if not docstring:
            self.add(path, node.lineno, "class is missing a docstring")
        else:
            self.check_summary(path, node, docstring, "class summary")
        if docstring and (
            len(
                [
                    part
                    for part in re.split(r"[.!?]+", docstring.split("\n\n", 1)[0])
                    if part.strip()
                ]
            )
            > 2
        ):
            self.add(
                path,
                node.lineno,
                "class summary must contain no more than two sentences",
            )
        methods = [item for item in node.body if isinstance(item, self.function_nodes)]
        if len(methods) > self.settings.max_methods_per_class:
            self.add(
                path,
                node.lineno,
                f"class has {len(methods)} methods; maximum is "
                f"{self.settings.max_methods_per_class}",
            )
        private_methods = [
            method
            for method in methods
            if method.name.startswith("_") and not method.name.startswith("__")
        ]
        self.check_public_surface(path, node, methods)
        if path.name in self.settings.private_method_free_modules and private_methods:
            self.add(
                path,
                private_methods[0].lineno,
                f"{path.name} may not define private helper methods; delegate "
                "to utils",
            )
        if len(private_methods) > self.settings.max_private_methods_per_class:
            self.add(
                path,
                private_methods[self.settings.max_private_methods_per_class].lineno,
                "class has more than "
                f"{self.settings.max_private_methods_per_class} private methods",
            )
        names = [method.name for method in methods]
        if "__init__" not in names:
            if not self.is_allowed_dataclass(node):
                self.add(path, node.lineno, "class must define __init__")
        elif names[0] != "__init__":
            self.add(
                path,
                methods[names.index("__init__")].lineno,
                "__init__ must be the first method",
            )
        ranks = [
            (
                0
                if method.name == "__init__"
                else (
                    2
                    if method.name.startswith("_") and not method.name.startswith("__")
                    else 1
                )
            )
            for method in methods
        ]
        if ranks != sorted(ranks):
            self.add(
                path,
                methods[
                    next(
                        index
                        for index in range(1, len(ranks))
                        if ranks[index] < ranks[index - 1]
                    )
                ].lineno,
                "method order must be __init__, public and special methods, "
                "then private methods",
            )
        if not self.is_allowed_dataclass(node) and not self.is_exempt_constants(path):
            for item in node.body:
                if isinstance(item, (ast.Assign, ast.AnnAssign)):
                    self.add(
                        path,
                        item.lineno,
                        "class-level values are not allowed; use constants.py or "
                        "instance state",
                    )
                    self.check_class_attribute(path, item)
        for method in methods:
            self.check_method(path, method, instance_required=True)

    def check_method(
        self,
        path: Path,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        instance_required: bool = False,
    ) -> None:
        """Check one method for typing, size, complexity, and compact design."""
        length = (node.end_lineno or node.lineno) - node.lineno + 1
        if length > self.settings.max_method_lines:
            self.add(
                path,
                node.lineno,
                f"method has {length} lines; maximum is "
                f"{self.settings.max_method_lines}",
            )
        arguments = [
            argument
            for argument in (
                *node.args.posonlyargs,
                *node.args.args,
                *node.args.kwonlyargs,
            )
            if argument.arg not in {"self", "cls"}
        ]
        positional = (*node.args.posonlyargs, *node.args.args)
        if instance_required and (not positional or positional[0].arg != "self"):
            self.add(path, node.lineno, "methods must use self as their first argument")
        if instance_required and any(
            isinstance(decorator, ast.Name)
            and decorator.id in {"classmethod", "staticmethod"}
            for decorator in node.decorator_list
        ):
            self.add(
                path,
                node.lineno,
                "classmethod and staticmethod are not allowed; use instance state",
            )
        if len(arguments) > self.settings.max_arguments:
            self.add(
                path,
                node.lineno,
                f"method has {len(arguments)} arguments; maximum is "
                f"{self.settings.max_arguments}",
            )
        if node.args.vararg or node.args.kwarg:
            self.add(
                path,
                node.lineno,
                "variadic arguments are not allowed; use an explicit typed interface",
            )
        docstring = ast.get_docstring(node) or ""
        if not docstring:
            self.add(path, node.lineno, "method is missing a docstring")
        else:
            self.check_summary(path, node, docstring, "docstring summary")
        if arguments and "Args:" not in docstring:
            self.add(path, node.lineno, "method docstring is missing Args")
        if node.name != "__init__" and node.returns is None:
            self.add(path, node.lineno, "method is missing a return annotation")
        if (
            node.name != "__init__"
            and node.returns is not None
            and not self.returns_none(node)
            and "Returns:" not in docstring
        ):
            self.add(path, node.lineno, "method docstring is missing Returns")
        for argument in arguments:
            if argument.annotation is None:
                self.add(
                    path,
                    node.lineno,
                    f"argument '{argument.arg}' is missing a type annotation",
                )
            if (
                self.settings.ban_underscore_arguments
                and argument.arg.startswith("_")
                and not argument.arg.startswith("__")
                and argument.arg != "_"
            ):
                self.add(
                    path,
                    node.lineno,
                    f"underscore-prefixed argument '{argument.arg}' is not allowed",
                )
        branches = sum(
            isinstance(
                child,
                (
                    ast.If,
                    ast.IfExp,
                    ast.For,
                    ast.AsyncFor,
                    ast.While,
                    ast.Try,
                    ast.Match,
                ),
            )
            for child in ast.walk(node)
        )
        if branches > self.settings.max_branches_per_method:
            self.add(
                path,
                node.lineno,
                f"method has {branches} branches; maximum is "
                f"{self.settings.max_branches_per_method}",
            )
        returns = sum(isinstance(child, ast.Return) for child in ast.walk(node))
        if returns > self.settings.max_returns_per_method:
            self.add(
                path,
                node.lineno,
                f"method has {returns} return paths; maximum is "
                f"{self.settings.max_returns_per_method}",
            )
        default_ids = {
            id(child)
            for default in (*node.args.defaults, *node.args.kw_defaults)
            if default is not None
            for child in ast.walk(default)
        }
        for child in ast.walk(node):
            if child is not node and isinstance(child, self.function_nodes):
                self.add(path, child.lineno, "nested functions are not allowed")
            if (
                isinstance(child, ast.Name)
                and isinstance(child.ctx, ast.Store)
                and child.id.startswith("_")
                and child.id != "_"
            ):
                self.add(
                    path, child.lineno, "underscore-prefixed variables are not allowed"
                )
            if (
                self.settings.ban_capitalized_variables
                and isinstance(child, ast.Name)
                and isinstance(child.ctx, ast.Store)
                and any(character.isupper() for character in child.id)
                and not child.id.startswith("__")
            ):
                self.add(
                    path,
                    child.lineno,
                    f"capitalized variable '{child.id}' is not allowed; use "
                    "lower-case names",
                )
            if (
                isinstance(child, ast.Constant)
                and isinstance(child.value, (int, float))
                and not isinstance(child.value, bool)
                and id(child) not in default_ids
                and child.value not in self.settings.allowed_numeric_literals
            ):
                self.add(
                    path,
                    child.lineno,
                    f"hardcoded numeric literal {child.value!r}; move it to "
                    "constants.py or configuration",
                )
        for default in (*node.args.defaults, *node.args.kw_defaults):
            if isinstance(default, self.mutable_nodes):
                self.add(
                    path, default.lineno, "mutable default arguments are not allowed"
                )
        for body in (
            node.body,
            *[
                child.body
                for child in ast.walk(node)
                if isinstance(
                    child,
                    (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith),
                )
            ],
        ):
            terminated = False
            for statement in body:
                if terminated:
                    self.add(
                        path, statement.lineno, "unreachable statements are not allowed"
                    )
                    break
                terminated = isinstance(
                    statement, (ast.Return, ast.Raise, ast.Break, ast.Continue)
                )

    def check_test_file(self, path: Path, tree: ast.Module) -> None:
        """Require compact, class-based tests without mocks or test doubles."""
        test_methods = [
            node
            for node in ast.walk(tree)
            if isinstance(node, self.function_nodes) and node.name.startswith("test_")
        ]
        if len(test_methods) > self.settings.max_tests_per_file:
            self.add(
                path,
                test_methods[self.settings.max_tests_per_file].lineno,
                f"test file has more than {self.settings.max_tests_per_file} tests",
            )
        class_method_ids = {
            id(method)
            for item in tree.body
            if isinstance(item, ast.ClassDef)
            for method in item.body
            if isinstance(method, self.function_nodes)
        }
        for method in test_methods:
            if id(method) not in class_method_ids:
                self.add(
                    path,
                    method.lineno,
                    "tests must be methods on a top-level test class",
                )
        for item in tree.body:
            if (
                isinstance(item, self.function_nodes)
                and not item.name.startswith("test_")
                and not self.is_conftest_hook(path, item)
            ):
                self.add(
                    path,
                    item.lineno,
                    "test helpers must be methods on a class",
                )
        for item in tree.body:
            if (
                isinstance(item, ast.ClassDef)
                and any(
                    isinstance(child, self.function_nodes)
                    and child.name.startswith("test_")
                    for child in item.body
                )
                and not item.name.startswith("Test")
            ):
                self.add(path, item.lineno, "test class names must start with Test")
        self.check_test_doubles(path, tree)
        self.check_stand_in_names(path, tree)
        self.check_mock_terms(path, tree)

    def check_mock_terms(self, path: Path, tree: ast.Module) -> None:
        """Ban mock and test-double vocabulary in names and imports."""
        for node in ast.walk(tree):
            text = ""
            if isinstance(node, ast.Name):
                text = node.id
            elif isinstance(node, ast.Attribute):
                text = node.attr
            elif isinstance(node, ast.alias):
                text = node.name
            elif isinstance(node, ast.arg):
                text = node.arg
            elif isinstance(node, ast.ClassDef):
                text = node.name
            normalized = re.sub(r"[^a-z0-9]+", "_", text.casefold()).strip("_")
            parts = normalized.split("_") if normalized else []
            if text and (
                normalized.startswith(("mock", "fake", "stub", "spy", "dummy"))
                or normalized.endswith(("mock", "fake", "stub", "spy", "dummy"))
                or any(term in parts for term in self.settings.mock_terms)
            ):
                self.add(
                    path,
                    getattr(node, "lineno", 1),
                    f"mock or test-double term '{text}' is not allowed",
                )

    def is_conftest_hook(self, path: Path, node: ast.stmt) -> bool:
        """Return whether a node is the declared pytest_configure entry point."""
        if not isinstance(node, self.function_nodes):
            return False
        declared = f"{path.relative_to(self.root).as_posix()}:{node.name}"
        return declared in self.settings.entry_points or (
            declared == "tests/conftest.py:pytest_configure"
        )

    def stand_in_terms(self) -> tuple[str, ...]:
        """Return the base and extra vocabulary that names a test stand-in."""
        return self.settings.stand_in_terms + self.settings.extra_stand_in_terms

    def check_stand_in_names(self, path: Path, tree: ast.Module) -> None:
        """Flag test classes and functions named for what they stand in for."""
        for node in ast.walk(tree):
            if not isinstance(node, (ast.ClassDef, *self.function_nodes)):
                continue
            spaced = re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", node.name)
            parts = "_".join(re.split(r"[^a-z0-9]+", spaced.casefold())).strip("_")
            padded = f"_{parts}_"
            if any(f"_{term}_" in padded for term in self.stand_in_terms()):
                self.add(
                    path,
                    node.lineno,
                    f"'{node.name}' names a stand-in: use the real collaborator",
                )

    def check_fixtures(self, path: Path, tree: ast.Module, relative: str) -> None:
        """Confine pytest fixtures to the conftest class and shape conftest.py."""
        is_conftest = relative == "tests/conftest.py"
        allowed: set[int] = set()
        for item in tree.body:
            if is_conftest and not (
                self.is_docstring(item)
                or isinstance(item, (ast.Import, ast.ImportFrom))
                or (
                    isinstance(item, ast.ClassDef)
                    and item.name == self.settings.conftest_class
                )
                or self.is_conftest_hook(path, item)
            ):
                self.add(
                    path,
                    item.lineno,
                    f"tests/conftest.py may hold only imports, class "
                    f"{self.settings.conftest_class} and pytest_configure",
                )
            if (
                is_conftest
                and isinstance(item, ast.ClassDef)
                and item.name == self.settings.conftest_class
            ):
                allowed.update(id(m) for m in item.body)
        for node in ast.walk(tree):
            if (
                isinstance(node, self.function_nodes)
                and id(node) not in allowed
                and any(self.is_fixture_decorator(d) for d in node.decorator_list)
            ):
                self.add(
                    path,
                    node.lineno,
                    f"pytest fixtures belong on {self.settings.conftest_class} "
                    "in tests/conftest.py",
                )

    @staticmethod
    def is_fixture_decorator(node: ast.expr) -> bool:
        """Return whether a decorator is ``pytest.fixture`` in any call form."""
        target = node.func if isinstance(node, ast.Call) else node
        if isinstance(target, ast.Attribute):
            return target.attr == "fixture"
        return isinstance(target, ast.Name) and target.id == "fixture"

    def check_test_doubles(self, path: Path, tree: ast.Module) -> None:
        """Flag hand-built replacements of collaborators in test files."""
        settings = self.settings
        factories = set(settings.stub_factories)
        seen: set[int] = set()

        def is_factory_call(node: ast.AST) -> bool:
            if not isinstance(node, ast.Call):
                return False
            func = node.func
            name = func.id if isinstance(func, ast.Name) else getattr(func, "attr", "")
            return name in factories

        def flag(node: ast.AST, message: str = "") -> None:
            if node.lineno not in seen:
                seen.add(node.lineno)
                self.add(
                    path,
                    node.lineno,
                    message
                    or "test double: exercise the real code instead of replacing it",
                )

        for node in ast.walk(tree):
            if is_factory_call(node):
                flag(node)
        if not settings.ban_function_replacement:
            return
        scopes = [
            tree,
            *(n for n in ast.walk(tree) if isinstance(n, self.function_nodes)),
        ]
        for scope in scopes:
            owned = self.own_nodes(scope)
            callables = self.scope_callable_names(scope)
            built = self.constructed_names(owned)
            for node in owned:
                if self.is_test_double_node(node, callables, built, is_factory_call):
                    flag(node)
        if settings.ban_subclass_overrides:
            self.check_subclass_overrides(tree, flag)
        if settings.ban_duck_typed_classes:
            self.check_duck_typed_classes(tree, flag)

    def is_test_double_node(
        self, node: ast.AST, callables: set[str], built: set[str], is_factory_call
    ) -> bool:
        """Return whether one statement or expression replaces a collaborator."""
        settings = self.settings

        def is_callable_value(value: ast.AST | None) -> bool:
            return isinstance(value, ast.Lambda) or (
                isinstance(value, ast.Name) and value.id in callables
            )

        targets = self.assignment_targets(node)
        value = getattr(node, "value", None)
        if any(isinstance(t, (ast.Attribute, ast.Subscript)) for t in targets) and (
            is_callable_value(value) or is_factory_call(value)
        ):
            return True
        if self.is_setattr(node):
            if len(node.args) >= 3 and (
                is_callable_value(node.args[2]) or is_factory_call(node.args[2])
            ):
                return True
            first = node.args[0] if node.args else None
            if settings.ban_foreign_attribute_assignment and not (
                isinstance(first, ast.Name) and first.id in built
            ):
                return True
        if settings.ban_callable_arguments:
            if isinstance(node, ast.Call):
                values = [*node.args, *(k.value for k in node.keywords)]
            elif isinstance(node, ast.Dict):
                values = node.values
            elif isinstance(node, (ast.List, ast.Tuple, ast.Set)):
                values = node.elts
            else:
                values = []
            if any(is_callable_value(item) for item in values):
                return True
        if (
            settings.ban_dynamic_classes
            and isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "type"
            and len(node.args) == 3
        ):
            return True
        if settings.ban_tuple_attribute_assignment and any(
            isinstance(t, (ast.Tuple, ast.List)) and self.has_attribute_target(t)
            for t in targets
        ):
            return True
        return settings.ban_foreign_attribute_assignment and any(
            isinstance(t, ast.Attribute)
            and not (isinstance(t.value, ast.Name) and t.value.id in built)
            for t in targets
        )

    def check_subclass_overrides(self, tree: ast.Module, flag) -> None:
        """Flag test classes that override methods of a package class."""
        roots = self.production_roots()
        imported: set[str] = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                if node.module.split(".")[0] in roots:
                    imported |= {a.asname or a.name for a in node.names}
            elif isinstance(node, ast.Import):
                imported |= {
                    (a.asname or a.name).split(".")[0]
                    for a in node.names
                    if a.name.split(".")[0] in roots
                }
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            for base in cls.bases:
                root = base
                while isinstance(root, (ast.Attribute, ast.Subscript, ast.Call)):
                    root = root.value if not isinstance(root, ast.Call) else root.func
                if not (isinstance(root, ast.Name) and root.id in imported):
                    continue
                name = base.attr if isinstance(base, ast.Attribute) else root.id
                inherited = self.production_methods(name)
                for child in cls.body:
                    if isinstance(child, self.function_nodes) and (
                        child.name in inherited
                        if inherited is not None
                        else not child.name.startswith("test_")
                    ):
                        flag(child)

    def check_duck_typed_classes(self, tree: ast.Module, flag) -> None:
        """Flag test helper classes that copy a package class's public methods.

        A class with no test methods is a stand-in when one of its public
        methods repeats a package method's name and parameter names, or when
        two of its public method names match one package class: it quacks
        like the collaborator it replaces instead of being the collaborator.
        """
        for cls in (n for n in ast.walk(tree) if isinstance(n, ast.ClassDef)):
            mine = self.public_signatures(cls)
            if (
                not mine
                or cls.name.startswith("Test")
                or any(name.startswith("test_") for name in mine)
            ):
                continue
            for name, theirs in self.production_surfaces():
                shared = [method for method in mine if method in theirs]
                exact = [m for m in shared if mine[m] and mine[m] == theirs[m]]
                if exact or len(shared) >= 2:
                    flag(
                        cls,
                        f"'{cls.name}' duck-types package class '{name}': "
                        "use the real class",
                    )
                    break

    def public_signatures(self, cls: ast.ClassDef) -> dict[str, tuple[str, ...]]:
        """Return each public method of a class with its parameter names."""
        return {
            item.name: tuple(
                arg.arg
                for arg in [*item.args.posonlyargs, *item.args.args]
                if arg.arg not in ("self", "cls")
            )
            for item in cls.body
            if isinstance(item, self.function_nodes) and not item.name.startswith("_")
        }

    def production_surfaces(self) -> list[tuple[str, dict[str, tuple[str, ...]]]]:
        """Return every package class with its public method signatures."""
        if self.surfaces is None:
            self.surfaces = []
            for prefix in self.settings.production_prefixes:
                directory = self.root / prefix.rstrip("/")
                for source in (
                    sorted(directory.rglob("*.py")) if directory.is_dir() else []
                ):
                    try:
                        module = ast.parse(source.read_text(encoding="utf-8"))
                    except SyntaxError:
                        continue
                    self.surfaces += [
                        (node.name, self.public_signatures(node))
                        for node in ast.walk(module)
                        if isinstance(node, ast.ClassDef)
                    ]
        return self.surfaces

    def production_roots(self) -> set[str]:
        """Return top-level module names of the package under test."""
        roots: set[str] = set()
        for prefix in self.settings.production_prefixes:
            directory = self.root / prefix.rstrip("/")
            if directory.is_dir():
                roots |= {
                    item.stem if item.is_file() else item.name
                    for item in directory.iterdir()
                    if item.is_dir() or item.suffix == ".py"
                }
        return roots

    def production_methods(self, class_name: str) -> set[str] | None:
        """Return method names of a production class, or None if not found."""
        for prefix in self.settings.production_prefixes:
            directory = self.root / prefix.rstrip("/")
            for source in sorted(directory.rglob("*.py")) if directory.is_dir() else []:
                try:
                    module = ast.parse(source.read_text(encoding="utf-8"))
                except SyntaxError:
                    continue
                for node in ast.walk(module):
                    if isinstance(node, ast.ClassDef) and node.name == class_name:
                        return {
                            item.name
                            for item in node.body
                            if isinstance(item, self.function_nodes)
                        }
        return None

    def scope_callable_names(self, scope: ast.AST) -> set[str]:
        """Return names a scope binds to lambdas or to functions it defines itself."""
        names: set[str] = set()
        pending = list(scope.body)
        while pending:
            node = pending.pop()
            if isinstance(node, self.function_nodes):
                names.add(node.name)
            elif isinstance(node, ast.Assign) and isinstance(node.value, ast.Lambda):
                names |= {t.id for t in node.targets if isinstance(t, ast.Name)}
            elif not isinstance(node, ast.ClassDef):
                pending.extend(ast.iter_child_nodes(node))
        return names

    def own_nodes(self, scope: ast.AST) -> list[ast.AST]:
        """Return the nodes of a scope without descending into nested functions."""
        stack = list(ast.iter_child_nodes(scope))
        owned: list[ast.AST] = []
        while stack:
            node = stack.pop()
            owned.append(node)
            if not isinstance(node, (*self.function_nodes, ast.Lambda)):
                stack.extend(ast.iter_child_nodes(node))
        return owned

    @staticmethod
    def constructed_names(owned: list[ast.AST]) -> set[str]:
        """Return names a scope binds to objects it constructs itself."""
        built = {"self", "cls"}
        for node in owned:
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and isinstance(
                node.value, ast.Call
            ):
                targets = (
                    node.targets if isinstance(node, ast.Assign) else [node.target]
                )
                built |= {t.id for t in targets if isinstance(t, ast.Name)}
            elif isinstance(node, ast.withitem) and isinstance(
                node.optional_vars, ast.Name
            ):
                built.add(node.optional_vars.id)
        return built

    @staticmethod
    def assignment_targets(node: ast.AST) -> list[ast.AST]:
        """Return the flattened targets of an assignment statement."""
        if isinstance(node, ast.Assign):
            raw = list(node.targets)
        elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
            raw = [node.target]
        else:
            return []
        flat: list[ast.AST] = []
        while raw:
            item = raw.pop()
            if isinstance(item, (ast.Tuple, ast.List)):
                flat.append(item)
                raw.extend(item.elts)
            elif isinstance(item, ast.Starred):
                raw.append(item.value)
            else:
                flat.append(item)
        return flat

    @staticmethod
    def has_attribute_target(node: ast.AST) -> bool:
        """Return whether a tuple target writes onto an attribute or subscript."""
        return any(
            isinstance(n, (ast.Attribute, ast.Subscript)) for n in ast.walk(node)
        )

    @staticmethod
    def is_setattr(node: ast.AST) -> bool:
        """Return whether a node is a call to setattr."""
        return (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "setattr"
        )

    def check_file_name_terms(self, path: Path) -> None:
        """Reject retired vocabulary in a file name."""
        lowered_name = path.name.casefold()
        for term in self.settings.forbidden_name_terms:
            if term in lowered_name:
                self.add(
                    path,
                    1,
                    f"forbidden term '{term}' is not allowed in file names",
                )

    def check_forbidden_terms(self, path: Path, tree: ast.Module) -> None:
        """Reject retired vocabulary in identifiers and imports."""
        for node in ast.walk(tree):
            if isinstance(node, ast.alias):
                text = f"{node.name} {node.asname or ''}"
            else:
                text = self.identifier_name(node)
            lowered = text.casefold()
            for term in self.settings.forbidden_name_terms:
                if term in lowered:
                    self.add(
                        path,
                        getattr(node, "lineno", 1),
                        f"forbidden term '{term}' is not allowed",
                    )
                    break

    def check_blank_lines(self, path: Path, tree: ast.Module) -> None:
        """Require two blank lines between top-level definitions."""
        previous: ast.stmt | None = None
        definitions = (*self.function_nodes, ast.ClassDef)
        for node in tree.body:
            if isinstance(node, definitions) and isinstance(previous, definitions):
                first = min([node.lineno, *(d.lineno for d in node.decorator_list)])
                gap = first - (previous.end_lineno or previous.lineno) - 1
                if gap != 2:
                    self.add(
                        path,
                        node.lineno,
                        "top-level definitions must be separated by two blank lines",
                    )
            previous = node

    def check_text_hygiene(self, path: Path, source: str, lines: list[str]) -> None:
        """Enforce line length, whitespace, emoji, and statement-per-line rules."""
        limit = self.settings.max_line_length
        for line_number, line in enumerate(lines, 1):
            if limit and len(line) > limit:
                self.add(
                    path,
                    line_number,
                    f"line has {len(line)} characters; maximum is {limit}",
                )
        if not self.settings.text_hygiene:
            return
        for message, found in (
            ("emoji characters are not allowed", self.emoji_pattern.search),
            ("trailing whitespace is not allowed", self.trailing_pattern.search),
            ("tabs are not allowed; use spaces", self.tab_pattern.search),
        ):
            for line_number, line in enumerate(lines, 1):
                if found(line):
                    self.add(path, line_number, message)
                    break
        if source and (not source.endswith("\n") or source.endswith("\n\n")):
            self.add(path, len(lines), "file must end with exactly one newline")
        try:
            tokens = list(tokenize.generate_tokens(StringIO(source).readline))
        except tokenize.TokenError:
            return
        for token in tokens:
            if token.type == tokenize.OP and token.string == ";":
                self.add(
                    path,
                    token.start[0],
                    "multiple statements on one line are not allowed",
                )
                break

    def check_summary(
        self, path: Path, node: ast.AST, docstring: str, label: str
    ) -> None:
        """Require a docstring summary line that ends with punctuation."""
        if not self.settings.require_docstring_period:
            return
        summary = docstring.strip().splitlines()[0].strip()
        if summary and not summary.endswith((".", ":", "?", "!")):
            self.add(path, node.lineno, f"{label} must end with a period")

    def check_public_surface(
        self, path: Path, node: ast.ClassDef, methods: list[ast.FunctionDef]
    ) -> None:
        """Apply the optional run-method and helper-method caps to a class."""
        public = [
            method
            for method in methods
            if not method.name.startswith("_") and method.name != "__init__"
        ]
        runs = [method for method in public if method.name.startswith("run_")]
        if self.settings.require_run_methods and len(public) > 1 and not runs:
            self.add(
                path,
                node.lineno,
                "class must expose its work through at least one run_* method",
            )
        cap = self.settings.max_helper_methods_per_class
        helpers = [method for method in public if method not in runs]
        if cap and len(helpers) > cap:
            self.add(
                path,
                helpers[cap].lineno,
                f"class has more than {cap} helper methods; expose work "
                "through fewer public methods",
            )

    def check_class_attribute(
        self, path: Path, item: ast.Assign | ast.AnnAssign
    ) -> None:
        """Reject underscore-prefixed and capitalized class attributes."""
        targets = item.targets if isinstance(item, ast.Assign) else [item.target]
        for target in targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id.startswith("_") and not target.id.startswith("__"):
                self.add(
                    path,
                    item.lineno,
                    "underscore-prefixed class attributes are not allowed",
                )
            if any(character.isupper() for character in target.id):
                self.add(
                    path,
                    item.lineno,
                    f"capitalized class attribute '{target.id}' is not allowed",
                )

    def is_allowed_dataclass(self, node: ast.ClassDef) -> bool:
        """Return whether a dataclass is exempt under the repository settings."""
        return self.settings.allow_dataclasses and is_dataclass(node)

    def is_exempt_constants(self, path: Path) -> bool:
        """Return whether constants.py is exempt from class-shape rules."""
        return self.settings.relax_constants_module and path.name == "constants.py"

    def is_test(self, path: Path) -> bool:
        """Return whether a path is a test module."""
        relative = path.relative_to(self.root)
        return "tests" in relative.parts

    @staticmethod
    def is_docstring(node: ast.stmt) -> bool:
        """Return whether a statement is a string docstring."""
        return (
            isinstance(node, ast.Expr)
            and isinstance(node.value, ast.Constant)
            and isinstance(node.value.value, str)
        )

    @staticmethod
    def is_main_guard(node: ast.If) -> bool:
        """Return whether a statement is the module main guard."""
        return (
            isinstance(node.test, ast.Compare)
            and isinstance(node.test.left, ast.Name)
            and node.test.left.id == "__name__"
        )

    @staticmethod
    def returns_none(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """Return whether an annotation is None."""
        return isinstance(node.returns, ast.Constant) and node.returns.value is None

    def add(self, path: Path, line: int, message: str) -> None:
        """Record one violation."""
        self.violations.append((path, line, message))


class RepositoryRules:
    """Check language-independent hygiene rules for every selected file."""

    secret_patterns = (
        ("AWS access key", re.compile(r"\b(?:AKIA|ASIA|AGPA|AIDA|AROA)[0-9A-Z]{16}\b")),
        (
            "private key block",
            re.compile(r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY(?: BLOCK)?-----"),
        ),
        (
            "GitHub token",
            re.compile(
                r"\b(?:gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{50,})"
            ),
        ),
        ("OpenRouter key", re.compile(r"\bsk-or-v1-[A-Za-z0-9]{32,}")),
        ("Anthropic key", re.compile(r"\bsk-ant-[A-Za-z0-9_-]{20,}")),
        ("OpenAI key", re.compile(r"\bsk-proj-[A-Za-z0-9_-]{40,}")),
        ("Hugging Face token", re.compile(r"\bhf_[A-Za-z0-9]{34,}")),
        (
            "Supabase secret key",
            re.compile(r"\b(?:sb_secret_[A-Za-z0-9_-]{20,}|sbp_[a-f0-9]{40})"),
        ),
        (
            "Slack token",
            re.compile(r"\bxox[abposr]-[A-Za-z0-9-]{10,}|\bxapp-\d-[A-Za-z0-9-]{10,}"),
        ),
        (
            "Slack webhook",
            re.compile(
                r"hooks\.slack\.com/services/T[A-Z0-9]+/B[A-Z0-9]+/[A-Za-z0-9]{20,}"
            ),
        ),
    )
    service_role_pattern = re.compile(
        r"\beyJ[A-Za-z0-9_-]{10,}\.(eyJ[A-Za-z0-9_-]{10,})\.[A-Za-z0-9_-]{10,}"
    )
    assignment_pattern = re.compile(
        r"""(?:api[_-]?key|secret|token|passwd|password|access[_-]?key)[\w.-]*["']?"""
        r"""\s*[:=]\s*["']([A-Za-z0-9_\-+/=.]{20,})["']""",
        re.IGNORECASE,
    )
    placeholder_pattern = re.compile(
        r"example|your|placeholder|changeme|xxxx|dummy|sample|redacted|\.\.\.",
        re.IGNORECASE,
    )
    conflict_pattern = re.compile(r"^(?:<{7}|>{7})(?: |$)", re.MULTILINE)
    web_suffixes = (".js", ".mjs", ".cjs", ".css")
    web_name_patterns = {
        "kebab": re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:\.[a-z0-9]+(?:-[a-z0-9]+)*)*"),
        "snake": re.compile(r"[a-z0-9]+(?:_[a-z0-9]+)*(?:\.[a-z0-9]+(?:_[a-z0-9]+)*)*"),
    }
    directory_pattern = re.compile(r"\.?[a-z0-9][a-z0-9_.-]*")

    def __init__(self, root: Path, names: list[str], settings: Settings):
        """Create a hygiene checker for the selected repository files."""
        self.root = root
        self.names = [name for name in names if name not in settings.exclusions]
        self.settings = settings
        self.violations: list[tuple[str, int, str]] = []

    def run(self) -> int:
        """Check every selected file and directory name, then print violations."""
        for name in self.names:
            self.check_name(name)
            self.check_content(name)
        self.check_directory_names()
        for name, line, message in sorted(self.violations):
            print(f"{name}:{line}: {message}")
        if self.violations:
            print(
                f"Repository hygiene checks failed with {len(self.violations)} violation(s)."
            )
            return 1
        print(f"Repository hygiene checks passed for {len(self.names)} file(s).")
        return 0

    def check_name(self, name: str) -> None:
        """Reject tracked environment files, example files, and bad web names."""
        base = Path(name).name
        lowered = base.casefold()
        is_env = (
            lowered == ".env" or lowered.endswith(".env") or lowered.startswith(".env.")
        )
        if self.settings.ban_env_files and is_env:
            self.add(
                name,
                1,
                "environment files must not be committed; document variables in the README",
            )
        elif self.settings.ban_example_files and (
            lowered.startswith("example") or re.search(r"[_.]example(?:\.|$)", lowered)
        ):
            self.add(
                name,
                1,
                f"{base} looks like an example file; document usage in README instead",
            )
        if "conf" in Path(name).parts[:-1] and not base.endswith((".yaml", ".yml")):
            self.add(
                name,
                1,
                "a conf folder holds only folders and YAML; Python constants go in "
                "the package's utils/",
            )
        if base.endswith(self.web_suffixes) and not self.is_exempt(name):
            self.check_web_name(name, base)

    def check_web_name(self, name: str, base: str) -> None:
        """Require lower-case kebab or snake names for JavaScript and CSS files."""
        style = self.settings.web_file_naming
        patterns = (
            list(self.web_name_patterns.values())
            if style == "any"
            else [self.web_name_patterns[style]]
        )
        if not any(pattern.fullmatch(base) for pattern in patterns):
            expected = (
                "lower-case kebab or snake case"
                if style == "any"
                else f"lower-case {style} case"
            )
            self.add(name, 1, f"{base} must use {expected}")

    def check_directory_names(self) -> None:
        """Require every directory name to be lower-case."""
        if not self.settings.enforce_directory_names:
            return
        seen: set[str] = set()
        for name in self.names:
            parts = Path(name).parts[:-1]
            for depth, part in enumerate(parts, 1):
                directory = "/".join(parts[:depth])
                if directory in seen or self.is_exempt(directory):
                    continue
                seen.add(directory)
                if not self.directory_pattern.fullmatch(part):
                    self.add(
                        directory, 1, f"directory name '{part}' must be lower-case"
                    )

    def check_content(self, name: str) -> None:
        """Check size, binary content, conflict markers, and secrets of one file."""
        path = self.root / name
        size = path.stat().st_size
        if size > self.settings.max_file_bytes and not self.matches(
            name, self.settings.large_file_allowed_globs
        ):
            self.add(
                name,
                1,
                f"file is {size} bytes; maximum is {self.settings.max_file_bytes}; "
                "store large data outside the repository",
            )
            return
        data = path.read_bytes()
        if b"\0" in data[:8192]:
            if not self.matches(name, self.settings.binary_allowed_globs):
                self.add(
                    name,
                    1,
                    "binary files must not be committed outside the allowed paths",
                )
            return
        text = data.decode("utf-8", errors="replace")
        if self.settings.ban_conflict_markers:
            self.check_conflict_markers(name, text)
        if self.settings.scan_secrets and not self.matches(
            name, self.settings.secret_allowed_globs
        ):
            self.check_secrets(name, text)

    def check_conflict_markers(self, name: str, text: str) -> None:
        """Reject unresolved merge-conflict markers."""
        match = self.conflict_pattern.search(text)
        if match:
            line = text.count("\n", 0, match.start()) + 1
            self.add(name, line, "unresolved merge-conflict marker")

    def check_secrets(self, name: str, text: str) -> None:
        """Reject credential-shaped strings without printing them."""
        for line_number, line in enumerate(text.splitlines(), 1):
            kind = self.secret_kind(line)
            if kind:
                self.add(
                    name,
                    line_number,
                    f"possible committed secret ({kind}); use environment variables",
                )

    def secret_kind(self, line: str) -> str:
        """Return the kind of secret a line holds, or an empty string."""
        for kind, pattern in self.secret_patterns:
            if pattern.search(line):
                return kind
        for match in self.service_role_pattern.finditer(line):
            if self.is_service_role(match.group(1)):
                return "Supabase service-role key"
        for match in self.assignment_pattern.finditer(line):
            if self.is_high_entropy_literal(match.group(1)):
                return "high-entropy credential literal"
        return ""

    @staticmethod
    def is_service_role(payload: str) -> bool:
        """Return whether a JWT payload grants the Supabase service role."""
        try:
            decoded = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
            return json.loads(decoded).get("role") == "service_role"
        except (ValueError, AttributeError):
            return False

    def is_high_entropy_literal(self, value: str) -> bool:
        """Return whether a quoted literal looks like a random credential."""
        if self.placeholder_pattern.search(value):
            return False
        if not (any(c.isdigit() for c in value) and any(c.isalpha() for c in value)):
            return False
        counts = {character: value.count(character) for character in set(value)}
        entropy = -sum(
            count / len(value) * math.log2(count / len(value))
            for count in counts.values()
        )
        return entropy >= 3.5

    @staticmethod
    def matches(name: str, patterns: tuple[str, ...]) -> bool:
        """Return whether a repository path matches any glob."""
        return any(fnmatch.fnmatch(name, pattern) for pattern in patterns)

    def is_exempt(self, name: str) -> bool:
        """Return whether a path is exempt from the naming rules."""
        return self.matches(name, self.settings.naming_exempt_globs)

    def add(self, name: str, line: int, message: str) -> None:
        """Record one violation."""
        self.violations.append((name, line, message))


class JavaScriptRules:
    """Run the JavaScript code rules that the shared ESLint config and caps define."""

    console_pattern = re.compile(r"\bconsole\.\w+\s*\(|\bdebugger\b")

    def __init__(
        self, root: Path, names: list[str], whole_repo: bool, settings: Settings
    ):
        """Create the JavaScript checks for one repository root."""
        self.root = root
        self.names = names
        self.whole_repo = whole_repo
        self.settings = settings
        self.failures: list[str] = []
        self.double_pattern = re.compile(
            r"(?<![A-Za-z0-9_])("
            + "|".join(map(re.escape, settings.javascript_double_terms))
            + r")(?![A-Za-z0-9_])",
            re.IGNORECASE,
        )
        self.test_call_pattern = re.compile(r"(?<![A-Za-z0-9_])test\(")

    def enabled(self) -> bool:
        """Return whether JavaScript rules apply, from settings or package.json."""
        mode = self.settings.javascript
        if mode in ("on", "off"):
            return mode == "on"
        return (self.root / "package.json").exists()

    def run(self) -> int:
        """Run ESLint, the test caps, the test-double ban, and the file rules."""
        if not self.enabled():
            return 0
        sources = self.selected(self.settings.javascript_source_dirs)
        tests = self.selected(self.settings.javascript_test_dirs)
        if sources or tests:
            self.check_eslint([*sources, *tests])
        if self.whole_repo or tests:
            self.check_tests()
        self.check_directories(sources)
        if self.settings.javascript_ban_console:
            self.check_console(sources)
        self.check_forbidden_names()
        for failure in self.failures:
            print(f"JavaScript code-rule check failed: {failure}")
        scope = "whole repository" if self.whole_repo else "changed files"
        outcome = "failed" if self.failures else "passed"
        print(
            f"JavaScript code-rule checks {outcome} for "
            f"{len(sources) + len(tests)} file(s) ({scope})."
        )
        return 1 if self.failures else 0

    def selected(self, directories: tuple[str, ...]) -> list[str]:
        """Return selected JavaScript files that live under the directories."""
        return sorted(
            name
            for name in self.names
            if name.endswith(".js")
            and name.startswith(tuple(f"{directory}/" for directory in directories))
        )

    def check_eslint(self, files: list[str]) -> None:
        """Lint the selected files with the repository code-rules ESLint config."""
        if not (self.root / self.settings.eslint_config).is_file():
            self.failures.append(f"{self.settings.eslint_config} is missing")
            return
        try:
            lint = subprocess.run(
                [
                    "npx",
                    "--yes",
                    self.settings.eslint,
                    "--config",
                    self.settings.eslint_config,
                    *files,
                ],
                cwd=self.root,
                check=False,
            )
        except OSError as error:
            self.failures.append(f"eslint could not start: {error}")
            return
        if lint.returncode:
            self.failures.append("eslint reported violations")

    def check_tests(self) -> None:
        """Check the test file count, the per-file test cap, and the double ban."""
        directories = [
            self.root / directory
            for directory in self.settings.javascript_test_dirs
            if (self.root / directory).is_dir()
        ]
        files = {
            path
            for directory in directories
            for pattern in self.settings.javascript_test_patterns
            for path in directory.rglob(pattern)
        }
        if len(files) > self.settings.max_javascript_test_files:
            self.failures.append(
                f"test file count is {len(files)}; maximum is "
                f"{self.settings.max_javascript_test_files}"
            )
        for path in sorted(
            {path for directory in directories for path in directory.rglob("*.js")}
        ):
            self.check_test_file(path, path in files)

    def check_test_file(self, path: Path, is_suite: bool) -> None:
        """Ban test-double terms in a test file and cap the tests in a suite."""
        lines = path.read_text(encoding="utf-8").splitlines()
        name = path.relative_to(self.root)
        for number, line in enumerate(lines, start=1):
            if self.double_pattern.search(line):
                self.failures.append(f"{name}:{number}: test double term")
        tests = sum(1 for line in lines if self.test_call_pattern.search(line))
        cap = self.settings.max_javascript_tests_per_file
        if is_suite and tests > cap:
            self.failures.append(f"{name} has more than {cap} tests")

    def check_directories(self, sources: list[str]) -> None:
        """Cap the files held directly in each source folder."""
        cap = self.settings.max_javascript_files_per_directory
        for directory in sorted({str(Path(name).parent) for name in sources}):
            held = [
                item
                for item in (self.root / directory).iterdir()
                if item.is_file() and item.name != ".DS_Store"
            ]
            if cap and len(held) > cap:
                self.failures.append(
                    f"{directory}: folder holds {len(held)} files; maximum is {cap}; "
                    "split it into subfolders"
                )

    def check_console(self, sources: list[str]) -> None:
        """Ban console calls and debugger statements unless ESLint already does."""
        config = self.root / self.settings.eslint_config
        enforced = config.is_file() and all(
            rule in config.read_text(encoding="utf-8")
            for rule in ("no-console", "no-debugger")
        )
        if enforced:
            return
        for name in sources:
            lines = (self.root / name).read_text(encoding="utf-8").splitlines()
            for number, line in enumerate(lines, start=1):
                if not line.lstrip().startswith(
                    ("//", "*", "/*")
                ) and self.console_pattern.search(line):
                    self.failures.append(
                        f"{name}:{number}: console and debugger are not allowed in shipped sources"
                    )

    def check_forbidden_names(self) -> None:
        """Reject forbidden file names such as config.js anywhere in the repository."""
        for name in self.names:
            if Path(name).name in self.settings.javascript_forbidden_names:
                self.failures.append(f"{name}: config.js files are not allowed")


class UnusedCode:
    """Flag production code, parameters and configuration that nothing uses.

    The check reads the whole tracked tree on every run, whatever changed,
    because deleting a caller is what leaves its callee dead. Production
    modules are reached through the import graph from the roots: declared
    ``entry_points``, ``project.scripts``, the modules and ``.py`` paths named
    by workflows, actions, deploy files and YAML (``python -m``, ``python
    path.py``, Hydra ``_target_``), module-path string literals in code,
    tracked Python outside the production and test trees, and
    ``external_api``, which lists what other repositories import. Names are
    resolved by name, not by type: a definition counts as used when any
    reached production module, root script, workflow or config file mentions
    it. Tests never count as use; a definition only tests mention is reported
    as test-only.

    Deliberately parked code is listed in ``[[tool.videre_code_rules.dormant]]``
    with a reason and a ``review_by`` date. A dormant module counts as a root,
    so what it uses stays alive. An expired entry, or one that no longer
    covers a finding, fails the check.
    """

    reference_suffixes = (
        ".yaml",
        ".yml",
        ".toml",
        ".ini",
        ".cfg",
        ".sh",
        ".service",
        ".conf",
    )
    reference_names = ("Dockerfile", "Makefile", "Procfile")
    skipped_references = ("pyproject.toml", "codecov.yml", ".pre-commit-config.yaml")
    plain_decorators = {
        "abstractmethod",
        "cache",
        "cached_property",
        "classmethod",
        "contextmanager",
        "asynccontextmanager",
        "dataclass",
        "deleter",
        "final",
        "getter",
        "lru_cache",
        "overload",
        "override",
        "property",
        "setter",
        "staticmethod",
        "total_ordering",
        "unique",
        "wraps",
    }
    inert_bases = {
        "ABC",
        "Enum",
        "Exception",
        "Generic",
        "IntEnum",
        "KeyError",
        "LookupError",
        "NamedTuple",
        "Protocol",
        "RuntimeError",
        "StrEnum",
        "TypeError",
        "TypedDict",
        "ValueError",
        "object",
    }
    hook_names = {
        "backward",
        "close",
        "compose",
        "configure_callbacks",
        "configure_model",
        "configure_optimizers",
        "decode",
        "default",
        "dispatch_request",
        "emit",
        "encode",
        "extra_repr",
        "filter",
        "flush",
        "format",
        "forward",
        "get",
        "handle",
        "load_state_dict",
        "prepare_data",
        "read",
        "reset_parameters",
        "run",
        "setup",
        "state_dict",
        "teardown",
        "write",
    }
    hook_pattern = re.compile(r"on_\w+|\w+_step|\w+_dataloader|do_[A-Z]+|_\w+_")
    symbol_pattern = re.compile(r"[A-Za-z_]\w*(?:[.:][A-Za-z_]\w*)*")
    dotted_pattern = re.compile(r"(?<![\w./-])[A-Za-z_]\w*(?:\.[A-Za-z_]\w*)+")
    script_pattern = re.compile(r"(?<![\w./-])(?:\./)?([\w./-]+\.py)(?![\w])")
    word_pattern = re.compile(r"[A-Za-z_]\w*")
    import_pattern = re.compile(r"from\s+([\w.]+)\s+import\s+([\w, ]+)")
    comment_pattern = re.compile(r"(?:^|\s)#.*$", re.MULTILINE)

    def __init__(self, root: Path, names: list[str], settings: Settings):
        """Create the unused-code check over every tracked file."""
        self.root = root
        self.settings = settings
        self.names = [name for name in names if name not in settings.exclusions]
        self.violations: list[tuple[str, int, str, str]] = []
        self.trees: dict[str, ast.Module] = {}
        self.nodes: dict[str, list[ast.AST]] = {}
        self.skipped: dict[str, set[int]] = {}
        self.edges: dict[str, set[str]] = {}
        self.modules: dict[str, str] = {}
        self.texts: dict[str, str] = {}
        self.class_counts: dict[str, int] = {}
        self.method_counts: dict[str, int] = {}
        self.callbacks: set[str] = set()
        self.external: set[str] = set()

    def run(self) -> int:
        """Run the unused-code checks and print what nobody uses."""
        self.load()
        entries = self.dormant_entries()
        roots, used = self.roots()
        live = self.reach(roots)
        parked = {
            self.module_of(entry["path"])
            for entry in entries
            if ":" not in entry["path"] and entry["path"] in self.trees
        }
        reached = self.reach(roots | parked)
        self.check_modules(live, reached, parked)
        mentions, tests, imported = self.mentions(reached, used)
        for module in sorted(reached):
            self.check_definitions(module, mentions, tests, imported)
        if self.settings.ban_single_use_helpers:
            self.check_single_use_helpers(reached, used)
        self.check_configuration()
        self.report_dormant(entries)
        for name, line, message, _ in sorted(self.violations):
            print(f"{name}:{line}: {message}")
        if self.violations:
            print(
                f"Unused-code checks failed with {len(self.violations)} violation(s)."
            )
            return 1
        print(
            f"Unused-code checks passed for {len(self.modules)} production module(s)."
        )
        return 0

    def load(self) -> None:
        """Parse every tracked Python file and read every reference file."""
        for name in self.names:
            path = self.root / name
            if name.endswith(".py"):
                try:
                    self.trees[name] = ast.parse(path.read_text(encoding="utf-8"))
                except (SyntaxError, UnicodeDecodeError):
                    continue
                self.nodes[name] = list(ast.walk(self.trees[name]))
                self.skipped[name] = self.docstring_ids(name)
                if self.is_production(name):
                    self.modules[self.module_of(name)] = name
            elif (
                name.endswith(self.reference_suffixes)
                or Path(name).name in self.reference_names
            ) and name not in self.skipped_references:
                try:
                    text = path.read_text(encoding="utf-8")
                except UnicodeDecodeError:
                    continue
                self.texts[name] = self.comment_pattern.sub("", text)
        for name in self.trees:
            self.edges[name] = self.imports(name)
        for name in self.modules.values():
            self.index(name)
        for entry in self.settings.external_api:
            module, _, symbol = entry.partition(":")
            if module in self.modules:
                self.external.update(
                    {symbol} if symbol else self.top_level_names(module)
                )

    def index(self, name: str) -> None:
        """Count the classes and methods of one production file and its callbacks.

        A callback is a name read without being called, such as a method put
        in a dispatch table or handed to ``sorted``; its signature belongs to
        the caller, so its parameters are not checked.
        """
        called = {
            id(node.func) for node in self.nodes[name] if isinstance(node, ast.Call)
        }
        for node in self.nodes[name]:
            if isinstance(node, ast.ClassDef):
                self.class_counts[node.name] = self.class_counts.get(node.name, 0) + 1
                for item in node.body:
                    if isinstance(item, CodeRules.function_nodes):
                        self.method_counts[item.name] = (
                            self.method_counts.get(item.name, 0) + 1
                        )
            elif id(node) in called or not isinstance(
                getattr(node, "ctx", None), ast.Load
            ):
                continue
            elif isinstance(node, ast.Attribute):
                self.callbacks.add(node.attr)
            elif isinstance(node, ast.Name):
                self.callbacks.add(node.id)

    def is_production(self, name: str) -> bool:
        """Return whether a tracked Python file is production code."""
        return name.startswith(self.settings.production_prefixes) and not self.is_test(
            name
        )

    @staticmethod
    def is_test(name: str) -> bool:
        """Return whether a tracked file belongs to the test tree."""
        return "tests" in Path(name).parts

    @staticmethod
    def module_of(name: str) -> str:
        """Return the dotted module a tracked Python file defines."""
        parts = list(Path(name.split(":", 1)[0]).with_suffix("").parts)
        if parts and parts[0] == "src":
            parts = parts[1:]
        if parts and parts[-1] == "__init__":
            parts = parts[:-1]
        return ".".join(parts)

    def resolve(self, dotted: str) -> str:
        """Return the longest production module a dotted reference names."""
        parts = dotted.replace(":", ".").split(".")
        for size in range(len(parts), 0, -1):
            module = ".".join(parts[:size])
            if module in self.modules:
                return module
        return ""

    def dormant_entries(self) -> list[dict]:
        """Validate the dormant table and return its well-formed entries."""
        entries = []
        for entry in self.settings.dormant:
            if not isinstance(entry, dict) or set(entry) != {
                "path",
                "reason",
                "review_by",
            }:
                self.add_setting(
                    str(entry), "dormant entries need exactly path, reason, review_by"
                )
                continue
            path = str(entry["path"])
            try:
                review_by = date.fromisoformat(str(entry["review_by"]))
            except ValueError:
                self.add_setting(path, "dormant review_by must use YYYY-MM-DD")
                continue
            if not str(entry["reason"]).strip():
                self.add_setting(path, "dormant entry needs a reason")
            elif review_by < date.today():
                self.add_setting(
                    path,
                    f"dormant entry expired on {review_by}; delete the code, wire "
                    "it in, or renew the entry with a new reason",
                )
            if path.split(":", 1)[0] not in {*self.trees, *self.texts}:
                self.add_setting(path, "dormant path names no tracked file")
                continue
            entries.append(dict(entry, path=path))
        return entries

    def roots(self) -> tuple[set[str], set[str]]:
        """Return the root modules and the names the roots name directly."""
        roots: set[str] = set()
        used: set[str] = set()
        for entry in self.settings.entry_points:
            path, _, name = entry.partition(":")
            if path in self.trees and self.is_production(path):
                roots.add(self.module_of(path))
            used.add(name)
        for entry in self.settings.external_api:
            module, _, name = entry.partition(":")
            if module in self.modules:
                roots.add(module)
                used.update({name} if name else self.top_level_names(module))
        for script in self.project_scripts():
            module, _, name = script.partition(":")
            roots.add(self.resolve(module))
            used.add(name)
        for text in self.texts.values():
            roots.update(
                self.resolve(token) for token in self.dotted_pattern.findall(text)
            )
            for script in self.script_pattern.findall(text):
                roots.update(
                    self.module_of(name)
                    for name in self.modules.values()
                    if name == script or ("/" in script and name.endswith("/" + script))
                )
        for name in self.trees:
            if not self.is_production(name) and not self.is_test(name):
                roots.update(self.edges[name])
        roots.discard("")
        return roots, used

    def project_scripts(self) -> list[str]:
        """Return the ``module:function`` targets pyproject.toml installs."""
        pyproject = self.root / "pyproject.toml"
        if not pyproject.is_file():
            return []
        project = tomllib.loads(pyproject.read_text(encoding="utf-8")).get(
            "project", {}
        )
        tables = [project.get("scripts", {}), project.get("gui-scripts", {})]
        tables += list(project.get("entry-points", {}).values())
        return [str(target) for table in tables for target in table.values()]

    def top_level_names(self, module: str) -> set[str]:
        """Return every name a module defines or imports at its top level."""
        names: set[str] = set()
        for node in self.trees[self.modules[module]].body:
            if isinstance(node, (ast.ClassDef, *CodeRules.function_nodes)):
                names.add(node.name)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                names.update(
                    (alias.asname or alias.name).split(".")[0] for alias in node.names
                )
            else:
                names.update(target.id for target in self.assigned(node))
        return names

    def imports(self, name: str) -> set[str]:
        """Return the production modules one file imports or names."""
        module = self.module_of(name)
        package = module if name.endswith("__init__.py") else module.rpartition(".")[0]
        found: set[str] = set()
        for node in self.nodes[name]:
            if isinstance(node, ast.Import):
                found.update(self.resolve(alias.name) for alias in node.names)
            elif isinstance(node, ast.ImportFrom):
                base = node.module or ""
                if node.level:
                    anchor = package.split(".")
                    anchor = anchor[: len(anchor) - node.level + 1]
                    base = ".".join([*anchor, *([base] if base else [])])
                found.add(self.resolve(base))
                found.update(
                    f"{base}.{alias.name}"
                    for alias in node.names
                    if f"{base}.{alias.name}" in self.modules
                )
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and self.symbol_pattern.fullmatch(node.value)
                and ("." in node.value or ":" in node.value)
            ):
                found.add(self.resolve(node.value))
        found.discard("")
        found.discard(module)
        return found

    def reach(self, roots: set[str]) -> set[str]:
        """Return every production module the roots import, with its packages."""
        reached: set[str] = set()
        pending = sorted(roots)
        while pending:
            module = pending.pop()
            if module in reached or module not in self.modules:
                continue
            reached.add(module)
            parts = module.split(".")
            pending.extend(".".join(parts[:size]) for size in range(1, len(parts)))
            pending.extend(self.edges[self.modules[module]])
        return reached

    def check_modules(
        self, live: set[str], reached: set[str], parked: set[str]
    ) -> None:
        """Flag production modules no root reaches."""
        tested: set[str] = set()
        for name in self.trees:
            if self.is_test(name):
                tested |= self.edges[name]
        data = {
            Path(name).parent
            for name in self.names
            if not name.endswith(".py") and self.is_production(name)
        }
        for module, name in sorted(self.modules.items()):
            if module in live or (module in reached and module not in parked):
                continue
            if name.endswith("__init__.py") and Path(name).parent in data:
                continue
            if module in tested:
                self.add(
                    name,
                    1,
                    f"module {module} is imported only by tests; delete it with its "
                    "tests, or import it from code that runs",
                    name,
                )
            else:
                self.add(
                    name,
                    1,
                    f"module {module} is not reached from any entry point; delete "
                    "it, or import it from code that runs (other repositories' "
                    "imports go in external_api)",
                    name,
                )

    def mentions(
        self, reached: set[str], used: set[str]
    ) -> tuple[set[str], set[str], dict[str, set[str]]]:
        """Return names used by live code, names used by tests, and re-export use.

        The third value maps a package to the names imported from it by
        anything other than tests, so a package re-export counts as used only
        when something imports it from that package.
        """
        live = set(used)
        tests: set[str] = set()
        imported: dict[str, set[str]] = {}
        for name in self.trees:
            if self.is_production(name) and self.module_of(name) not in reached:
                continue
            found = tests if self.is_test(name) else live
            found |= self.tree_names(name)
            if name.endswith(("/module.py", "_module.py")):
                live.update(
                    node.name
                    for node in self.nodes[name]
                    if isinstance(node, CodeRules.function_nodes)
                    and node.name.startswith("run_")
                )
            prefix = "tests:" if self.is_test(name) else ""
            package_by_alias: dict[str, str] = {}
            for node in self.nodes[name]:
                if isinstance(node, ast.ImportFrom) and node.module:
                    imported.setdefault(prefix + node.module, set()).update(
                        alias.name for alias in node.names
                    )
                    for alias in node.names:
                        package = f"{node.module}.{alias.name}"
                        if package in self.modules:
                            package_by_alias[alias.asname or alias.name] = package
                elif isinstance(node, ast.Import):
                    for alias in node.names:
                        if alias.asname and alias.name in self.modules:
                            package_by_alias[alias.asname] = alias.name
            for node in self.nodes[name]:
                if (
                    isinstance(node, ast.Attribute)
                    and isinstance(node.value, ast.Name)
                    and node.value.id in package_by_alias
                ):
                    imported.setdefault(
                        prefix + package_by_alias[node.value.id], set()
                    ).add(node.attr)
        for text in self.texts.values():
            live.update(self.word_pattern.findall(text))
            for module, names in self.import_pattern.findall(text):
                imported.setdefault(module, set()).update(
                    item.strip() for item in names.split(",")
                )
        for entry in self.settings.external_api:
            module, _, name = entry.partition(":")
            if module in self.modules:
                imported.setdefault(module, set()).update(
                    {name} if name else self.top_level_names(module)
                )
        return live, tests, imported

    def tree_names(self, name: str) -> set[str]:
        """Return the names one module reads, calls, imports or spells out."""
        is_package = name.endswith("__init__.py")
        skipped = self.skipped[name]
        found: set[str] = set()
        for node in self.nodes[name]:
            if isinstance(node, ast.Name) and not isinstance(node.ctx, ast.Store):
                found.add(node.id)
            elif isinstance(node, ast.Attribute) and not isinstance(
                node.ctx, ast.Store
            ):
                found.add(node.attr)
            elif isinstance(node, ast.AugAssign):
                target = node.target
                found.add(target.attr if isinstance(target, ast.Attribute) else "")
            elif isinstance(node, ast.keyword) and node.arg:
                found.add(node.arg)
            elif isinstance(node, ast.ImportFrom) and not is_package:
                found.update(alias.name for alias in node.names)
            elif (
                isinstance(node, ast.Constant)
                and isinstance(node.value, str)
                and id(node) not in skipped
                and self.symbol_pattern.fullmatch(node.value)
            ):
                found.update(re.split(r"[.:]", node.value))
        return found

    def docstring_ids(self, name: str) -> set[int]:
        """Return the ids of docstring and ``__all__`` string constants."""
        skipped: set[int] = set()
        for node in self.nodes[name]:
            body = getattr(node, "body", None)
            if (
                isinstance(body, list)
                and body
                and CodeRules.is_docstring(body[0])
                and isinstance(
                    node, (ast.Module, ast.ClassDef, *CodeRules.function_nodes)
                )
            ):
                skipped.add(id(body[0].value))
            if any(target.id == "__all__" for target in self.assigned(node)):
                skipped.update(id(item) for item in ast.walk(node.value))
        return skipped

    @staticmethod
    def assigned(node: ast.AST) -> list[ast.Name]:
        """Return the plain names a module or class level assignment binds."""
        if isinstance(node, ast.Assign):
            return [target for target in node.targets if isinstance(target, ast.Name)]
        if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            return [node.target]
        return []

    def check_definitions(
        self,
        module: str,
        mentions: set[str],
        tests: set[str],
        imported: dict[str, set[str]],
    ) -> None:
        """Flag unused definitions, re-exports and parameters in one module."""
        name = self.modules[module]
        tree = self.trees[name]
        if name.endswith("__init__.py"):
            self.check_reexports(module, tree, imported)
            return
        classes = self.class_counts
        for node in tree.body:
            if isinstance(node, ast.ClassDef):
                if self.check_use(name, node.name, "class", node, mentions, tests):
                    self.check_members(name, node, mentions, tests, classes)
            elif isinstance(node, CodeRules.function_nodes):
                if self.check_use(name, node.name, "function", node, mentions, tests):
                    self.check_parameters(name, node.name, node, False, classes)
            else:
                for target in self.assigned(node):
                    self.check_use(name, target.id, "constant", target, mentions, tests)

    def check_members(
        self,
        name: str,
        node: ast.ClassDef,
        mentions: set[str],
        tests: set[str],
        classes: dict[str, int],
    ) -> None:
        """Flag unused methods, class constants and parameters of one class."""
        external = node.name in self.external
        framework = any(
            self.base_name(base) not in self.inert_bases
            and self.base_name(base) not in classes
            for base in node.bases
        )
        for item in node.body:
            qualified = f"{node.name}.{getattr(item, 'name', '')}"
            if isinstance(item, CodeRules.function_nodes):
                hook = framework and (
                    item.name in self.hook_names
                    or self.hook_pattern.fullmatch(item.name)
                )
                if external or hook:
                    continue
                kind = "method"
                if self.check_use(
                    name, item.name, kind, item, mentions, tests, qualified
                ):
                    if not framework or item.name == "__init__":
                        self.check_parameters(name, qualified, item, True, classes)
            elif not external:
                for target in self.assigned(item):
                    self.check_use(
                        name,
                        target.id,
                        "class attribute",
                        target,
                        mentions,
                        tests,
                        f"{node.name}.{target.id}",
                    )

    def check_use(
        self,
        name: str,
        symbol: str,
        kind: str,
        node: ast.AST,
        mentions: set[str],
        tests: set[str],
        qualified: str = "",
    ) -> bool:
        """Flag one definition nothing uses; return whether it is in use."""
        qualified = qualified or symbol
        if symbol.startswith("__") and symbol.endswith("__"):
            return True
        if self.registered(node) or symbol in mentions:
            return True
        if symbol in tests:
            message = (
                f"{kind} '{qualified}' is used only by tests; delete it and its "
                "tests, or wire it into production code"
            )
        else:
            message = f"{kind} '{qualified}' is never used; delete it, or wire it in"
        self.add(name, node.lineno, message, f"{name}:{qualified}")
        return False

    def registered(self, node: ast.AST) -> bool:
        """Return whether a decorator call registers the definition with a framework."""
        for decorator in getattr(node, "decorator_list", []):
            if isinstance(decorator, ast.Call):
                callee = self.base_name(decorator.func)
                if callee not in self.plain_decorators:
                    return True
        return False

    def check_parameters(
        self,
        name: str,
        qualified: str,
        node: ast.FunctionDef | ast.AsyncFunctionDef,
        is_method: bool,
        classes: dict[str, int],
    ) -> None:
        """Flag parameters a function never reads."""
        short = qualified.rpartition(".")[2]
        if (
            (short.startswith("__") and short != "__init__")
            or (is_method and self.method_counts.get(short, 0) > 1)
            or short in self.callbacks
            or self.is_stub(node)
            or self.registered(node)
        ):
            return
        decorators = {self.base_name(item) for item in node.decorator_list}
        arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        if is_method and "staticmethod" not in decorators:
            arguments = arguments[1:]
        arguments += [item for item in (node.args.vararg, node.args.kwarg) if item]
        read = {
            item.id
            for statement in node.body
            for item in ast.walk(statement)
            if isinstance(item, ast.Name) and not isinstance(item.ctx, ast.Store)
        }
        if read & {"locals", "vars"}:
            return
        for argument in arguments:
            if argument.arg not in read:
                self.add(
                    name,
                    argument.lineno,
                    f"parameter '{argument.arg}' of '{qualified}' is never read; "
                    "remove it, or use it",
                    f"{name}:{qualified}",
                )

    def check_single_use_helpers(self, reached: set[str], used: set[str]) -> None:
        """Flag live helpers that only one live production module calls.

        Names are resolved by definition: a name bound more than once, or
        called more than once, is shared and stays. A helper one caller owns
        can be inlined there; the exemptions cover names a framework or
        another repository needs, and names reached dynamically from config.
        Deferrals belong in the dormant table with a reason.
        """
        definitions: dict[str, list[tuple[str, ast.AST, str, bool]]] = {}
        for module in sorted(reached):
            name = self.modules[module]
            local_aliases = {
                alias.asname or alias.name.split(".")[0]
                for node in self.trees[name].body
                if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names
                if (
                    (node.module or "") if isinstance(node, ast.ImportFrom) else alias.name
                ).split(".")[0]
                in {known.split(".")[0] for known in self.modules}
            }
            for node in self.trees[name].body:
                if isinstance(node, CodeRules.function_nodes):
                    definitions.setdefault(node.name, []).append((name, node, node.name, False))
                elif isinstance(node, ast.ClassDef):
                    framework = any(
                        self.base_name(base) not in self.inert_bases
                        and (
                            self.base_name(base) not in self.class_counts
                            or self.root_name(base) not in local_aliases | {""}
                        )
                        for base in node.bases
                    )
                    for item in node.body:
                        if isinstance(item, CodeRules.function_nodes):
                            definitions.setdefault(item.name, []).append(
                                (name, item, f"{node.name}.{item.name}", framework)
                            )
        sites: dict[str, tuple[str, int]] = {}
        shared: set[str] = set()
        for module in sorted(reached):
            name = self.modules[module]
            for node in self.nodes[name]:
                if not isinstance(node, ast.Call):
                    continue
                callee = self.base_name(node.func)
                if callee not in definitions:
                    continue
                if callee in sites:
                    shared.add(callee)
                else:
                    sites[callee] = (name, node.lineno)
        dynamic = set(self.code_strings(tests=False))
        for text in self.texts.values():
            dynamic.update(self.word_pattern.findall(text))
        for symbol, definitions_found in definitions.items():
            if len(definitions_found) != 1 or symbol in shared or symbol not in sites:
                continue
            name, node, qualified, interface = definitions_found[0]
            if interface or self.single_use_exempt(symbol, qualified, node, used, dynamic):
                continue
            caller, line = sites[symbol]
            self.add(
                name,
                node.lineno,
                f"helper '{qualified}' has one production call site "
                f"({caller}:{line}); inline it into its caller",
                f"{name}:{qualified}",
            )

    def single_use_exempt(
        self,
        symbol: str,
        qualified: str,
        node: ast.AST,
        used: set[str],
        dynamic: set[str],
    ) -> bool:
        """Return whether a single-call definition must stay where it is."""
        if symbol.startswith("__") and symbol.endswith("__"):
            return True
        if symbol in used or symbol in dynamic or symbol in self.callbacks:
            return True
        if symbol in self.hook_names or self.hook_pattern.fullmatch(symbol):
            return True
        if symbol in self.external or qualified.split(".")[0] in self.external:
            return True
        if self.registered(node) or self.is_stub(node):
            return True
        return bool(
            self.class_counts.get(symbol, 0) or self.method_counts.get(symbol, 0) > 1
        )

    def check_reexports(
        self, module: str, tree: ast.Module, imported: dict[str, set[str]]
    ) -> None:
        """Flag package re-exports nothing imports from the package."""
        name = self.modules[module]
        live = imported.get(module, set())
        tests = imported.get("tests:" + module, set())
        for node in tree.body:
            if not isinstance(node, ast.ImportFrom):
                continue
            for alias in node.names:
                symbol = alias.asname or alias.name
                if symbol in live:
                    continue
                reason = (
                    "only tests import it" if symbol in tests else "nothing imports it"
                )
                self.add(
                    name,
                    node.lineno,
                    f"'{symbol}' is re-exported by {module} but {reason} from there; "
                    "drop the re-export",
                    f"{name}:{symbol}",
                )

    def check_configuration(self) -> None:
        """Flag YAML under a conf folder that nothing composes or names.

        A top-level file is named by its stem; a file in a group by
        ``group: stem``, ``group=stem`` or ``group/stem``. A group whose name
        or one of whose stems production code spells as a string is loaded by
        name at run time, so it counts as referenced. An action file is
        dispatched when production code spells its stem or defines a
        ``run_<stem>`` verb. Hydra keys inside a file are not checked.
        """
        strings = self.code_strings(tests=False)
        verbs = {
            node.name.removeprefix("run_")
            for name in self.trees
            if self.is_production(name)
            for node in self.nodes[name]
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
            and node.name.startswith("run_")
        }
        tested = "\n".join(self.code_strings(tests=True))
        sources = dict(self.texts)
        sources["<code>"] = "\n".join(strings)
        for name in self.texts:
            parts = Path(name).parts
            if (
                not name.endswith((".yaml", ".yml"))
                or "conf" not in parts[:-1]
                or not self.is_production(name)
            ):
                continue
            relative = Path(*parts[len(parts) - parts[::-1].index("conf") :])
            group = relative.parent.as_posix()
            stem = relative.stem
            if name in self.settings.external_api:
                continue
            if group == ".":
                pattern = rf"(?:(?<![\w./-])|conf/){re.escape(stem)}(?![\w-])"
            else:
                pattern = (
                    rf"(?<![\w-]){re.escape(group)}(?:\s*[:=]\s*['\"]?|/)"
                    rf"{re.escape(stem)}(?![\w-])"
                )
            dynamic = group != "." and (
                stem in strings or relative.parent.name in strings
            )
            if not dynamic and not any(
                re.search(pattern, text)
                for source, text in sources.items()
                if source != name
            ):
                reader = (
                    "only tests read it"
                    if re.search(pattern, tested)
                    else "no config, code or workflow composes or names it"
                )
                self.add(
                    name,
                    1,
                    f"config {relative.as_posix()} is unused: {reader}; delete it, "
                    "or compose it in",
                    name,
                )
            elif group == "action" and stem not in strings | verbs:
                self.add(
                    name,
                    1,
                    f"action config '{stem}' has no dispatch in production code; "
                    "delete it, or add the action",
                    name,
                )

    def code_strings(self, tests: bool) -> set[str]:
        """Return the non-docstring string literals of production or test code."""
        return {
            node.value
            for name in self.trees
            if (self.is_test(name) if tests else self.is_production(name))
            for node in self.nodes[name]
            if isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and id(node) not in self.skipped[name]
        }

    def report_dormant(self, entries: list[dict]) -> None:
        """Drop findings a dormant entry covers and flag stale entries."""
        kept = []
        matched: set[str] = set()
        for violation in self.violations:
            key = violation[3]
            covering = [
                entry["path"]
                for entry in entries
                if key == entry["path"]
                or key.startswith(entry["path"] + ":")
                or key.startswith(entry["path"] + ".")
            ]
            matched.update(covering)
            if not covering:
                kept.append(violation)
        self.violations = kept
        for entry in entries:
            if entry["path"] not in matched:
                self.add_setting(
                    entry["path"],
                    "dormant entry covers nothing unused any more; remove it",
                )

    @staticmethod
    def is_stub(node: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
        """Return whether a function body only documents or refuses the call."""
        for statement in node.body:
            if CodeRules.is_docstring(statement) or isinstance(statement, ast.Pass):
                continue
            if isinstance(statement, ast.Expr) and isinstance(
                statement.value, ast.Constant
            ):
                continue
            if isinstance(statement, ast.Raise):
                continue
            return False
        return True

    @staticmethod
    def root_name(node: ast.AST) -> str:
        """Return the leftmost name of a dotted base, or "" for a bare name."""
        if not isinstance(node, ast.Attribute):
            return ""
        while isinstance(node, ast.Attribute):
            node = node.value
        return node.id if isinstance(node, ast.Name) else ""

    @staticmethod
    def base_name(node: ast.AST) -> str:
        """Return the last dotted name of a base, decorator or callee."""
        if isinstance(node, ast.Call):
            node = node.func
        if isinstance(node, ast.Subscript):
            node = node.value
        if isinstance(node, ast.Attribute):
            return node.attr
        return node.id if isinstance(node, ast.Name) else ""

    def add_setting(self, path: str, message: str) -> None:
        """Record a dormant-table violation at its line in pyproject.toml."""
        pyproject = self.root / "pyproject.toml"
        lines = (
            pyproject.read_text(encoding="utf-8").splitlines()
            if pyproject.is_file()
            else []
        )
        line = next(
            (number for number, text in enumerate(lines, 1) if f'"{path}"' in text), 1
        )
        self.violations.append(("pyproject.toml", line, message, "<setting>"))

    def add(self, name: str, line: int, message: str, key: str) -> None:
        """Record one violation with the key a dormant entry matches."""
        self.violations.append((name, line, message, key))


class NameRules:
    """Judge every bound name in the changed files against the naming standard.

    The rules are the house standard (docs/naming.md), the mechanically
    checkable parts of Google Python Style Guide 3.16, and an anti-slop list
    of generic words that say nothing about the domain. Only binding sites
    count: definitions, arguments, assignment, loop, with and except targets,
    dict literal keys, Hydra config keys and workflow input, step and
    artifact names.
    """

    standard = "see docs/naming.md in VidereSports/videre-app"
    wide_kinds = ("function", "class", "argument", "constant", "attribute", "config")
    wide_kinds += ("input",)
    yaml_key_pattern = re.compile(
        r"""^(\s*)(-\s+)?(["']?)([A-Za-z_][\w.-]*)\3\s*:(?:\s+(.*))?$"""
    )
    block_scalar_pattern = re.compile(r"[|>][-+0-9]*\s*(#.*)?$")
    retired_word_exceptions = ("gate_proj",)
    retired_names = {"crps_alpha": "significance_level"}
    generic_nouns = ("cache", "warehouse", "manager", "helper", "helpers", "store")
    generic_nouns += ("utils", "data")
    allowed_folder_names = ("utils",)
    expression_pattern = re.compile(r"\$\{\{.*?\}\}")
    dunders = {
        name
        for kind in (object, type, int, list, dict, BaseException, property)
        for name in dir(kind)
    } | {
        "__all__",
        "__version__",
        "__slots__",
        "__post_init__",
        "__enter__",
        "__exit__",
        "__aenter__",
        "__aexit__",
        "__aiter__",
        "__anext__",
        "__await__",
        "__get__",
        "__set__",
        "__delete__",
        "__missing__",
        "__fspath__",
        "__bool__",
        "__index__",
    }

    def __init__(self, root: Path, names: list[str], settings: Settings, base: str):
        """Create a names checker for the files changed since the base."""
        self.root = root
        self.names = [name for name in names if name not in settings.exclusions]
        self.settings = settings
        self.base = base
        self.retired_pattern = re.compile(
            "|".join(
                f"{term}(s|d|ed|ing)?|{term.removesuffix('e')}ing"
                for term in settings.banned_name_words
            )
        )
        self.abbreviations = dict(
            pair.split(":", 1) for pair in settings.name_abbreviations
        )
        self.acronyms = {
            *settings.name_acronyms,
            *settings.extra_name_acronyms,
        }
        self.violations: list[tuple[str, int, str]] = []

    def run(self) -> int:
        """Check the bound names, new names, added text and new paths of every changed file."""
        for name in self.names:
            text = (self.root / name).read_text(encoding="utf-8", errors="replace")
            base_text = self.base_text(name)
            base_words = set(re.findall(r"\w+", base_text or ""))
            for line, binding, kind, boolean in self.bindings(name, text):
                self.judge(name, line, binding, kind, boolean)
                labels = ("key", "module", "step", "artifact")
                if kind not in labels and binding not in base_words:
                    self.check_generic_nouns(name, line, binding, kind)
            self.check_added_text(name, text, base_text)
            if base_text is None:
                self.check_new_path(name)
        for name, line, message in sorted(set(self.violations)):
            print(f"{name}:{line}: {message}")
        if self.violations:
            print(f"Naming checks failed with {len(self.violations)} violation(s).")
            return 1
        print(f"Naming checks passed for {len(self.names)} file(s).")
        return 0

    def base_text(self, name: str) -> str | None:
        """Return the text of a file at the base, or None when the file is new.

        A file that git detects as renamed or moved since the base is read at
        its old path, so moving a file does not judge its unchanged lines as
        new names.
        """
        statuses = subprocess.run(
            ["git", "diff", "--name-status", "-M", "-z", self.base],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
        ).stdout.split("\0")
        renamed_from = {
            statuses[index + 2]: statuses[index + 1]
            for index, status in enumerate(statuses)
            if status.startswith("R") and index + 2 < len(statuses)
        }
        shown = subprocess.run(
            ["git", "show", f"{self.base}:{renamed_from.get(name, name)}"],
            cwd=self.root,
            check=False,
            capture_output=True,
        )
        return None if shown.returncode else shown.stdout.decode(errors="replace")

    def check_added_text(self, name: str, text: str, base_text: str | None) -> None:
        """Reject retired words and names on lines the base does not have, in any file type.

        A word written alone in quotes or backticks is a mention, as in a list
        of the retired words, and is not flagged.
        """
        base_lines = set((base_text or "").splitlines())
        for number, line in enumerate(text.splitlines(), 1):
            if line in base_lines:
                continue
            for match in re.finditer(r"\w+", line):
                token, before = match.group(), line[match.start() - 1 : match.start()]
                quoted = before in ('"', "'", "`")
                if not (quoted and line[match.end() :].startswith(before)):
                    self.judge_text(name, number, token)

    def judge_text(self, name: str, line: int, token: str) -> None:
        """Reject one word of added text that is a retired name or holds a retired word."""
        if token in self.retired_word_exceptions:
            return
        if token in self.retired_names:
            self.add(
                name,
                line,
                f"text '{token}' is a retired name; write "
                f"'{self.retired_names[token]}'",
            )
        retired = [
            word for word in self.words(token) if self.retired_pattern.fullmatch(word)
        ]
        if retired:
            self.add(
                name,
                line,
                f"text '{token}' uses the retired word '{retired[0]}'; write "
                "evaluation, promotion or videre_model, or reword",
            )

    def check_generic_nouns(
        self, name: str, line: int, binding: str, kind: str
    ) -> None:
        """Reject a generic noun in a name the base does not have."""
        nouns = [word for word in self.words(binding) if word in self.generic_nouns]
        if nouns:
            self.add(
                name,
                line,
                f"{kind} '{binding}' uses the generic noun '{nouns[0]}'; name the job "
                "it does",
            )

    def check_new_path(self, name: str) -> None:
        """Reject a generic noun in a new file name or a new folder name; utils/ is allowed."""
        parts = Path(name).parts
        for depth, part in enumerate(parts[:-1], 1):
            folder = "/".join(parts[:depth])
            exists = subprocess.run(
                ["git", "cat-file", "-e", f"{self.base}:{folder}"],
                cwd=self.root,
                check=False,
                capture_output=True,
            )
            if exists.returncode and part not in self.allowed_folder_names:
                self.check_generic_nouns(folder, 1, part, "folder")
        self.check_generic_nouns(name, 1, parts[-1].split(".")[0], "file")

    def bindings(self, name: str, text: str) -> list[tuple[int, str, str, bool]]:
        """Return the bound names of one file as (line, name, kind, boolean)."""
        path = Path(name)
        prefixes = tuple(prefix.rstrip("/") for prefix in self.settings.check_prefixes)
        if path.suffix == ".py" and name.startswith(prefixes):
            found = [(1, path.stem, "module", False)]
            try:
                self.visit_python(ast.parse(text), "module", found)
            except SyntaxError:
                return found
            return found
        if path.suffix not in (".yaml", ".yml"):
            return []
        if path.parent.as_posix() == ".github/workflows":
            return self.workflow_bindings(text)
        if "conf" in path.parts[:-1]:
            return [
                (line, key, "config", False)
                for line, _, key, _, _ in self.yaml_entries(text)
            ]
        return []

    def visit_python(
        self, node: ast.AST, scope: str, found: list[tuple[int, str, str, bool]]
    ) -> None:
        """Collect the bound names below one node, tracking module, class or function scope."""
        for child in ast.iter_child_nodes(node):
            inner = scope
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                boolean = isinstance(child.returns, ast.Name) and (
                    child.returns.id == "bool"
                )
                found.append((child.lineno, child.name, "function", boolean))
                signature = child.args
                for argument in (
                    *signature.posonlyargs,
                    *signature.args,
                    *signature.kwonlyargs,
                    signature.vararg,
                    signature.kwarg,
                ):
                    if argument:
                        found.append((argument.lineno, argument.arg, "argument", False))
                inner = "function"
            elif isinstance(child, ast.ClassDef):
                found.append((child.lineno, child.name, "class", False))
                inner = "class"
            elif isinstance(child, (ast.Assign, ast.AnnAssign)):
                boolean = self.is_boolean(child.value) or (
                    isinstance(child, ast.AnnAssign)
                    and isinstance(child.annotation, ast.Name)
                    and child.annotation.id == "bool"
                )
                targets = (
                    child.targets if isinstance(child, ast.Assign) else [child.target]
                )
                for target in targets:
                    self.target_bindings(target, scope, boolean, found)
            elif isinstance(child, (ast.For, ast.AsyncFor, ast.comprehension)):
                found.extend(
                    (item.lineno, item.id, "loop", False)
                    for item in ast.walk(child.target)
                    if isinstance(item, ast.Name)
                )
            elif isinstance(child, ast.withitem) and isinstance(
                child.optional_vars, ast.Name
            ):
                found.append(
                    (child.optional_vars.lineno, child.optional_vars.id, "with", False)
                )
            elif isinstance(child, ast.withitem) and child.optional_vars:
                self.target_bindings(child.optional_vars, "function", False, found)
            elif isinstance(child, ast.ExceptHandler) and child.name:
                found.append((child.lineno, child.name, "exception", False))
            elif isinstance(child, ast.Dict):
                found.extend(
                    (key.lineno, key.value, "key", False)
                    for key in child.keys
                    if isinstance(key, ast.Constant)
                    and isinstance(key.value, str)
                    and key.value.isidentifier()
                )
            self.visit_python(child, inner, found)

    def target_bindings(
        self,
        target: ast.AST,
        scope: str,
        boolean: bool,
        found: list[tuple[int, str, str, bool]],
    ) -> None:
        """Collect the names one assignment target binds."""
        if isinstance(target, ast.Name):
            kind = {"module": "constant", "class": "attribute"}.get(scope, "local")
            found.append((target.lineno, target.id, kind, boolean))
        elif (
            isinstance(target, ast.Attribute)
            and isinstance(target.value, ast.Name)
            and target.value.id == "self"
        ):
            found.append((target.lineno, target.attr, "attribute", boolean))
        elif isinstance(target, (ast.Tuple, ast.List)):
            for item in target.elts:
                self.target_bindings(item, scope, False, found)
        elif isinstance(target, ast.Starred):
            self.target_bindings(target.value, scope, False, found)

    def is_boolean(self, value: ast.AST | None) -> bool:
        """Return whether an expression yields a Python bool, not a polars expression."""
        if isinstance(value, ast.Constant):
            return isinstance(value.value, bool)
        if isinstance(value, ast.Compare):
            return not any(
                isinstance(item, ast.Call)
                and isinstance(item.func, ast.Attribute)
                and item.func.attr in ("col", "lit")
                for item in (value.left, *value.comparators)
            )
        if isinstance(value, ast.UnaryOp):
            return isinstance(value.op, ast.Not)
        if isinstance(value, ast.BoolOp):
            return all(self.is_boolean(item) for item in value.values)
        return False

    def yaml_entries(
        self, text: str
    ) -> list[tuple[int, tuple[str, ...], str, str, bool]]:
        """Return each YAML mapping key as (line, parents, key, value, list item).

        The scan is line based so the checker needs no YAML library: it skips
        comments and block scalar bodies and tracks parents by indentation.
        """
        entries = []
        parents: list[tuple[int, str]] = []
        block_indent = -1
        for number, line in enumerate(text.splitlines(), 1):
            indent = len(line) - len(line.lstrip())
            if block_indent >= 0 and (not line.strip() or indent > block_indent):
                continue
            block_indent = -1
            match = self.yaml_key_pattern.match(line)
            if line.lstrip().startswith("#") or not match:
                continue
            key_indent = indent + len(match.group(2) or "")
            while parents and parents[-1][0] >= key_indent:
                parents.pop()
            value = (match.group(5) or "").strip()
            entries.append(
                (
                    number,
                    tuple(key for _, key in parents),
                    match.group(4),
                    value,
                    bool(match.group(2)),
                )
            )
            parents.append((key_indent, match.group(4)))
            if self.block_scalar_pattern.match(value):
                block_indent = key_indent
        return entries

    def workflow_bindings(self, text: str) -> list[tuple[int, str, str, bool]]:
        """Return the dispatch inputs, step names and uploaded artifact names of a workflow."""
        found = []
        uses = ""
        for line, parents, key, value, is_item in self.yaml_entries(text):
            label = self.expression_pattern.sub("", value.split(" #")[0]).strip("'\" ")
            if parents[-2:] in (
                ("workflow_dispatch", "inputs"),
                ("workflow_call", "inputs"),
            ):
                found.append((line, key, "input", False))
            elif parents[-1:] == ("steps",):
                uses = "" if is_item else uses
                uses = value if key == "uses" else uses
                if key == "name" and label:
                    found.append((line, label, "step", False))
            elif parents[-2:] == ("steps", "with") and key == "name" and label:
                if "upload-artifact" in uses:
                    found.append((line, label, "artifact", False))
        return found

    @staticmethod
    def words(name: str) -> list[str]:
        """Split a snake_case, camelCase, kebab-case or spaced name into words."""
        spaced = re.sub(r"([a-z0-9])([A-Z])|([A-Z])([A-Z][a-z])", r"\1\3_\2\4", name)
        return [word for word in re.split(r"[^a-z0-9]+", spaced.casefold()) if word]

    def judge(
        self, name: str, line: int, binding: str, kind: str, boolean: bool
    ) -> None:
        """Apply every naming rule to one bound name."""
        words = self.words(binding)
        exempt = (*self.settings.exempt_names, *self.retired_word_exceptions)
        if not words or binding in exempt:
            return
        if binding.startswith("__"):
            self.check_underscores(name, line, binding, kind)
            if binding.endswith("__"):
                return
        for word in words:
            self.check_word(name, line, binding, kind, word)
        if (
            kind in ("function", "module")
            and binding.lstrip("_").startswith("run_")
            and Path(name).name != "module.py"
            and not Path(name).name.endswith("_module.py")
        ):
            self.add(
                name,
                line,
                f"{kind} '{binding}' starts with the banned run_ prefix; use a "
                "verb that says what it produces",
            )
        self.check_length(name, line, binding, kind)
        self.check_vocabulary(name, line, binding, kind, words)
        collection = words[-1] == "mask" or (
            words[-1].endswith("s") and not words[-1].endswith("ss")
        )
        if boolean and not collection and words[0] not in self.settings.predicate_words:
            self.add(
                name,
                line,
                f"boolean {kind} '{binding}' does not read as a predicate; start it "
                f"with a word such as is_ or has_ (is_{binding.strip('_')})",
            )

    def check_underscores(self, name: str, line: int, binding: str, kind: str) -> None:
        """Reject invented dunder names and double-underscore name mangling."""
        if binding.endswith("__") and binding not in self.dunders:
            self.add(
                name,
                line,
                f"{kind} '{binding}' invents a __dunder__ name, which Python "
                "reserves; drop the underscores (Google 3.16.1)",
            )
        elif not binding.endswith("__"):
            self.add(
                name,
                line,
                f"{kind} '{binding}' uses a double leading underscore; use one "
                "underscore (Google 3.16.2)",
            )

    def check_word(
        self, name: str, line: int, binding: str, kind: str, word: str
    ) -> None:
        """Reject an abbreviated or banned word inside a name."""
        if word in self.abbreviations and word not in self.acronyms:
            self.add(
                name,
                line,
                f"{kind} '{binding}' abbreviates '{word}'; spell it "
                f"'{self.abbreviations[word]}' (Google 3.16)",
            )
        if self.retired_pattern.fullmatch(word):
            self.add(
                name,
                line,
                f"{kind} '{binding}' uses the banned word '{word}'; name what "
                "it holds or does instead",
            )
        if (
            kind == "class"
            and len(word) > 2
            and word in self.acronyms
            and word.capitalize() in re.findall(r"[A-Z][a-z0-9]*", binding)
        ):
            self.add(
                name,
                line,
                f"class '{binding}' writes the acronym '{word.capitalize()}'; "
                f"capitalize it as '{word.upper()}' (Google 3.16.2, PEP 8)",
            )

    def check_length(self, name: str, line: int, binding: str, kind: str) -> None:
        """Reject short wide-scope names and single characters outside their idioms."""
        bare = binding.strip("_")
        private_type = binding.startswith("_") and bare.isupper() and len(bare) == 1
        if bare.casefold() in self.acronyms or private_type:
            return
        if kind in self.wide_kinds and len(bare) < self.settings.min_name_length:
            self.add(
                name,
                line,
                f"{kind} '{binding}' is shorter than "
                f"{self.settings.min_name_length} characters; spell out what it holds",
            )
        elif len(bare) == 1 and kind not in ("loop", "key", "step", "artifact"):
            if bare != {"exception": "e", "with": "f"}.get(kind):
                self.add(
                    name,
                    line,
                    f"{kind} '{binding}' is a single character; only loop "
                    "counters, 'e' for an exception and 'f' for a file are "
                    "(Google 3.16.1)",
                )

    def check_vocabulary(
        self, name: str, line: int, binding: str, kind: str, words: list[str]
    ) -> None:
        """Reject generic, filler and type-named words that say nothing of the domain."""
        if kind in ("key", "loop", "step", "artifact"):
            return
        generic = set(self.settings.generic_name_words)
        qualifiers = set(self.settings.qualifier_name_words)
        verbs = set(self.settings.generic_name_verbs) if kind == "function" else set()
        meaningful = [word for word in words if word not in qualifiers | verbs]
        if words[0] in self.settings.filler_name_words or (
            meaningful
            and all(word in generic for word in meaningful)
            or not meaningful
            and kind == "function"
        ):
            self.add(
                name,
                line,
                f"{kind} '{binding}' says nothing about the domain; name what it "
                "holds or does (anti-slop)",
            )
        if kind == "class" and words[0] == "base":
            self.add(
                name,
                line,
                f"class '{binding}' is named for being a base class; name the "
                "thing it models (anti-slop)",
            )
        if (
            kind != "function"
            and len(words) > 1
            and words[-1] in self.settings.type_name_words
            and words[-2] not in ("to", "as", "from", "into")
        ):
            self.add(
                name,
                line,
                f"{kind} '{binding}' bakes its type '{words[-1]}' into the name; "
                "name what it holds (Google 3.16.1)",
            )

    def add(self, name: str, line: int, message: str) -> None:
        """Record one violation with a pointer to the naming standard."""
        self.violations.append((name, line, f"{message} ({self.standard})"))


class LayoutRules:
    """Check the repository tree for source outside the source roots and loose conf YAML.

    Layout is structural, so this reads every tracked file in both the
    changed-file and ``--all`` modes: a stray folder fails whichever files a
    change touches. Files at the repository root are tooling configuration
    and are not checked.
    """

    def __init__(self, names: list[str], settings: Settings):
        """Create a layout checker for every tracked repository file."""
        self.names = names
        self.settings = settings
        self.violations: list[str] = []

    def run(self) -> int:
        """Check every tracked file, then print violations."""
        for name in self.names:
            self.check_source_root(Path(name))
            self.check_conf_group(Path(name))
            self.check_generated(Path(name))
        for violation in sorted(self.violations):
            print(violation)
        if self.violations:
            print(f"Layout checks failed with {len(self.violations)} violation(s).")
            return 1
        print(f"Layout checks passed for {len(self.names)} file(s).")
        return 0

    def check_source_root(self, path: Path) -> None:
        """Require a source file in a folder to sit under a declared source root."""
        if len(path.parts) < 2 or path.suffix not in self.settings.source_suffixes:
            return
        if path.parts[0] not in self.settings.source_roots:
            self.violations.append(
                f"{path.as_posix()}:1: source file sits in top-level folder "
                f"{path.parts[0]}; move it under one of "
                f"{', '.join(self.settings.source_roots)}"
            )

    def check_generated(self, path: Path) -> None:
        """Reject tracked lock files and generated outputs; they are rebuilt, not committed."""
        lock_names = (
            "uv.lock",
            "package-lock.json",
            "bun.lock",
            "bun.lockb",
            "Cargo.lock",
            "poetry.lock",
            "yarn.lock",
            "pnpm-lock.yaml",
        )
        if path.name in lock_names or path.parts[0] in ("outputs", "reports"):
            self.violations.append(
                f"{path.as_posix()}:1: generated file is tracked; remove it from git "
                "and list it in .gitignore"
            )

    def check_conf_group(self, path: Path) -> None:
        """Allow only config.yaml directly in a conf folder; other YAML sits in a group folder."""
        if path.parent.name != "conf" or path.suffix not in (".yaml", ".yml"):
            return
        if path.name != "config.yaml":
            self.violations.append(
                f"{path.as_posix()}:1: only config.yaml may sit directly in "
                f"{path.parent.as_posix()}; move {path.name} into a config group folder"
            )


class Command:
    """Resolve selected files and execute the checker."""

    def __init__(self, root: Path):
        """Create the command for one repository root."""
        self.root = root

    def run(self, arguments: list[str]) -> int:
        """Parse command-line arguments and run code rules."""
        parser = argparse.ArgumentParser()
        parser.add_argument("--all", action="store_true")
        parser.add_argument("--base", default="origin/main")
        parser.add_argument("--head", default="HEAD")
        parser.add_argument("--fix", action="store_true")
        options = parser.parse_args(arguments)
        try:
            settings = Settings.load(self.root)
        except (OSError, ValueError, TypeError) as error:
            print(f"pyproject.toml:1: invalid code-rule settings: {error}")
            return 2
        names = [
            name
            for name in (
                self.all_names()
                if options.all
                else self.changed_names(options.base, options.head)
            )
            if name not in settings.exclusions
        ]
        statuses = [
            CodeRules(
                self.root, self.python_paths(settings, names), settings, options.fix
            ).run(),
            RepositoryRules(self.root, names, settings).run(),
            JavaScriptRules(self.root, names, options.all, settings).run(),
            UnusedCode(self.root, self.all_names(), settings).run(),
            LayoutRules(
                [name for name in self.all_names() if name not in settings.exclusions],
                settings,
            ).run(),
        ]
        if settings.ban_nonstandard_names and not options.all:
            statuses.append(NameRules(self.root, names, settings, options.base).run())
        return max(statuses)

    def python_paths(self, settings: Settings, names: list[str]) -> list[Path]:
        """Return the Python and configuration files under the checked prefixes."""
        prefixes = tuple(prefix.rstrip("/") for prefix in settings.check_prefixes)
        return sorted(
            self.root / name
            for name in names
            if name.endswith((".py", *settings.config_suffixes))
            and name.startswith(prefixes)
        )

    def all_names(self) -> list[str]:
        """Return every tracked or untracked-but-not-ignored file."""
        return self.git("ls-files", "-z", "--cached", "--others", "--exclude-standard")

    def changed_names(self, base: str, head: str) -> list[str]:
        """Return files added, copied, modified, or renamed since the base."""
        names = set(
            self.git("diff", "--name-only", "-z", "--diff-filter=ACMR", base, head)
        )
        names.update(
            self.git("diff", "--name-only", "-z", "--diff-filter=ACMR", "HEAD")
        )
        names.update(self.git("ls-files", "-z", "--others", "--exclude-standard"))
        return sorted(names)

    def git(self, *arguments: str) -> list[str]:
        """Return the existing files git lists for one command."""
        result = subprocess.run(
            ["git", *arguments],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
        )
        if result.returncode:
            raise SystemExit(result.stderr.strip() or f"git {arguments[0]} failed")
        return sorted(
            {
                name
                for name in result.stdout.split("\0")
                if name and (self.root / name).is_file()
            }
        )


if __name__ == "__main__":
    raise SystemExit(Command(Path.cwd().resolve()).run(sys.argv[1:]))
