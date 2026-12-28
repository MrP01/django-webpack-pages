"""A project with two apps, one of them in a package, and a bundle in two languages"""

import json
import sys
import tempfile
from pathlib import Path

import django
from django.conf import settings

BASE = Path(tempfile.mkdtemp())
sys.path.insert(0, str(BASE))


def write(path: str, text: str = "") -> None:
    (BASE / path).parent.mkdir(parents=True, exist_ok=True)
    (BASE / path).write_text(text)


for app in ("shop", "company/blog"):
    write(f"{app}/__init__.py")
    write(f"{app}/pages/{Path(app).name}-page/page.jinja", "{{ asset('logo.svg') }}")
    write(f"{app}/pages/{Path(app).name}-page/assets/logo.svg", app)
write("company/__init__.py")
write("pages/start/page.jinja", "{{ asset('logo.svg') }}")
write("pages/start/assets/logo.svg", "root")
for locale in ("en", "de"):
    write(f"static/bundles/{locale}/main.js", f"language = '{locale}'")
write(
    "webpack-stats.json",
    json.dumps({"status": "done", "chunks": {"main": ["main.js"]}, "assets": {"main.js": {"name": "main.js"}}}),
)

settings.configure(
    DEBUG=False,
    BASE_DIR=BASE,
    STATIC_URL="/static/",
    LANGUAGES=[("en", "English"), ("de", "German")],
    INSTALLED_APPS=["shop", "company.blog", "webpack_loader"],
    STATICFILES_DIRS=[BASE / "static"],
    STATICFILES_FINDERS=[
        "webpack_pages.pageassetfinder.PageAssetFinder",
        "django.contrib.staticfiles.finders.FileSystemFinder",
    ],
    # as in the README
    WEBPACK_PAGES={
        "CRITICAL_CSS_ENABLED": True,
        "ROOT_PAGE_DIR": BASE / "pages",
        "STATICFILE_BUNDLES_BASE": "bundles/{locale}/",
    },
    WEBPACK_LOADER={"DEFAULT": {"STATS_FILE": str(BASE / "webpack-stats.json"), "BUNDLE_DIR_NAME": "bundles/"}},
)
django.setup()
