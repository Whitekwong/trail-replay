"""Install source and isolated wheels, checking the candidate before switching versions."""

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
NAME = "trail-replay"
FILES = (
    "SKILL.md",
    "requirements.txt",
    "VERSION",
    "README.md",
    "install.py",
    "install.ps1",
    "install.sh",
    "agents/openai.yaml",
    "assets/presets/mountain-fox.json",
    "references/config.md",
    "references/coros.md",
)
SCRIPTS = (
    "actions",
    "compose",
    "doctor",
    "fonts",
    "fox",
    "map",
    "markers",
    "media",
    "parse_fit",
    "render",
    "replay",
    "terrain",
    "timeline",
    "verify",
)


def install(args):
    if sys.version_info < (3, 10):
        raise SystemExit("需要 Python 3.10 或更新版本，推荐 Python 3.12。")
    base = args.skills_dir.expanduser().resolve()
    target = base / NAME
    if target.is_symlink():
        raise SystemExit("请先检查目标符号链接")
    if target.exists():
        if not args.upgrade:
            raise SystemExit(
                "已有版本。请从新版本源码目录运行 install.py --upgrade，旧版将自动备份。"
            )
        manifest = target / "SKILL.md"
        if (
            not manifest.is_file()
            or "name: trail-replay"
            not in manifest.read_text(encoding="utf-8-sig").splitlines()[:5]
        ):
            raise SystemExit("目标不是 trail-replay，停止更新")
    if ROOT == target or target in ROOT.parents:
        raise SystemExit("请从安装目录外解压的版本执行更新")
    base.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=base, prefix=".trail-stage-") as tmp:
        candidate = Path(tmp) / NAME
        for name in [*FILES, *("scripts/" + s + ".py" for s in SCRIPTS)]:
            dest = candidate / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, dest)
        wheels = args.wheels or (
            ROOT / "wheels" if (ROOT / "wheels").is_dir() else None
        )
        cmd = [
            sys.executable,
            "-m",
            "pip",
            "install",
            "--disable-pip-version-check",
            "--only-binary=:all:",
            "--no-compile",
            "--target",
            str(candidate / "runtime"),
            "-r",
            str(candidate / "requirements.txt"),
        ]
        if wheels:
            cmd += ["--no-index", "--find-links", str(wheels.resolve())]
        subprocess.run(cmd, check=True)
        subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(candidate / "scripts/doctor.py")],
            check=True,
        )
        backup = None
        if target.exists():
            backup = (
                base.parent
                / "trail-replay-backups"
                / datetime.now().strftime("%Y%m%d-%H%M%S-%f")
            )
            backup.parent.mkdir(parents=True, exist_ok=True)
            target.rename(backup)
        try:
            candidate.rename(target)
        except OSError:
            if backup:
                backup.rename(target)
            raise
        if backup:
            print("Backup:", backup)
    print("Installed:", target)
    print("Python:", sys.executable)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument(
        "--skills-dir",
        type=Path,
        default=Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex") / "skills",
    )
    cli.add_argument("--upgrade", action="store_true")
    cli.add_argument("--wheels", type=Path, help="Offline wheel directory")
    install(cli.parse_args())
