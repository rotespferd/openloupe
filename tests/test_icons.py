import hashlib
import json
from importlib.resources import files

from PySide6.QtSvg import QSvgRenderer

from openloupe.icons import IconCatalog, normalize_search


def test_complete_catalog_resources_and_provenance(app):
    root = files("openloupe").joinpath("resources/icons")
    manifest = json.loads(root.joinpath("manifest.json").read_text())
    data = json.loads(root.joinpath("catalog.json").read_text())
    catalog = IconCatalog()
    assert len(catalog.entries) == sum(lib["count"] for lib in manifest["libraries"].values())
    assert len({entry.id for entry in catalog.entries}) == len(catalog.entries)
    for library, info in manifest["libraries"].items():
        assert info["version"] and info["archive_sha256"] and info["source"]
        assert sum(entry.library == library for entry in catalog.entries) == info["count"]
    for entry in catalog.entries:
        svg = catalog.svg(entry.id)
        assert QSvgRenderer(svg).isValid(), entry.id
        assert hashlib.sha256(svg).hexdigest() == manifest["files"][entry.resource]
        assert catalog.resolve(entry.id) == entry
    for item in data:
        if item["library"] == "simple-icons":
            assert item["upstream"]["source"]
    for path, digest in manifest["files"].items():
        assert hashlib.sha256(root.joinpath(path).read_bytes()).hexdigest() == digest
    assert root.joinpath("simple-icons/DISCLAIMER.md").is_file()


def test_unknown_ids_cannot_read_arbitrary_resources():
    catalog = IconCatalog()
    for icon_id in (None, "phosphor:missing-test-icon", "../../config.py"):
        assert catalog.resolve(icon_id) is None
        assert catalog.svg(icon_id) is None


def test_alias_resolves_without_rewriting_identity():
    original = IconCatalog()
    catalog = IconCatalog(original.entries, {"phosphor:old-house": "phosphor:house"})
    assert catalog.resolve("phosphor:old-house") == catalog.resolve("phosphor:house")
    assert catalog.svg("phosphor:old-house") == catalog.svg("phosphor:house")
    assert normalize_search("Hello_WORLD-Fuß") == "hello world fuss"
    assert "contacts" in catalog.resolve("phosphor:address-book").search_text
