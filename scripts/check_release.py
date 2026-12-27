"""Inspect the Git index (including local image links) before publication."""

from pathlib import Path
import os, re, shutil, subprocess

root = Path(__file__).resolve().parents[1]
git = shutil.which("git") or str(
    Path(os.environ.get("LOCALAPPDATA", "")) / "Programs/Git/cmd/git.exe"
)


def read(*args):
    return subprocess.check_output([git, *args], cwd=root)


files = set(filter(None, read("ls-files", "-z").decode("utf8").split("\0")))
images = {"docs/images/" + k + ".png" for k in ("assembly", "paths", "swatches")}
if "README.md" not in files:
    raise SystemExit("Stage the public files first")
for name in sorted(files):
    if (
        name not in images
        and name
        not in {
            "LICENSE",
            ".gitignore",
            "requirements.txt",
            "profiles/haimian/poses.json",
        }
        and not name.endswith((".py", ".md"))
    ):
        raise SystemExit("Unexpected path " + name)
    if name.split("/")[0] in {"inputs", "build", "local", ".venv"}:
        raise SystemExit(name)
    raw = read("show", ":" + name)
    if len(raw) > 2_000_000:
        raise SystemExit("Review file size " + name)
    if name in images:
        if raw[:8] != b"\x89PNG\r\n\x1a\n":
            raise SystemExit("Invalid preview")
        continue
    text = raw.decode("utf-8-sig")
    if re.search(
        r"(?i)(?:[cd]:[\\/]users[\\/]|d:[\\/]cmykw[\\/]|ghp_[A-Za-z0-9]{20}|https://[^/\s@]+@|-----BEGIN (?:RSA |OPENSSH )?PRIVATE KEY)",
        text,
    ):
        raise SystemExit("Review private data in " + name)
    if name.endswith(".md"):
        for target in re.findall(r"\]\(([^)\s]+)\)", text):
            if target.startswith(("https://", "#")):
                continue
            if (Path(name).parent / target).as_posix() not in files:
                raise SystemExit(f"Broken link {target}")
print("Index scan OK:", len(files), "files. Review the staged images manually.")
