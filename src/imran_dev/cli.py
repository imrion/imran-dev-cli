
from __future__ import annotations

import argparse
import io
import os
import shutil
import subprocess
import tempfile
import urllib.request
import zipfile

from pathlib import Path, PurePosixPath


GITHUB_REPO = "imrion/Django-React-Template-for-Cli"
GITHUB_BRANCH = "main"

EXCLUDED_DIRS = {
    ".venv", "venv", "node_modules", "__pycache__", ".git",
    ".pytest_cache", ".mypy_cache", ".ruff_cache", ".vite",
    "dist", "build",
}

EXCLUDED_FILES = {"db.sqlite3", "local.sqlite3"}


def get_cache_dir() -> Path:
    """Return the OS-specific template cache directory."""

    if os.name == "nt":
        base = Path(
            os.environ.get("LOCALAPPDATA", Path.home())
        )
    else:
        base = Path(
            os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")
        )

    return base / "imran-dev" / "templates" / "django-react"


def is_valid_template(path: Path) -> bool:
    return (
        (path / "backend" / "manage.py").is_file()
        and (path / "frontend" / "package.json").is_file()
    )


def download_template(force_update: bool = False) -> Path:
    """Download and cache the GitHub starter template."""

    cache_dir = get_cache_dir()

    if not force_update and is_valid_template(cache_dir):
        print("\nUsing cached GitHub template...", flush=True)
        return cache_dir

    archive_url = (
        f"https://github.com/{GITHUB_REPO}/archive/"
        f"refs/heads/{GITHUB_BRANCH}.zip"
    )

    print("\nDownloading template from GitHub...", flush=True)

    request = urllib.request.Request(
        archive_url,
        headers={"User-Agent": "imran-dev-cli"}
    )

    with urllib.request.urlopen(request, timeout=60) as response:
        archive_data = response.read()

    cache_dir.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(
        dir=cache_dir.parent
    ) as temporary_directory:

        extracted_dir = Path(temporary_directory) / "template"
        extracted_dir.mkdir()

        with zipfile.ZipFile(io.BytesIO(archive_data)) as archive:

            for info in archive.infolist():
                parts = PurePosixPath(info.filename).parts

                # Remove the GitHub archive's top-level folder.
                if len(parts) < 2:
                    continue

                relative_path = Path(*parts[1:])

                # Prevent unsafe archive paths.
                if (
                    relative_path.is_absolute()
                    or ".." in relative_path.parts
                ):
                    raise ValueError(
                        "Unsafe path found in GitHub archive."
                    )

                if not relative_path.parts:
                    continue

                destination = extracted_dir / relative_path

                if info.is_dir():
                    destination.mkdir(
                        parents=True,
                        exist_ok=True
                    )
                    continue

                destination.parent.mkdir(
                    parents=True,
                    exist_ok=True
                )

                with archive.open(info) as source:
                    with destination.open("wb") as target:
                        shutil.copyfileobj(source, target)

        if not is_valid_template(extracted_dir):
            raise RuntimeError(
                "Downloaded GitHub repository has an "
                "invalid template structure."
            )

        # Replace the old cache only after successful extraction.
        if cache_dir.exists():
            shutil.rmtree(cache_dir)

        shutil.move(str(extracted_dir), str(cache_dir))

    print(
        "GitHub template downloaded successfully.",
        flush=True
    )

    return cache_dir


def ignore_generated(
    _directory: str,
    names: list[str]
) -> list[str]:

    ignored = []

    for name in names:
        if name in EXCLUDED_DIRS or name in EXCLUDED_FILES:
            ignored.append(name)

        elif name.endswith((".pyc", ".pyo")):
            ignored.append(name)

    return ignored


def run(command: list[str], cwd: Path) -> None:

    print(f"\n> {' '.join(command)}", flush=True)

    if os.name == "nt" and command[0] in {"npm", "npx"}:
        command = ["cmd", "/c", *command]

    subprocess.run(command, cwd=cwd, check=True)


def main() -> int:

    parser = argparse.ArgumentParser(
        prog="imran-dev",
        description="Create a ready-to-use Django + React project."
    )

    parser.add_argument(
        "project",
        help="New project folder name or full destination path"
    )

    parser.add_argument(
        "--template",
        type=Path,
        default=None,
        help="Use a local template folder instead of GitHub"
    )

    parser.add_argument(
        "--update-template",
        action="store_true",
        help="Download the latest template from GitHub"
    )

    args = parser.parse_args()

    if args.template and args.update_template:
        parser.error(
            "--template and --update-template "
            "cannot be used together."
        )

    if args.template:
        source = args.template.expanduser().resolve()
    else:
        source = download_template(
            force_update=args.update_template
        )

    raw_target = Path(args.project).expanduser()

    target = (
        (Path.cwd() / raw_target).resolve()
        if not raw_target.is_absolute()
        else raw_target.resolve()
    )

    if not is_valid_template(source):
        print(f"\nInvalid template folder:\n{source}")
        return 1

    if target == source or source in target.parents:
        print(
            "Choose a destination outside the template folder."
        )
        return 1

    if target.exists() and any(target.iterdir()):
        print(
            f"Destination already exists and is not empty:\n{target}"
        )
        return 1

    target.parent.mkdir(parents=True, exist_ok=True)

    print(
        "\n[1/5] Copying your starter project...",
        flush=True
    )

    shutil.copytree(
        source,
        target,
        dirs_exist_ok=True,
        ignore=ignore_generated
    )

    # Initialize a separate Git repository for the new project.
    print(
        "\n[2/5] Initializing Git repository...",
        flush=True
    )

    run(["git", "init"], target)

    backend = target / "backend"
    frontend = target / "frontend"

    print(
        "\n[3/5] Installing backend dependencies with uv...",
        flush=True
    )

    run(["uv", "sync"], backend)

    print(
        "\n[4/5] Creating a fresh Django database...",
        flush=True
    )

    run(
        ["uv", "run", "python", "manage.py", "migrate"],
        backend
    )

    print(
        "\n[5/5] Installing frontend dependencies with npm...",
        flush=True
    )

    if (frontend / "package-lock.json").exists():
        run(["npm", "ci"], frontend)
    else:
        run(["npm", "install"], frontend)

    print("\n" + "=" * 62)
    print("SUCCESS! Your Django + React project is ready.")
    print(f"\nProject folder:\n{target}")

    print("\nGit repository initialized successfully.")

    print("\nNow run:")
    print(f'  cd "{target}"')
    print("  code .")

    print("\nStart backend and frontend in two terminals:")
    print(
        '  Backend:  cd backend && '
        'uv run python manage.py runserver'
    )
    print(
        '  Frontend: cd frontend && npm run dev'
    )

    print("=" * 62)

    return 0


if __name__ == "__main__":

    try:
        raise SystemExit(main())

    except subprocess.CalledProcessError as exc:

        print(
            f"\nSetup stopped because a command failed "
            f"(exit code {exc.returncode})."
        )

        raise SystemExit(exc.returncode)

    except Exception as exc:

        print(f"\nError: {exc}")

        raise SystemExit(1)
