import re
from pathlib import Path
from urllib.parse import unquote

root = Path("ma_github_repo")
missing = []
for md in root.rglob("*.md"):
    text = md.read_text(encoding="utf-8")
    for match in re.finditer(r"\[[^\]]*\]\(([^)]+)\)", text):
        target = match.group(1).split("#", 1)[0].strip()
        if not target or target.startswith(("http://", "https://", "mailto:")):
            continue
        path = (md.parent / unquote(target)).resolve()
        if not path.exists():
            missing.append(f"{md.relative_to(root)} -> {target}")

print(f"markdown files: {len(list(root.rglob('*.md')))}")
print(f"missing local links: {len(missing)}")
for item in missing:
    print("  ", item)

patterns = {
    "JWT": re.compile(r"eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}"),
    "private key": re.compile(r"BEGIN (OPENSSH|RSA|EC) PRIVATE KEY"),
    "ssh public key": re.compile("ssh-" + "ed25519" + r"\s+AAAA"),
    "ha long token": re.compile(r"\b[A-Za-z0-9_-]{180,}\b"),
}
for name, pattern in patterns.items():
    hits = []
    for p in root.rglob("*"):
        if p.is_file() and p.resolve() != Path(__file__).resolve():
            try:
                text = p.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            if pattern.search(text):
                hits.append(str(p.relative_to(root)))
    print(f"{name}: {hits}")
