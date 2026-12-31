import secrets
import sys
from pathlib import Path

target = Path(".env")
if target.exists():
    sys.exit("Preserved existing .env")
settings = Path(".env.example").read_text()
for key in ("JWT_SECRET", "ADMIN_PASSWORD", "POSTGRES_PASSWORD"):
    settings = settings.replace(key + "=\n", key + "=" + secrets.token_hex(32) + "\n")
target.touch(mode=0o600, exist_ok=False)
target.write_text(settings)
print("Generated .env. Administrator username is admin. Keep ADMIN_PASSWORD private.")
