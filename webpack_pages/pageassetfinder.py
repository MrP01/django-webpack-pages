"""Contains the PageAssetFinder."""

import os
import urllib.parse
from collections.abc import Iterable

from django.apps import apps
from django.conf import settings
from django.contrib.staticfiles import finders, utils
from django.core.files.storage import FileSystemStorage


def get_page_dirs() -> dict[str, str]:
    """The folders with pages, and the namespace of the pages in there: "root", or the full name of the app"""
    apps_dirs = {os.path.join(app.path, "pages"): app.name for app in apps.get_app_configs()}
    return {os.path.normpath(settings.WEBPACK_PAGES["ROOT_PAGE_DIR"]): "root", **apps_dirs}


class PageAssetFinder(finders.BaseFinder):
    """A static asset finder based on page structure."""

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.pageassets = {}  # pagename: storage instance
        for path, namespace in get_page_dirs().items():
            self.load_pages(path, namespace)

    def load_pages(self, path: str, namespace: str | None = None) -> None:
        """Loads all pages' assets in the entire path."""
        if not os.path.exists(path):
            return
        for pagepath in os.listdir(path):
            if os.path.isdir(os.path.join(path, pagepath)) and pagepath != "assets":
                pagename = f"{namespace}.{pagepath}" if namespace else pagepath
                if os.path.exists(os.path.join(path, pagepath, "assets")):
                    self.pageassets[pagename] = FileSystemStorage(os.path.join(path, pagepath, "assets"))
                    self.pageassets[pagename].prefix = self.page_asset_name(pagename, "")
                self.load_pages(os.path.join(path, pagepath), namespace=pagename)

    def check(self, **_) -> list:
        """No errors so far."""
        return []

    def list(self, ignore_patterns: Iterable[str] | None) -> Iterable[tuple[str, FileSystemStorage]]:
        """Lists all files."""
        for assetstorage in self.pageassets.values():
            if assetstorage.exists(""):
                for path in utils.get_files(assetstorage, ignore_patterns):
                    yield path, assetstorage

    def find(self, path: str, find_all: bool = False, **kwargs) -> str | list[str]:  # noqa: A003, FBT001, FBT002
        """Finds a static file with a given name."""
        folder, _, rest = os.path.normpath(path).partition(os.path.sep)
        pagename, _, name = rest.partition(os.path.sep)
        assets = self.pageassets.get(pagename)
        if folder != "assets" or not name or not assets or not assets.exists(name):
            return []
        return [assets.path(name)] if find_all else assets.path(name)

    @staticmethod
    def page_asset_name(pagename: str, path: str) -> str:
        """Returns the name of a page asset, given a page name and a path."""
        return os.path.join("assets", pagename, path)

    @staticmethod
    def page_asset_url(pagename: str, path: str) -> str:
        """Returns the url of a page asset, given a page name and a path."""
        return urllib.parse.urljoin(settings.STATIC_URL, PageAssetFinder.page_asset_name(pagename, path))
