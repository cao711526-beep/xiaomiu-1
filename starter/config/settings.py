import os
from pathlib import Path
from urllib.parse import urlparse, unquote
BASE_DIR=Path(__file__).resolve().parent.parent
SECRET_KEY="dev-only-not-for-production"
DEBUG=True
ALLOWED_HOSTS=["*"]
INSTALLED_APPS=["django.contrib.contenttypes","django.contrib.auth","shop"]
MIDDLEWARE=[]
ROOT_URLCONF="config.urls"
USE_TZ=True
DEFAULT_AUTO_FIELD="django.db.models.BigAutoField"
def db_from_url(url):
    if not url:
        return {"ENGINE":"django.db.backends.sqlite3","NAME":BASE_DIR/"db.sqlite3"}
    p=urlparse(url)
    if p.scheme in ("postgres","postgresql"):
        return {"ENGINE":"django.db.backends.postgresql","NAME":p.path.lstrip("/"),
                "USER":unquote(p.username or ""),"PASSWORD":unquote(p.password or ""),
                "HOST":p.hostname or "localhost","PORT":p.port or 5432}
    if p.scheme=="sqlite":
        name=p.path[1:] if p.path.startswith("//") else p.path.lstrip("/")
        return {"ENGINE":"django.db.backends.sqlite3","NAME":name or ":memory:"}
    raise ValueError(f"Unsupported DATABASE_URL scheme: {p.scheme}")
DATABASES={"default":db_from_url(os.environ.get("DATABASE_URL",""))}
