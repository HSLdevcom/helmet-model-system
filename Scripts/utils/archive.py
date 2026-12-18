"""Save the code and inputs used by the current model run."""

import json
import os
import sys
import tempfile
from datetime import datetime
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


ARCHIVE_NAME = "model-system-archive.zip"
_SKIP_DIRS = {".git", ".pytest_cache", ".vscode", "__pycache__"}
_SKIP_FILES = {".env"}


def _add_tree(archive, source, prefix, excluded_dirs=()):
    """Add a directory without caches or generated test results."""
    source = Path(source).resolve()
    excluded_dirs = [Path(path).resolve() for path in excluded_dirs]
    excluded_dirs = [path for path in excluded_dirs if path.is_relative_to(source)]
    for root, dirs, files in os.walk(source):
        root = Path(root)
        dirs[:] = [name for name in dirs
                   if name not in _SKIP_DIRS
                   and not any((root / name).is_relative_to(path)
                               for path in excluded_dirs)
                   and (root / name).relative_to(source).as_posix()
                   not in {"Scripts/tests/test_data/Results",
                           "Scripts/tests/test_data/Base_input_data"}]
        for name in files:
            if (name in _SKIP_FILES or name.endswith(".pyc")
                    or Path(name).suffix.lower() in {".emp", ".log"}
                    or ".log." in name.lower()):
                continue
            path = root / name
            archive.write(path, f"{prefix}/{path.relative_to(source).as_posix()}")


def archive_run(args, source_root):
    """Replace this scenario's archive with a snapshot of the current run."""
    source_root = Path(source_root).resolve()
    results_root = Path(args.results_path).resolve()
    scenario_dir = (Path(args.results_path) / args.scenario_name).resolve()
    excluded_results = results_root if results_root != source_root else scenario_dir
    scenario_dir.mkdir(parents=True, exist_ok=True)
    archive_path = scenario_dir / ARCHIVE_NAME
    with tempfile.NamedTemporaryFile(
            dir=scenario_dir, prefix="model-system-archive-",
            suffix=".tmp", delete=False) as temp_file:
        temp_path = Path(temp_file.name)
    try:
        with ZipFile(temp_path, "w", compression=ZIP_DEFLATED) as archive:
            _add_tree(archive, source_root, "model-system",
                      (excluded_results, args.baseline_data_path))
            _add_tree(archive, args.forecast_data_path, "inputs/forecast",
                      (excluded_results,))
            archive.writestr("manifest.json", json.dumps({
                "archived_at": datetime.now().astimezone().isoformat(),
                "source_root": str(source_root),
                "baseline_data_path": str(Path(args.baseline_data_path).resolve()),
                "forecast_data_path": str(Path(args.forecast_data_path).resolve()),
                "emme_path": str(Path(args.emme_path).resolve()) if args.emme_path else None,
                "python_version": sys.version,
                "arguments": vars(args),
            }, indent=2, default=str))
        os.replace(temp_path, archive_path)
    finally:
        if temp_path.exists():
            temp_path.unlink()
    return archive_path
