from os import getenv as env

DB = env("DATABASE_URL", "sqlite:///vox.db")
TOKEN = env("ADMIN_TOKEN", "")
PUBLIC = env("PUBLIC_URL", "").rstrip("/")
if (PUBLIC or env("MODE") == "production") and len(TOKEN) < 32:
    raise RuntimeError("Set ADMIN_TOKEN to at least 32 random characters")
