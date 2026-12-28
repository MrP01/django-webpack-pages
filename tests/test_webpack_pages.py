import jinja2
import pytest
from django.conf import settings
from django.contrib.staticfiles import finders
from django.test import RequestFactory
from django.utils import translation

from webpack_pages.jinja2ext import WebpackExtension


@pytest.fixture
def environment() -> jinja2.Environment:
    folders = [settings.BASE_DIR / folder for folder in ("pages", "shop/pages", "company/blog/pages")]
    return jinja2.Environment(
        loader=jinja2.FileSystemLoader(folders), extensions=[WebpackExtension, "jinja2.ext.do"], autoescape=True
    )


@pytest.mark.parametrize(("page", "content"), [("start", "root"), ("shop-page", "shop"), ("blog-page", "company/blog")])
def test_the_url_of_an_asset_leads_to_the_file(environment: jinja2.Environment, page: str, content: str) -> None:
    url = environment.get_template(f"{page}/page.jinja").render()
    path = finders.find(url.removeprefix(settings.STATIC_URL))
    assert path, url
    with open(path) as file:
        assert file.read() == content


@pytest.mark.parametrize("path", ["assets", "assets/root.start", "assets/nobody/logo.svg", "assets/root.start/no.svg"])
def test_what_is_no_asset_is_not_found(path: str) -> None:
    assert finders.find(path) is None
    assert finders.find(path, find_all=True) == []


def test_every_language_inlines_its_own_bundle(environment: jinja2.Environment) -> None:
    template = environment.from_string("{{ inline_entrypoint('main', 'js') }}")
    for language in ("en", "de"):
        with translation.override(language):
            assert template.render() == f"language = '{language}'"


def test_entrypoints_are_rendered_in_order(environment: jinja2.Environment) -> None:
    template = environment.from_string("{% do register_entrypoint('main') %}{{ render_js() }}{{ render_css() }}")
    html = template.render(request=RequestFactory().get("/"))
    assert html == "<script src='/static/bundles/main.js'></script>"


def test_a_page_without_entrypoints_has_no_tags(environment: jinja2.Environment) -> None:
    template = environment.from_string("[{{ render_js() }}{{ render_css() }}]")
    assert template.render(request=RequestFactory().get("/")) == "[]"
