from dataclasses import dataclass

from . import ProviderDisabled


@dataclass
class SearchHit:
    url: str
    title: str
    snippet: str


class FakeSearch:
    """Résultats synthétiques (domaine exemple.test) : aucune requête externe."""

    name = "fake"

    def search(self, query: str, limit: int) -> list[SearchHit]:
        slug = "-".join(query.lower().split())[:40]
        return [
            SearchHit(
                f"https://exemple.test/piste/{slug}/{i}",
                f"Piste fictive {i} : {query}",
                "Résultat de démonstration, à vérifier sur une source officielle.",
            )
            for i in range(1, min(limit, 2) + 1)
        ]


class DisabledSearch:
    name = "disabled"

    def search(self, query: str, limit: int):
        raise ProviderDisabled("Aucun moteur de recherche externe n'est configuré.")
