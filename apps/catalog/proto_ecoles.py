"""PROTOTYPE « Écoles » (branche proto-ecoles, non intégrée).

Les données viennent de la base (établissements, opportunités, dates importées des avis
officiels). Les quelques champs de profil qui n'existent pas encore dans le modèle sont
simulés ci-dessous, chacun avec son statut et sa source, comme le ferait FieldProvenance.
"""

from collections import defaultdict

from django.contrib.staticfiles import finders
from django.http import Http404
from django.shortcuts import render

from .calendar import CATEGORY_META
from .models import AdmissionOpportunity, Institution

UIT = "https://encg.uit.ac.ma/"
EST = "https://est.uit.ac.ma/"
ENSIAS_TITRE = (
    "https://ensias.um5.ac.ma/sites/ensias.um5.ac.ma/files/"
    "Annonce%20acces%20sur%20titre%202026-2027%20-%20VF.pdf"
)

# statut : verified | to_check | not_published (mêmes valeurs que FieldProvenance)
PROFILES = {
    "ensias": {
        "domain": "Informatique",
        "facts": [
            ("Université", "Université Mohammed V de Rabat", "to_check", "", ""),
            ("Diplôme délivré", "Diplôme d'ingénieur d'État", "to_check", "", ""),
            (
                "Filières",
                "Neuf filières d'ingénieur, d'après l'annonce d'accès sur titre",
                "to_check",
                ENSIAS_TITRE,
                "Annonce accès sur titre 2026-2027",
            ),
            ("Frais", "", "not_published", "", ""),
            ("Hébergement", "", "not_published", "", ""),
            ("Insertion des diplômés", "", "not_published", "", ""),
        ],
        "programs": [],
        "extra": [
            (
                "Accès sur titre en 1re année (Licence en mathématiques ou informatique)",
                "Date limite : 22 juin 2026 à 12 h · repérée par la veille, pas encore importée",
                ENSIAS_TITRE,
            ),
        ],
    },
    "encg-kenitra": {
        "domain": "Commerce et gestion",
        "photo_credit": "site officiel de l'ENCG Kénitra",
        "facts": [
            ("Université", "Université Ibn Tofaïl", "verified", UIT, "Site officiel de l'ENCG"),
            ("Diplôme délivré", "Diplôme de l'ENCG (Bac+5)", "to_check", "", ""),
            ("Frais", "", "not_published", "", ""),
            ("Hébergement", "", "not_published", "", ""),
            ("Insertion des diplômés", "", "not_published", "", ""),
        ],
        "programs": [
            (
                "Diplôme ENCG",
                [
                    "Business and Administration",
                    "Audit et Contrôle de Gestion",
                    "Contrôle, Audit et Conseil",
                    "Finance",
                    "Management des Ressources Humaines",
                    "Management de Projet",
                    "Marketing Digital",
                    "Marketing et Action Commerciale",
                    "Commerce International",
                    "Purchasing & Supply Chain Management",
                ],
                UIT,
            ),
        ],
        "extra": [],
    },
    "est-kenitra": {
        "domain": "Technologie",
        "photo_credit": "site officiel de l'EST Kénitra",
        "facts": [
            ("Université", "Université Ibn Tofaïl", "verified", EST, "Site officiel de l'EST"),
            (
                "Diplômes délivrés",
                "DUT (Bac+2) et Bachelor en Technologie (Bac+3)",
                "verified",
                EST,
                "Site officiel de l'EST",
            ),
            (
                "Frais",
                "DBT en temps aménagé : 15 000 DH par an, selon l'avis ; "
                "temps initial non communiqué",
                "to_check",
                "",
                "",
            ),
            ("Hébergement", "", "not_published", "", ""),
            ("Insertion des diplômés", "", "not_published", "", ""),
        ],
        "programs": [
            (
                "Bachelor en Technologie (DBT)",
                [
                    "Génie Informatique et Gouvernance Digitale",
                    "Technologies Industrielles et Systèmes Intelligents",
                    "Administration des Affaires",
                    "Biotechnologie Agroalimentaire et Valorisation des Agroressources",
                    "Cybersécurité, Cloud et Intelligence Artificielle",
                ],
                EST,
            ),
            (
                "Diplôme universitaire de technologie (DUT)",
                [
                    "Systèmes Embarqués pour l'Automobile",
                    "Informatique Industrielle et Robotique",
                    "Génie Électrique et Systèmes Industriels",
                    "Qualité Industrielle",
                    "Génie Industriel et Logistique",
                    "Techniques de Management",
                    "Technologies Agro-Alimentaires",
                    "Génie Logiciel",
                    "Ingénierie Informatique et Sciences de Données",
                    "Infrastructure Digitale, Réseau et Sécurité",
                ],
                EST,
            ),
        ],
        "extra": [],
    },
}
MONTHS = ["janv", "févr", "mars", "avr", "mai", "juin", "juil", "août", "sept", "oct", "nov", "déc"]


def _opps(inst):
    return list(
        AdmissionOpportunity.objects.filter(program__institution=inst)
        .select_related("campaign", "program")
        .prefetch_related("events", "sources", "accepted_diplomas")
        .order_by("-campaign__year", "entry_level")
    )


def _usual_calendar(opps):
    """Fenêtre de candidature par campagne, placée sur l'année (position en %)."""
    windows = defaultdict(lambda: [None, None])
    exams = []
    for opp in opps:
        for e in opp.events.all():
            if e.category == "application":
                w = windows[opp.campaign.year]
                if e.kind == "open" and (w[0] is None or e.start < w[0]):
                    w[0] = e.start
                if e.kind == "close" and (w[1] is None or e.start > w[1]):
                    w[1] = e.start
            elif e.category == "exam":
                exams.append(e.start)
    rows = []
    for year, (start, end) in sorted(windows.items()):
        start = start or end
        end = end or start
        if not start:
            continue
        x = start.timetuple().tm_yday - 1
        rows.append(
            {"year": year, "start": start, "end": end, "x": x, "w": max((end - start).days, 3)}
        )
    return rows, sorted(exams)


def _media(slug):
    """Logo et photo s'ils ont été déposés dans static/img/ecoles/ (sinon emplacement vide)."""
    found = {}
    for kind, exts in (("logo", ("svg", "png", "webp")), ("photo", ("jpg", "webp", "png"))):
        for ext in exts:
            path = f"img/ecoles/{slug}-{kind}.{ext}"
            if finders.find(path):
                found[kind] = path
                break
    return found


def _card(inst):
    opps = _opps(inst)
    events = [e for o in opps for e in o.events.all()]
    closes = sorted(e.start for e in events if e.category == "application" and e.kind == "close")
    return {
        "inst": inst,
        "media": _media(inst.slug),
        "profile": PROFILES[inst.slug],
        "count": len(opps),
        "last_close": closes[-1] if closes else None,
    }


def index(request):
    insts = Institution.objects.filter(slug__in=PROFILES).select_related("city").order_by("name")
    return render(request, "proto/ecoles.html", {"cards": [_card(i) for i in insts]})


def detail(request, slug):
    if slug not in PROFILES:
        raise Http404
    inst = Institution.objects.select_related("city").get(slug=slug)
    opps = _opps(inst)
    rows, exams = _usual_calendar(opps)
    return render(
        request,
        "proto/ecole.html",
        {
            "inst": inst,
            "media": _media(slug),
            "profile": PROFILES[slug],
            "opps": [(o, sorted(o.events.all(), key=lambda e: e.start)) for o in opps],
            "calendar_rows": rows,
            "months": MONTHS,
            "month_lines": [31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334],
            "category_meta": CATEGORY_META,
            "sources": {s.url: s for o in opps for s in o.sources.all()}.values(),
        },
    )
