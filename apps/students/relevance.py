"""Pertinence potentielle d'une opportunité pour un étudiant.

Fonction pure et explicable. Elle ne rend JAMAIS de verdict d'éligibilité :
- un critère documenté qui correspond peut mettre en avant ;
- un critère documenté qui ne correspond pas peut atténuer ;
- une information manquante (côté profil ou côté fiche) reste « inconnue » et n'atténue jamais ;
- une préférence peut mettre en avant mais n'atténue jamais : ce n'est pas une condition.
"""

from dataclasses import dataclass, field

MATCH, MISMATCH, UNKNOWN = "match", "mismatch", "unknown"
HIGHLIGHT, NEUTRAL, DIM = "highlight", "neutral", "dim"


@dataclass(frozen=True)
class Reason:
    criterion: str
    outcome: str
    text: str
    is_preference: bool = False


@dataclass
class Relevance:
    level: str = NEUTRAL
    reasons: list[Reason] = field(default_factory=list)

    @property
    def label(self) -> str:
        return {HIGHLIGHT: "Mis en avant", NEUTRAL: "Neutre", DIM: "Moins pertinent"}[self.level]


@dataclass(frozen=True)
class ProfileFacts:
    """Ce que l'on sait de l'étudiant. None = non renseigné."""

    diploma_id: int | None = None
    specialty_id: int | None = None
    level: int | None = None
    pref_domain_ids: frozenset = frozenset()
    pref_specialty_ids: frozenset = frozenset()
    pref_city_ids: frozenset = frozenset()
    pref_pathways: frozenset = frozenset()
    pref_sector: str = "any"


@dataclass(frozen=True)
class OpportunityFacts:
    """Critères publiés de l'opportunité. Ensemble vide = non communiqué."""

    accepted_diploma_ids: frozenset = frozenset()
    accepted_specialty_ids: frozenset = frozenset()
    accepted_levels: frozenset = frozenset()
    domain_id: int | None = None
    city_id: int | None = None
    sector: str = ""
    pathway: str = ""


def _criterion(name, profile_value, accepted, labels):
    if not accepted:
        return Reason(name, UNKNOWN, labels["unknown_opp"])
    if profile_value is None:
        return Reason(name, UNKNOWN, labels["unknown_profile"])
    if profile_value in accepted:
        return Reason(name, MATCH, labels["match"])
    return Reason(name, MISMATCH, labels["mismatch"])


def relevance(profile: ProfileFacts, opp: OpportunityFacts) -> Relevance:
    reasons = [
        _criterion(
            "diplome",
            profile.diploma_id,
            opp.accepted_diploma_ids,
            {
                "match": "Votre diplôme figure parmi les diplômes acceptés.",
                "mismatch": "Votre diplôme ne figure pas parmi les diplômes annoncés.",
                "unknown_opp": "Diplômes acceptés non communiqués.",
                "unknown_profile": "Diplôme non renseigné dans votre profil.",
            },
        ),
        _criterion(
            "specialite",
            profile.specialty_id,
            opp.accepted_specialty_ids,
            {
                "match": "Votre spécialité est recevable.",
                "mismatch": "Votre spécialité ne figure pas parmi celles annoncées.",
                "unknown_opp": "Spécialités recevables non communiquées.",
                "unknown_profile": "Spécialité non renseignée dans votre profil.",
            },
        ),
        _criterion(
            "niveau",
            profile.level,
            opp.accepted_levels,
            {
                "match": "Votre niveau correspond au niveau demandé.",
                "mismatch": "Votre niveau ne correspond pas au niveau annoncé.",
                "unknown_opp": "Niveau requis non communiqué.",
                "unknown_profile": "Niveau non renseigné dans votre profil.",
            },
        ),
    ]
    preferences = []
    if opp.domain_id and (opp.domain_id in profile.pref_domain_ids):
        preferences.append(Reason("domaine", MATCH, "Domaine dans vos préférences.", True))
    if opp.accepted_specialty_ids & profile.pref_specialty_ids:
        preferences.append(Reason("interet", MATCH, "Spécialité qui vous intéresse.", True))
    if opp.city_id and opp.city_id in profile.pref_city_ids:
        preferences.append(Reason("ville", MATCH, "Ville souhaitée.", True))
    if opp.pathway and opp.pathway in profile.pref_pathways:
        preferences.append(Reason("voie", MATCH, "Type de parcours recherché.", True))
    if profile.pref_sector != "any" and opp.sector == profile.pref_sector:
        preferences.append(Reason("secteur", MATCH, "Type d'établissement préféré.", True))

    outcomes = {r.outcome for r in reasons}
    if MISMATCH in outcomes:
        level = DIM
    elif MATCH in outcomes or preferences:
        level = HIGHLIGHT
    else:
        level = NEUTRAL
    return Relevance(level, reasons + preferences)


# ---------------------------------------------------------------- Adaptateurs ORM


def profile_facts(user) -> ProfileFacts | None:
    profile = getattr(user, "profile", None)
    prefs = getattr(user, "preferences", None)
    if profile is None and prefs is None:
        return None
    kwargs = {}
    if profile is not None:
        kwargs.update(
            diploma_id=profile.diploma_id, specialty_id=profile.specialty_id, level=profile.level
        )
    if prefs is not None:
        kwargs.update(
            pref_domain_ids=frozenset(prefs.domains.values_list("pk", flat=True)),
            pref_specialty_ids=frozenset(prefs.specialties.values_list("pk", flat=True)),
            pref_city_ids=frozenset(prefs.cities.values_list("pk", flat=True)),
            pref_pathways=frozenset(prefs.pathways or []),
            pref_sector=prefs.sector,
        )
    return ProfileFacts(**kwargs)


def opportunity_facts(opp) -> OpportunityFacts:
    return OpportunityFacts(
        accepted_diploma_ids=frozenset(d.pk for d in opp.accepted_diplomas.all()),
        accepted_specialty_ids=frozenset(s.pk for s in opp.accepted_specialties.all()),
        accepted_levels=frozenset(opp.accepted_levels or []),
        domain_id=opp.program.domain_id,
        city_id=opp.program.institution.city_id,
        sector=opp.program.institution.sector,
        pathway=opp.pathway,
    )


def relevance_for(user, opportunities) -> dict[int, Relevance]:
    facts = profile_facts(user)
    if facts is None:
        return {}
    return {o.pk: relevance(facts, opportunity_facts(o)) for o in opportunities}
