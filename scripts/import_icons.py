"""Import pinned local npm archives. Only deliberate resource updates need Node.

Usage: uv run python scripts/import_icons.py phosphor.tgz simple-icons.tgz
Download the exact archive URLs recorded in resources/icons/manifest.json.
The Phosphor metadata module is evaluated with Node once, never during a build.
"""

import argparse
import hashlib
import json
import re
import subprocess
import tarfile
import tempfile
from pathlib import Path
from xml.etree import ElementTree

SOURCES = {
    "phosphor": ("2.1.1", "https://registry.npmjs.org/@phosphor-icons/core/-/core-2.1.1.tgz"),
    "simple-icons": (
        "16.41.0",
        "https://registry.npmjs.org/simple-icons/-/simple-icons-16.41.0.tgz",
    ),
}
ARCHIVE_SHA256 = {
    "phosphor": "313332be6190b724da24107addd781799b48bf76b13963f24501112ffe1baadd",
    "simple-icons": "1c3449241d3069e6cdb778f64477ac7e4ebc5fff3e315a46b06d5386eceb42c1",
}
OUTPUT = Path(__file__).resolve().parents[1] / "src/openloupe/resources/icons"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def strings(value):
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = value.values()
    return [text for item in value for text in strings(item)]


def import_archives(archives, output=OUTPUT):
    entries, manifest = [], {"libraries": {}, "files": {}, "aliases": {}}
    output.mkdir(parents=True, exist_ok=True)
    for library, archive in zip(SOURCES, archives, strict=True):
        version, url = SOURCES[library]
        if sha256(archive.read_bytes()) != ARCHIVE_SHA256[library]:
            raise ValueError(f"Unexpected archive checksum: {library}")
        with tarfile.open(archive) as source:

            def read(name):
                return source.extractfile(f"package/{name}").read()

            if json.loads(read("package.json"))["version"] != version:
                raise ValueError(f"Expected {library} {version}")
            if library == "phosphor":
                module = read("dist/index.mjs")
                with tempfile.TemporaryDirectory() as temporary:
                    path = Path(temporary) / "catalog.mjs"
                    path.write_bytes(module)
                    script = (
                        f"import {{icons}} from {json.dumps(path.as_uri())};"
                        "process.stdout.write(JSON.stringify(icons));"
                    )
                    metadata = json.loads(
                        subprocess.check_output(
                            ["node", "--input-type=module", "-e", script], text=True
                        )
                    )
                notices = {"LICENSE": "LICENSE"}
                metadata_file = module
            else:
                metadata_file = read("data/simple-icons.json")
                metadata = json.loads(metadata_file)
                notices = {"LICENSE.md": "LICENSE.md", "DISCLAIMER.md": "DISCLAIMER.md"}
            manifest["libraries"][library] = {
                "version": version,
                "archive": url,
                "archive_sha256": sha256(archive.read_bytes()),
                "count": len(metadata),
                "metadata_sha256": sha256(metadata_file),
                "style": "bold" if library == "phosphor" else "monochrome",
                "source": (
                    "https://github.com/phosphor-icons/core"
                    if library == "phosphor"
                    else "https://github.com/simple-icons/simple-icons"
                ),
            }
            for original, name in notices.items():
                target = f"{library}/{name}"
                data = read(original)
                (output / library).mkdir(exist_ok=True)
                (output / target).write_bytes(data)
                manifest["files"][target] = sha256(data)
            for item in metadata:
                slug = item["name"] if library == "phosphor" else item["slug"]
                if not re.fullmatch(r"[a-z0-9_-]+", slug):
                    raise ValueError(f"Invalid slug: {slug}")
                name = (
                    f"assets/bold/{slug}-bold.svg" if library == "phosphor" else f"icons/{slug}.svg"
                )
                svg = read(name)
                root = ElementTree.fromstring(svg)
                if not root.tag.endswith("}svg") or "viewBox" not in root.attrib:
                    raise ValueError(f"Unsupported SVG: {name}")
                # Six upstream slugs use underscores; v2 identities allow hyphens only.
                canonical_slug = slug.replace("_", "-")
                target = f"{library}/{canonical_slug}.svg"
                (output / target).write_bytes(svg)
                manifest["files"][target] = sha256(svg)
                keywords = (
                    item.get("tags", [])
                    + item.get("categories", [])
                    + strings(item.get("aliases", []))
                )
                entries.append(
                    {
                        "id": f"{library}:{canonical_slug}",
                        "library": library,
                        "name": item.get("title", slug),
                        "keywords": sorted(set(keywords)),
                        "resource": target,
                        # Preserve all upstream provenance, aliases and individual logo licenses.
                        "upstream": item,
                    }
                )
            expected = {
                f"package/assets/bold/{e['upstream']['name']}-bold.svg"
                if library == "phosphor"
                else f"package/icons/{e['upstream']['slug']}.svg"
                for e in entries
                if e["library"] == library
            }
            actual = {
                m.name
                for m in source.getmembers()
                if m.name.endswith(".svg")
                and m.name.startswith(
                    "package/assets/bold/" if library == "phosphor" else "package/icons/"
                )
            }
            if actual != expected:
                raise ValueError(f"Incomplete {library} catalog")
    if len({entry["id"] for entry in entries}) != len(entries):
        raise ValueError("Duplicate icon IDs")
    entries.sort(key=lambda e: (e["name"].casefold().replace("-", " ").replace("_", " "), e["id"]))
    for name, value in (("catalog.json", entries), ("manifest.json", manifest)):
        (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    print(f"Imported {len(entries)} icons")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phosphor", type=Path)
    parser.add_argument("simple_icons", type=Path)
    args = parser.parse_args()
    import_archives((args.phosphor, args.simple_icons))
