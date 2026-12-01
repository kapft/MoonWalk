# Build the MoonWalk onedir executable with PyInstaller.
import subprocess
import sys
from moonwalk.config import APP_DIR


def main():
    command = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconsole",
        "--onedir",
        "--noconfirm",
        "--name",
        "MoonWalk",
        "--icon",
        "for-task.ico",
        "--add-data",
        "credentials.json;.",
        "--add-data",
        "for-task.ico;.",
        "--add-data",
        "moonwalk;moonwalk",
        "app.py",
    ]
    subprocess.run(command, cwd=APP_DIR, check=True)


if __name__ == "__main__":
    main()
