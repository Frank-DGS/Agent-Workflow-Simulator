"""Build course and team ZIPs from the tracked files of a clean checkout."""
import argparse
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
TEAM_ONLY = {
    ".gitattributes", ".gitignore", "AGENTS.md", "docs/package.py",
    "docs/delivery.md", "docs/development_log.md", "docs/presentation_guide.md",
    "docs/project_plan.md",
}


def package(output: Path) -> None:
    paths = subprocess.check_output(["git", "ls-files", "-z"], cwd=ROOT)
    # Avoid embedding earlier releases or reading the output while writing it.
    files = sorted(path for path in paths.decode().split("\0")
                   if path and not path.lower().endswith(".zip"))
    if any(name.endswith(".npz") for name in files):
        raise ValueError("Unexpected tracked trace files")
    output.mkdir(parents=True, exist_ok=True)
    for name in ("学号-姓名.zip", "Agent-Workflow-Simulator-handoff.zip"):
        course = name == "学号-姓名.zip"
        with ZipFile(output / name, "w", compression=ZIP_DEFLATED) as archive:
            for path in files:
                if course and path in TEAM_ONLY:
                    continue
                if path == "README.md":
                    lines = (ROOT / path).read_text(encoding="utf-8").splitlines(True)
                    archive.writestr(path, "".join(
                        line for line in lines
                        if not line.startswith("下载压缩包")
                        and not (course and line.startswith("组内资料包括"))
                    ))
                else:
                    archive.write(ROOT / path, path)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="Directory for both ZIPs")
    package(parser.parse_args().output)
