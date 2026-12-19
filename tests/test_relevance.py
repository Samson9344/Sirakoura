"""La pertinence est prudente : jamais de verdict, l'inconnu n'atténue jamais."""

from apps.students.relevance import (
    DIM,
    HIGHLIGHT,
    MISMATCH,
    NEUTRAL,
    UNKNOWN,
    OpportunityFacts,
    ProfileFacts,
    relevance,
)

OPP = OpportunityFacts(
    accepted_diploma_ids=frozenset({1}),
    accepted_specialty_ids=frozenset({10}),
    accepted_levels=frozenset({2}),
    domain_id=5,
    city_id=7,
    sector="public",
    pathway="concours",
)


def test_all_documented_criteria_match_highlights():
    result = relevance(ProfileFacts(diploma_id=1, specialty_id=10, level=2), OPP)
    assert result.level == HIGHLIGHT
    assert all(r.outcome == "match" for r in result.reasons)


def test_documented_mismatch_dims():
    result = relevance(ProfileFacts(diploma_id=2, specialty_id=10, level=2), OPP)
    assert result.level == DIM
    assert any(r.criterion == "diplome" and r.outcome == MISMATCH for r in result.reasons)


def test_empty_profile_is_neutral_never_dimmed():
    result = relevance(ProfileFacts(), OPP)
    assert result.level == NEUTRAL
    assert all(r.outcome == UNKNOWN for r in result.reasons)


def test_unpublished_criteria_stay_unknown():
    result = relevance(ProfileFacts(diploma_id=99, level=4), OpportunityFacts())
    assert result.level == NEUTRAL
    assert {r.outcome for r in result.reasons} == {UNKNOWN}


def test_preference_highlights_but_never_dims():
    prefs_match = ProfileFacts(pref_city_ids=frozenset({7}))
    assert relevance(prefs_match, OpportunityFacts(city_id=7)).level == HIGHLIGHT
    prefs_other = ProfileFacts(
        pref_city_ids=frozenset({8}), pref_sector="private", pref_pathways=frozenset({"dossier"})
    )
    assert relevance(prefs_other, OPP).level == NEUTRAL


def test_preference_cannot_hide_regulatory_mismatch():
    profile = ProfileFacts(level=4, pref_city_ids=frozenset({7}))
    result = relevance(profile, OPP)
    assert result.level == DIM
    assert any(r.is_preference for r in result.reasons)


def test_no_eligibility_wording():
    texts = " ".join(r.text for r in relevance(ProfileFacts(diploma_id=1), OPP).reasons)
    assert "éligible" not in texts.lower()
