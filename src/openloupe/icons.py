"""Offline icon identities and search data; resources never come from user paths."""

import json
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from importlib.resources import files


def normalize_search(text: str) -> str:
    return " ".join(text.casefold().replace("-", " ").replace("_", " ").split())


@dataclass(frozen=True)
class IconEntry:
    id: str
    library: str
    name: str
    keywords: tuple[str, ...]
    resource: str

    @property
    def search_text(self) -> str:
        return normalize_search(" ".join((self.name, self.id.split(":")[-1], *self.keywords)))


class IconCatalog:
    def __init__(
        self, entries: Iterable[IconEntry] | None = None, aliases: Mapping[str, str] | None = None
    ):
        self._root = files("openloupe").joinpath("resources/icons")
        if entries is None:
            data = json.loads(self._root.joinpath("catalog.json").read_text(encoding="utf-8"))
            entries = (
                IconEntry(
                    item["id"],
                    item["library"],
                    item["name"],
                    tuple(item["keywords"]),
                    item["resource"],
                )
                for item in data
            )
        if aliases is None:
            aliases = json.loads(self._root.joinpath("manifest.json").read_text())["aliases"]
        self.entries = tuple(sorted(entries, key=lambda e: (normalize_search(e.name), e.id)))
        self._by_id = {entry.id: entry for entry in self.entries}
        if len(self._by_id) != len(self.entries):
            raise ValueError("Duplicate icon IDs")
        self._aliases = dict(aliases)

    def resolve(self, icon_id: str | None) -> IconEntry | None:
        return self._by_id.get(self._aliases.get(icon_id, icon_id))

    def svg(self, icon_id: str | None) -> bytes | None:
        entry = self.resolve(icon_id)
        if entry is None:
            return None
        try:
            return self._root.joinpath(entry.resource).read_bytes()
        except OSError:
            return None
