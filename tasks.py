"""Cross-platform project tasks for Week 03 target (invoke).

Usage:
    python -m pip install invoke
    inv --list
    inv setup
    inv ingest
    inv build-index
    inv eval-e2e
"""

from __future__ import annotations

import os
import shutil
import sys
from pathlib import Path

from invoke import Collection, Context, task

IS_WINDOWS = sys.platform == "win32"

VENV_DIR = Path(".venv")
VENV_BIN = VENV_DIR / ("Scripts" if IS_WINDOWS else "bin")
VENV_PYTHON = VENV_BIN / ("python.exe" if IS_WINDOWS else "python")
INSTALLED_MARKER = VENV_DIR / ".installed"

DEFAULT_CONFIG = Path("configs/baseline.yaml")
DEFAULT_QUESTION = "Button 组件怎么使用？"
DEFAULT_SOURCE_DIR = Path("raw/ant-design-vue")
DEFAULT_DOCS_FILE = Path("data/processed/docs.jsonl")
DEFAULT_INDEX_DIR = Path("data/index")
DEFAULT_EVAL_FILE = Path("eval/antdv_eval.jsonl")


def _quote(value: str | Path) -> str:
    text = str(value)
    if IS_WINDOWS:
        escaped = text.replace('"', '\\"')
        return f'"{escaped}"'
    import shlex

    return shlex.quote(text)


def _ensure_venv(c: Context) -> None:
    if VENV_PYTHON.exists():
        return
    c.run(f"{_quote(sys.executable)} -m venv {_quote(VENV_DIR)}")


def _ensure_installed(c: Context) -> None:
    _ensure_venv(c)
    if INSTALLED_MARKER.exists():
        return
    c.run(f"{_quote(VENV_PYTHON)} -m pip install --upgrade pip")
    c.run(f"{_quote(VENV_PYTHON)} -m pip install -e .[dev]")
    INSTALLED_MARKER.touch()


def _rm_tree(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)


@task
def setup(c: Context) -> None:
    """Create venv and install dependencies."""
    _ensure_installed(c)


@task
def test(c: Context) -> None:
    """Run pytest (if tests/ exists)."""
    _ensure_installed(c)
    tests_dir = Path("tests")
    if not tests_dir.exists():
        print("No tests/ directory found; skipping.")
        return
    c.run(f"{_quote(VENV_PYTHON)} -m pytest {_quote(tests_dir)} -v")


@task
def lint(c: Context) -> None:
    """Run ruff check."""
    _ensure_installed(c)
    targets = ["src"]
    if Path("tests").exists():
        targets.append("tests")
    c.run(f"{_quote(VENV_PYTHON)} -m ruff check {' '.join(_quote(t) for t in targets)}")


@task
def format(c: Context) -> None:
    """Run ruff formatter."""
    _ensure_installed(c)
    targets = ["src"]
    if Path("tests").exists():
        targets.append("tests")
    c.run(f"{_quote(VENV_PYTHON)} -m ruff format {' '.join(_quote(t) for t in targets)}")


@task
def ingest(
    c: Context,
    source: str = str(DEFAULT_SOURCE_DIR),
    output: str = str(DEFAULT_DOCS_FILE),
) -> None:
    """Ingest documents from source repo to JSONL."""
    _ensure_installed(c)
    c.run(
        " ".join(
            [
                _quote(VENV_PYTHON),
                "-m",
                "raglab.demo.cli",
                "ingest",
                "--source",
                _quote(source),
                "--output",
                _quote(output),
            ]
        )
    )


@task(name="build-index")
def build_index(
    c: Context,
    config: str = str(DEFAULT_CONFIG),
    docs: str = str(DEFAULT_DOCS_FILE),
    index: str = str(DEFAULT_INDEX_DIR),
) -> None:
    """Build retrieval index."""
    _ensure_installed(c)
    c.run(
        " ".join(
            [
                _quote(VENV_PYTHON),
                "-m",
                "raglab.demo.cli",
                "build-index",
                "--config",
                _quote(config),
                "--docs",
                _quote(docs),
                "--index",
                _quote(index),
            ]
        )
    )


@task(name="preview-chunks")
def preview_chunks(
    c: Context,
    config: str = str(DEFAULT_CONFIG),
    docs: str = str(DEFAULT_DOCS_FILE),
    doc_id: str = "",
    limit: int = 0,
    output: str = "",
) -> None:
    """Preview chunk results for a given config."""
    _ensure_installed(c)
    cmd_parts = [
        _quote(VENV_PYTHON),
        "-m",
        "raglab.demo.cli",
        "preview-chunks",
        "--config",
        _quote(config),
        "--docs",
        _quote(docs),
    ]
    if doc_id:
        cmd_parts.extend(["--doc-id", _quote(doc_id)])
    if limit:
        cmd_parts.extend(["--limit", str(limit)])
    if output:
        cmd_parts.extend(["--output", _quote(output)])
    c.run(" ".join(cmd_parts))


@task
def ask(
    c: Context,
    question: str = DEFAULT_QUESTION,
    config: str = str(DEFAULT_CONFIG),
    index: str = str(DEFAULT_INDEX_DIR),
) -> None:
    """Ask a question via retrieval + generation."""
    _ensure_installed(c)
    c.run(
        " ".join(
            [
                _quote(VENV_PYTHON),
                "-m",
                "raglab.demo.cli",
                "ask",
                _quote(question),
                "--config",
                _quote(config),
                "--index",
                _quote(index),
            ]
        )
    )


@task(name="ask-debug")
def ask_debug(
    c: Context,
    question: str = DEFAULT_QUESTION,
    config: str = str(DEFAULT_CONFIG),
    index: str = str(DEFAULT_INDEX_DIR),
) -> None:
    """Ask a question with debug markdown report -> results/ask/."""
    _ensure_installed(c)
    c.run(
        " ".join(
            [
                _quote(VENV_PYTHON),
                "-m",
                "raglab.demo.cli",
                "ask-debug",
                _quote(question),
                "--config",
                _quote(config),
                "--index",
                _quote(index),
            ]
        )
    )


@task(name="eval-retrieval")
def eval_retrieval(
    c: Context,
    config: str = str(DEFAULT_CONFIG),
    eval_file: str = str(DEFAULT_EVAL_FILE),
    index: str = str(DEFAULT_INDEX_DIR),
) -> None:
    """Run retrieval evaluation."""
    _ensure_installed(c)
    Path("results").mkdir(parents=True, exist_ok=True)
    c.run(
        " ".join(
            [
                _quote(VENV_PYTHON),
                "-m",
                "raglab.demo.cli",
                "eval-retrieval",
                "--config",
                _quote(config),
                "--eval-file",
                _quote(eval_file),
                "--index",
                _quote(index),
            ]
        )
    )


@task(name="eval-e2e")
def eval_e2e(
    c: Context,
    config: str = str(DEFAULT_CONFIG),
    eval_file: str = str(DEFAULT_EVAL_FILE),
    index: str = str(DEFAULT_INDEX_DIR),
    quality: bool = False,
) -> None:
    """Run end-to-end evaluation."""
    _ensure_installed(c)
    Path("results").mkdir(parents=True, exist_ok=True)
    cmd_parts = [
        _quote(VENV_PYTHON),
        "-m",
        "raglab.demo.cli",
        "eval-e2e",
        "--config",
        _quote(config),
        "--eval-file",
        _quote(eval_file),
        "--index",
        _quote(index),
    ]
    if quality:
        cmd_parts.append("--quality")
    c.run(" ".join(cmd_parts))


@task
def ablation(c: Context) -> None:
    """Run ablation experiments for each config in configs/."""
    configs_dir = Path("configs")
    config_files = sorted(configs_dir.glob("*.yaml"))
    if not config_files:
        print("No configs/*.yaml found; skipping.")
        return

    # Map config stem to index directory (same chunking+mode share one index)
    INDEX_MAP: dict[str, str] = {
        "baseline": "data/index_baseline",
        "chunk_header": "data/index_chunk_header",
    }
    HYBRID_INDEX = "data/index_hybrid_rrf"

    built: set[str] = set()
    for cfg in config_files:
        index_dir = INDEX_MAP.get(cfg.stem, HYBRID_INDEX)
        if index_dir not in built:
            print(f"\n=== Building index: {index_dir} (from {cfg.name}) ===")
            build_index(c, config=str(cfg), index=index_dir)
            built.add(index_dir)
        print(f"\n=== Evaluating: {cfg.name} (index: {index_dir}) ===")
        eval_retrieval(c, config=str(cfg), index=index_dir)
        eval_e2e(c, config=str(cfg), index=index_dir)


@task(name="ablation-retrieval-qe")
def ablation_retrieval_qe(c: Context) -> None:
    """Run retrieval-only ablation for QE configs."""
    qe_whitelist = ["hybrid_rrf", "qe_expansion", "qe_self_query"]
    hyde_track = ["dense_only_header", "qe_hyde"]
    hybrid_index = Path("data/index_hybrid_rrf")
    dense_index = Path("data/index_dense")

    if not hybrid_index.exists():
        print(f"[BUILD] Building hybrid index: {hybrid_index}")
        build_index(c, config="configs/hybrid_rrf.yaml", index=str(hybrid_index))

    for stem in qe_whitelist:
        cfg_path = Path("configs") / f"{stem}.yaml"
        if not cfg_path.exists():
            print(f"[SKIP] {cfg_path} not found")
            continue
        print(f"\n=== QE Phase B (retrieval-only): {stem} ===")
        eval_retrieval(c, config=str(cfg_path), index=str(hybrid_index))

    print("\n=== HyDE 旁路实验（对比 dense 基线，独立轨道）===")
    for stem in hyde_track:
        cfg_path = Path("configs") / f"{stem}.yaml"
        if not cfg_path.exists():
            print(f"[SKIP] {cfg_path} not found")
            continue
        if not dense_index.exists():
            print(f"[BUILD] Building dense-only index: {dense_index}")
            build_index(c, config=str(cfg_path), index=str(dense_index))
        print(f"\n=== HyDE Track (retrieval-only): {stem} ===")
        eval_retrieval(c, config=str(cfg_path), index=str(dense_index))


@task
def clean(c: Context) -> None:
    """Remove generated artifacts."""
    _rm_tree(Path("data"))
    _rm_tree(Path("results"))
    _rm_tree(Path(".pytest_cache"))
    _rm_tree(Path(".ruff_cache"))
    for base in [Path("src"), Path("tests")]:
        if not base.exists():
            continue
        for pycache in base.rglob("__pycache__"):
            _rm_tree(pycache)


@task(name="clean-all")
def clean_all(c: Context) -> None:
    """Clean artifacts and remove venv."""
    clean(c)
    _rm_tree(VENV_DIR)


@task(name="check-embed")
def check_embed(c: Context, args: str = "") -> None:
    """Run scripts/check_embed.py (supports args string)."""
    _ensure_installed(c)
    cmd = f"{_quote(VENV_PYTHON)} scripts/check_embed.py"
    if args:
        cmd += f" {args}"
    c.run(cmd)


@task(name="check-rerank")
def check_rerank(c: Context, args: str = "") -> None:
    """Run scripts/check_rerank.py (supports args string)."""
    _ensure_installed(c)
    cmd = f"{_quote(VENV_PYTHON)} scripts/check_rerank.py"
    if args:
        cmd += f" {args}"
    c.run(cmd)


@task(name="check-llm")
def check_llm(c: Context, args: str = "") -> None:
    """Run scripts/check_llm.py (supports args string)."""
    _ensure_installed(c)
    cmd = f"{_quote(VENV_PYTHON)} scripts/check_llm.py"
    if args:
        cmd += f" {args}"
    c.run(cmd)


# ---------------------------------------------------------------------------
# Windows fix: invoke defaults to shell="cmd.exe" (relative path), which
# CreateProcess cannot resolve. Provide the absolute path instead.
# ---------------------------------------------------------------------------
ns = Collection.from_module(sys.modules[__name__])
if IS_WINDOWS:
    _win_shell = os.environ.get("COMSPEC") or str(
        Path(os.environ.get("SYSTEMROOT", r"C:\WINDOWS")) / "system32" / "cmd.exe"
    )
    ns.configure({"run": {"shell": _win_shell}})
