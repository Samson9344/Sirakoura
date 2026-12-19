"""Admissions parallèles réelles, campagne 2026-2027 (rentrée 2026).

Relevé le 11/12/2026 par lecture des avis publiés sur les sites officiels des établissements.
Chaque valeur provient de l'avis cité dans `source`. L'extrait `evidence` est repris de l'avis.

Règles de ce fichier :
- aucune valeur n'est déduite ou complétée : ce que l'avis ne dit pas reste vide ;
- tout est importé « à vérifier » : une personne de l'équipe confirme sur la source avant de
  publier ;
- les sites agrégateurs (orientation-chabab, wadifapublic, 9rayti, dreamjob, tawjihnet) ne sont
  jamais des sources : ils fournissent seulement des pistes (`LEADS`) à vérifier.

Toutes ces campagnes sont closes à la date du relevé. Elles servent de référence et de liste de
pages à surveiller pour la campagne 2027-2028.
"""

RETRIEVED_ON = "2026-12-11"
CAMPAIGN = {"year": 2026, "label": "2026-2027"}

# Établissements : (clé, nom officiel, sigle, ville, site officiel)
INSTITUTIONS = [
    (
        "ensa-marrakech",
        "École Nationale des Sciences Appliquées de Marrakech",
        "ENSA Marrakech",
        "Marrakech",
        "https://ensa-marrakech.uca.ma/",
    ),
    (
        "fst-fes",
        "Faculté des Sciences et Techniques de Fès",
        "FST Fès",
        "Fès",
        "https://f.fst-usmba.ac.ma/",
    ),
    (
        "fst-mohammedia",
        "Faculté des Sciences et Techniques de Mohammedia",
        "FST Mohammedia",
        "Mohammedia",
        "https://www.fstm.ac.ma/",
    ),
    (
        "fst-beni-mellal",
        "Faculté des Sciences et Techniques de Béni Mellal",
        "FST Béni Mellal",
        "Béni Mellal",
        "https://fstbm.ac.ma/",
    ),
    (
        "ensias",
        "École Nationale Supérieure d'Informatique et d'Analyse des Systèmes",
        "ENSIAS",
        "Rabat",
        "https://ensias.um5.ac.ma/",
    ),
    ("emi", "École Mohammadia d'Ingénieurs", "EMI", "Rabat", "https://www.emi.ac.ma/"),
    (
        "encg-casablanca",
        "École Nationale de Commerce et de Gestion de Casablanca",
        "ENCG Casablanca",
        "Casablanca",
        "https://encgcasa.ma/",
    ),
    (
        "encg-settat",
        "École Nationale de Commerce et de Gestion de Settat",
        "ENCG Settat",
        "Settat",
        "https://www.encgs.ac.ma/",
    ),
    (
        "encg-kenitra",
        "École Nationale de Commerce et de Gestion de Kénitra",
        "ENCG Kénitra",
        "Kénitra",
        "https://encg.uit.ac.ma/",
    ),
    (
        "encg-agadir",
        "École Nationale de Commerce et de Gestion d'Agadir",
        "ENCG Agadir",
        "Agadir",
        "https://encga.uiz.ac.ma/",
    ),
    (
        "encg-marrakech",
        "École Nationale de Commerce et de Gestion de Marrakech",
        "ENCG Marrakech",
        "Marrakech",
        "https://www.uca.ma/encg/fr",
    ),
    (
        "est-kenitra",
        "École Supérieure de Technologie de Kénitra",
        "EST Kénitra",
        "Kénitra",
        "https://est.uit.ac.ma/",
    ),
    (
        "est-fes",
        "École Supérieure de Technologie de Fès",
        "EST Fès",
        "Fès",
        "https://www.est-usmba.ac.ma/",
    ),
    (
        "est-sale",
        "École Supérieure de Technologie de Salé",
        "EST Salé",
        "Salé",
        "https://est.um5.ac.ma/",
    ),
    (
        "ensmr",
        "École Nationale Supérieure des Mines de Rabat",
        "ENSMR",
        "Rabat",
        "https://www.enim.ac.ma/",
    ),
    (
        "ensa-safi",
        "École Nationale des Sciences Appliquées de Safi",
        "ENSA Safi",
        "Safi",
        "https://ensas.uca.ma/",
    ),
    (
        "ensa-tanger",
        "École Nationale des Sciences Appliquées de Tanger",
        "ENSA Tanger",
        "Tanger",
        "https://ensat.ac.ma/",
    ),
    (
        "ensa-berrechid",
        "École Nationale des Sciences Appliquées de Berrechid",
        "ENSA Berrechid",
        "Berrechid",
        "https://www-ensab.uh1.ac.ma/",
    ),
    (
        "ensa-kenitra",
        "École Nationale des Sciences Appliquées de Kénitra",
        "ENSA Kénitra",
        "Kénitra",
        "https://ensa.uit.ac.ma/",
    ),
]

# Opportunités relevées sur un avis officiel lu en entier.
# events : (catégorie, nature, intitulé, début, fin ou None, extrait de l'avis)
OPPORTUNITIES = [
    {
        "institution": "ensa-marrakech",
        "program": ("Cycle ingénieur d'État", 5, "Ingénierie"),
        "title": "Accès parallèle en 1re année du cycle ingénieur",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": [],
        "conditions": "Titulaires d'un diplôme Bac+2 ou Bac+3 (selon l'avis).",
        "conditions_evidence": "Holders of a 2-year (BAC+2) or 3-year (BAC+3) post-secondary "
        "degree",
        "selection_steps": "Présélection sur dossier, puis épreuve écrite.",
        "documents": "",
        "apply_url": "https://ensapp.uca.ma/acces_parallele.php",
        "source": (
            "https://ensa-marrakech.uca.ma/en/notice/notice-of-opening-of-applications-for-"
            "admission-to-the-1st-year-of-the-engineering-cycle-at-ensa-marrakech/",
            "Avis d'ouverture des candidatures, accès en 1re année du cycle ingénieur "
            "(publié le 01/07/2026)",
            "notice",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture des candidatures",
                "2026-07-01",
                None,
                "Registration opens: July 1, 2026",
            ),
            (
                "application",
                "close",
                "Clôture des candidatures",
                "2026-07-19",
                None,
                "Registration closes: July 19, 2026, at midnight",
            ),
            (
                "results",
                "other",
                "Résultats de présélection",
                "2026-07-20",
                None,
                "Pre-selection results posted: July 20, 2026",
            ),
            (
                "exam",
                "other",
                "Épreuve écrite",
                "2026-07-24",
                None,
                "Written entrance exam: July 24, 2026",
            ),
            (
                "results",
                "other",
                "Résultats définitifs",
                "2026-07-31",
                None,
                "Final results posted: July 31, 2026",
            ),
        ],
    },
    {
        "institution": "ensa-marrakech",
        "program": ("Cycle ingénieur d'État", 5, "Ingénierie"),
        "title": "Accès parallèle en 2e année du cycle ingénieur",
        "pathway": "concours",
        "entry_level": 4,
        "accepted_levels": [3],
        "diplomas": [],
        "conditions": "Titulaires d'un diplôme Bac+3 (selon l'avis).",
        "conditions_evidence": "3-year (BAC+3) post-secondary degree",
        "selection_steps": "Présélection sur dossier, puis épreuve orale.",
        "documents": "",
        "apply_url": "https://ensapp.uca.ma/acces_parallele.php",
        "source": (
            "https://ensa-marrakech.uca.ma/en/?p=14867",
            "Avis d'ouverture des candidatures, accès en 2e année du cycle ingénieur "
            "(publié le 03/07/2026)",
            "notice",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture des candidatures",
                "2026-07-01",
                None,
                "July 1, 2026",
            ),
            (
                "application",
                "close",
                "Clôture des candidatures",
                "2026-07-19",
                None,
                "July 19, 2026, at midnight",
            ),
            (
                "results",
                "other",
                "Résultats de présélection",
                "2026-07-20",
                None,
                "Pre-selection: July 20, 2026",
            ),
            (
                "exam",
                "other",
                "Épreuve orale",
                "2026-07-23",
                None,
                "Oral entrance exam: July 23, 2026",
            ),
            (
                "results",
                "other",
                "Résultats définitifs",
                "2026-07-31",
                None,
                "Final: July 31, 2026",
            ),
        ],
    },
    {
        "institution": "fst-fes",
        "program": ("Cycle ingénieur d'État", 5, "Ingénierie"),
        "title": "Concours d'accès en 1re année du cycle ingénieur d'État",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": ["DEUST", "DEUG", "DUT", "DEUP", "Licence"],
        "conditions": "Bac+2 (DEUST, DEUG, DUT, DEUP ou équivalent) ou Bac+3 (Licence ou "
        "équivalent). 30 places par filière, places réservées au CNC 2026 comprises. Filières : "
        "Génie mécanique, SICoM, SMIA, Génie civil, Industries agroalimentaires, ISACQ.",
        "conditions_evidence": "Bac+2 (DEUST, DEUG, DUT, DEUP ou équivalent) ou Bac+3 (Licence "
        "ou équivalent)",
        "selection_steps": "Présélection, épreuves écrites, entretien.",
        "documents": "En ligne : relevés de notes, baccalauréat et diplômes universitaires, "
        "copie de la CIN. Le jour de l'écrit : demande manuscrite au doyen précisant la filière, "
        "copies certifiées du bac et des diplômes, relevés, copie de la CIN.",
        "apply_url": "",
        "apply_note": "Plateforme indiquée par l'avis : sl.fst-usmba.ac.ma/preins-ing1",
        "source": (
            "https://f.fst-usmba.ac.ma/preinscription/2026-2027/appel_candidature_calendrier/"
            "Ing1/Appel%20%C3%A0%20candidature%20-1%C3%A8re%20ann%C3%A9e%20Ing%C3%A9nieur%20"
            "d'%C3%A9tat-2026-2027-.pdf",
            "Appel à candidature, 1re année Ingénieur d'État 2026-2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "close",
                "Date limite de candidature en ligne",
                "2026-07-08",
                None,
                "mercredi 08 juillet 2026 à 12h00",
            ),
            (
                "results",
                "other",
                "Résultats de présélection",
                "2026-07-11",
                None,
                "samedi 11 juillet 2026 à partir de 12h",
            ),
            (
                "exam",
                "other",
                "Épreuves écrites",
                "2026-07-13",
                "2026-07-14",
                "les lundi 13 & mardi 14 juillet 2026",
            ),
            ("exam", "other", "Entretien", "2026-07-17", None, "le vendredi 17 juillet 2026"),
            (
                "results",
                "other",
                "Résultats définitifs",
                "2026-07-20",
                None,
                "lundi 20 juillet 2026",
            ),
            (
                "enrolment",
                "other",
                "Inscription (liste principale)",
                "2026-07-22",
                "2026-07-23",
                "les mercredi 22 & jeudi 23 juillet 2026 (de 09h00 à 12h00)",
            ),
        ],
    },
    {
        "institution": "fst-mohammedia",
        "program": ("Cycle ingénieur d'État", 5, "Ingénierie"),
        "title": "Concours d'accès en 1re année du cycle ingénieur",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [],
        "diplomas": [],
        "conditions": "Filières : ILISI, GPE, IDSI, GECI, GE. Le planning ne précise pas les "
        "diplômes admis.",
        "conditions_evidence": "Filières : ILISI, GPE, IDSI, GECI, GE",
        "selection_steps": "Présélection selon les données saisies, épreuve écrite, entretien.",
        "documents": "",
        "apply_url": "",
        "source": (
            "https://www.fstm.ac.ma/formation_initiale/files/ci/concours_2026_2027/"
            "planing_concours_FI_2026.pdf",
            "Planning du concours d'accès au cycle ingénieur 2026 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "close",
                "Date limite de candidature en ligne",
                "2026-07-05",
                None,
                "5/7/2026 à minuit",
            ),
            (
                "exam",
                "other",
                "Épreuves écrites (selon la filière)",
                "2026-07-13",
                "2026-07-16",
                "Lundi 13/7/2026 (ILISI, GPE) … jeudi 16/7/2026 (GE)",
            ),
            (
                "enrolment",
                "other",
                "Inscription (liste principale)",
                "2026-07-22",
                None,
                "liste principale le mercredi 22/7/2026",
            ),
        ],
    },
    {
        "institution": "fst-beni-mellal",
        "program": ("Ingénieur en génie électrique", 5, "Ingénierie"),
        "title": "Accès en 1re année de la filière Ingénieur en génie électrique",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": ["Licence", "DEUST", "DEUG", "DUT"],
        "conditions": "Licence en génie électrique ou équivalent (mention Assez Bien au moins) ; "
        "DEUST ou DEUG ou équivalent (Assez Bien au moins) ; DUT ou équivalent dans le domaine "
        "(Bien au moins). 23 ans au plus au 31 décembre de l'année en cours.",
        "conditions_evidence": "DUT ou équivalent dans le domaine, avec au moins « Bien »",
        "selection_steps": "Épreuve écrite puis épreuve orale.",
        "documents": "",
        "apply_url": "",
        "source": (
            "https://fstbm.ac.ma/web/content/1495210/FIGE1.pdf",
            "Appel à candidature, 1re année Ingénieur en génie électrique 2026-2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "close",
                "Date limite de préinscription",
                "2026-08-30",
                None,
                "30 Août 2026",
            ),
            ("exam", "other", "Épreuve écrite", "2026-09-07", None, "07 Septembre"),
            (
                "exam",
                "other",
                "Épreuve orale et liste des admis",
                "2026-09-14",
                None,
                "14 Septembre",
            ),
            (
                "enrolment",
                "other",
                "Inscription (liste principale)",
                "2026-09-16",
                "2026-09-17",
                "16 et 17 Septembre",
            ),
        ],
    },
    {
        "institution": "ensias",
        "program": ("Cycle ingénieur d'État", 5, "Informatique"),
        "title": "Accès sur concours en 1re année du cycle ingénieur",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2],
        "diplomas": ["DEUG", "DEUST", "DUT"],
        "conditions": "DEUG ou DEUST en mathématiques, informatique ou physique, ou DUT en "
        "informatique, obtenu en 2025-2026. Moins de 22 ans au 31 décembre 2026.",
        "conditions_evidence": "DEUG or DEUST in Mathématiques, Informatique, or Physique, or a "
        "DUT in Informatique",
        "selection_steps": "Liste des candidats retenus, puis épreuves écrites (mathématiques, "
        "informatique, physique, anglais).",
        "documents": "Relevés de notes S1, S2, S3 et du baccalauréat (scannés).",
        "apply_url": "https://student.ensias-digitalspace.ma/preinscription/",
        "source": (
            "https://ensias.um5.ac.ma/sites/ensias.um5.ac.ma/files/"
            "Annonce%20concours%202026-2027_VF.pdf",
            "Annonce du concours d'accès en 1re année, 2026-2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "close",
                "Date limite de candidature",
                "2026-06-22",
                None,
                "le lundi 22 juin 2026 à 12h00",
            ),
            (
                "results",
                "other",
                "Liste des candidats retenus",
                "2026-07-01",
                None,
                "le Mercredi 01 juillet 2026",
            ),
            ("exam", "other", "Épreuves écrites", "2026-07-07", None, "le mardi 07 juillet 2026"),
        ],
    },
    {
        "institution": "emi",
        "program": ("Cycle ingénieur d'État", 5, "Ingénierie"),
        "title": "Concours DEUG et Licence pour l'admission en 1re année",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": ["DEUG", "DEUST", "Licence"],
        "conditions": "DEUG ou DEUST (facultés des sciences ou FST) en mathématiques, "
        "mathématiques-informatique ou physique ; Licence fondamentale ou FST en mathématiques "
        "ou mathématiques-informatique. Moins de 22 ans (DEUG/DEUST) ou 23 ans (Licence) à la "
        "date du concours.",
        "conditions_evidence": "DEUG or DEUST from Facultés des Sciences or FST in "
        "Mathématiques, Mathématiques Informatique, or Physique",
        "selection_steps": "Admissibilité sur dossier, puis épreuves écrites de mathématiques et "
        "de physique.",
        "documents": "",
        "apply_url": "",
        "apply_note": "Plateforme indiquée par l'avis : concours-parallele.ecc-emi.ma",
        "source": (
            "https://www.emi.ac.ma/wp-content/uploads/2026/06/emi_deug_admission_2026-2027-1.pdf",
            "Concours DEUG et Licence, admission en 1re année 2026-2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture des inscriptions en ligne",
                "2026-06-01",
                None,
                "Du Lundi 1er juin au Lundi 15 juin 2026",
            ),
            (
                "application",
                "close",
                "Clôture des inscriptions en ligne",
                "2026-06-15",
                None,
                "Du Lundi 1er juin au Lundi 15 juin 2026",
            ),
            (
                "results",
                "other",
                "Admissibilité et convocation",
                "2026-06-29",
                None,
                "29 juin 2026 : Admissibilité et Convocation par Email",
            ),
            ("exam", "other", "Épreuves écrites", "2026-07-06", None, "lundi 06 juillet 2026"),
            (
                "results",
                "other",
                "Résultats",
                "2026-07-15",
                None,
                "au plus tard le 15 juillet 2026",
            ),
        ],
    },
    {
        "institution": "encg-casablanca",
        "program": ("Diplôme de l'ENCG", 5, "Gestion et commerce"),
        "title": "TAFSEM : accès en 3e année (S5)",
        "pathway": "passerelle",
        "entry_level": 3,
        "accepted_levels": [2],
        "diplomas": ["DEUG", "DUT", "BTS"],
        "conditions": "Bac+2 (DEUG, DUT, BTS ou équivalent) en économie, commerce ou gestion. "
        "Mention Assez Bien au moins au baccalauréat et au moins quatre mentions Assez Bien "
        "pendant les études universitaires.",
        "conditions_evidence": "Bac+2 (DEUG, DUT, BTS, or equivalent) in Economics, Commerce, "
        "or Management",
        "selection_steps": "Sélection sur dossier uniquement, sans épreuve.",
        "documents": "Demande manuscrite au directeur, baccalauréat et relevé, diplôme Bac+2, "
        "relevés de tous les semestres, CIN, équivalence le cas échéant (scans de 1 Mo au plus).",
        "apply_url": "",
        "source": (
            "https://encgcasa.ma/documents/524/Concours_dAdmission_sur_Passerelle_TAFSEM__ENCG_"
            "Casablanca__Annee_Universitair_YEgwNS8.pdf",
            "Concours d'admission sur passerelle TAFSEM 2026/2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture de la préinscription",
                "2026-08-07",
                None,
                "07 Août au 05 Septembre 2026",
            ),
            (
                "application",
                "close",
                "Clôture de la préinscription",
                "2026-09-05",
                None,
                "07 Août au 05 Septembre 2026",
            ),
            (
                "results",
                "other",
                "Résultats de la sélection",
                "2026-09-09",
                None,
                "09 Septembre 2026",
            ),
        ],
    },
    {
        "institution": "encg-casablanca",
        "program": ("Diplôme de l'ENCG", 5, "Gestion et commerce"),
        "title": "TAFSEM : accès en 4e année (S7)",
        "pathway": "passerelle",
        "entry_level": 4,
        "accepted_levels": [3],
        "diplomas": ["Licence"],
        "conditions": "Bac+3 (Licence ou équivalent) en économie, commerce ou gestion.",
        "conditions_evidence": "Bac+3 (Licence or equivalent) in Economics, Commerce, or "
        "Management",
        "selection_steps": "Sélection sur dossier uniquement, sans épreuve.",
        "documents": "Demande manuscrite au directeur, baccalauréat et relevé, diplôme Bac+3, "
        "relevés de tous les semestres, CIN, équivalence le cas échéant.",
        "apply_url": "",
        "source": (
            "https://encgcasa.ma/documents/524/Concours_dAdmission_sur_Passerelle_TAFSEM__ENCG_"
            "Casablanca__Annee_Universitair_YEgwNS8.pdf",
            "Concours d'admission sur passerelle TAFSEM 2026/2027 (PDF)",
            "pdf",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture de la préinscription",
                "2026-08-07",
                None,
                "07 Août au 05 Septembre 2026",
            ),
            (
                "application",
                "close",
                "Clôture de la préinscription",
                "2026-09-05",
                None,
                "07 Août au 05 Septembre 2026",
            ),
            (
                "results",
                "other",
                "Résultats de la sélection",
                "2026-09-09",
                None,
                "09 Septembre 2026",
            ),
        ],
    },
    {
        "institution": "encg-settat",
        "program": ("Diplôme de l'ENCG", 5, "Gestion et commerce"),
        "title": "TAFSEM : accès en 3e et 4e années par passerelle",
        "pathway": "passerelle",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": ["DEUG", "DUT", "BTS", "Licence", "Licence professionnelle"],
        "conditions": "3e année : Bac+2 (DEUG, DUT, BTS en économie ou gestion). 4e année : "
        "licence ou licence professionnelle en économie ou gestion, ou équivalent.",
        "conditions_evidence": "Pré-candidatures au concours d'accès via les passerelles (3ème "
        "année et 4ème année)",
        "selection_steps": "",
        "documents": "Baccalauréat et relevés, diplôme Bac+2 ou Bac+3, relevés universitaires, "
        "CIN, équivalence pour un diplôme étranger.",
        "apply_url": "https://encgspot.uh1.ac.ma/tafsem",
        "source": (
            "https://encgspot.uh1.ac.ma/tafsem",
            "ENCG Settat : pré-candidatures TAFSEM 2026-2027",
            "page",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture des pré-candidatures",
                "2026-08-03",
                None,
                "Du 03/08/2026 au 02/09/2026",
            ),
            (
                "application",
                "close",
                "Clôture des pré-candidatures",
                "2026-09-02",
                None,
                "Du 03/08/2026 au 02/09/2026",
            ),
            ("results", "other", "Résultats définitifs", "2026-09-09", None, "09/09/2026"),
        ],
    },
    {
        "institution": "encg-kenitra",
        "program": ("Diplôme de l'ENCG", 5, "Gestion et commerce"),
        "title": "TAFSEM : accès au semestre 1 (Bac+2) et au semestre 3 (Bac+3)",
        "pathway": "passerelle",
        "entry_level": 3,
        "accepted_levels": [2, 3],
        "diplomas": ["DEUG", "DUT", "BTS", "Licence"],
        "conditions": "S1 : Bac+2 (DEUG, DUT, BTS ou équivalent) en économie ou gestion, Assez "
        "Bien au bac et au moins quatre Assez Bien sur quatre semestres. S3 : Licence ou "
        "équivalent en économie et/ou gestion, au moins six Assez Bien sur six semestres.",
        "conditions_evidence": "DEUG, DUT, BTS ou Diplôme reconnu équivalent",
        "selection_steps": "Sélection sur dossier, sans épreuve écrite ni orale.",
        "documents": "",
        "apply_url": "https://precandidaturetafsem.uit.ac.ma/",
        "source": (
            "https://encg.uit.ac.ma/avis-au-etudiants-concours-dacces-au-semestre-3-et-"
            "semestre-2-du-cycle-encg/",
            "Avis : concours d'accès au semestre 3 et au semestre 1 du cycle ENCG (06/08/2026)",
            "notice",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture des pré-candidatures (S3)",
                "2026-08-10",
                None,
                "Pré-candidature en ligne : du 10/08/2026 au 04/09/2026",
            ),
            (
                "application",
                "close",
                "Clôture des pré-candidatures",
                "2026-09-04",
                None,
                "jusqu'au 04/09/2026",
            ),
            (
                "results",
                "other",
                "Résultats de la sélection",
                "2026-09-10",
                None,
                "Affichage des résultats de la sélection : le 10/09/2026",
            ),
            (
                "enrolment",
                "other",
                "Inscription (liste principale)",
                "2026-09-15",
                "2026-09-16",
                "les 15 et 16/09/2026",
            ),
        ],
    },
    {
        "institution": "est-kenitra",
        "program": ("Diplôme de Bachelor en Technologie (DBT)", 3, "Technologie"),
        "title": "Concours d'accès au Bachelor en Technologie (temps initial et aménagé)",
        "pathway": "concours",
        "entry_level": 3,
        "accepted_levels": [2],
        "diplomas": ["DUT"],
        "conditions": "DUT ou diplôme Bac+2 reconnu équivalent dans une spécialité compatible. "
        "Filières : TISI, GIGD, 2CIA, BAVA, Administration des affaires. Temps aménagé : "
        "15 000 DH par an selon l'avis.",
        "conditions_evidence": "DUT ou un diplôme Bac+2 reconnu équivalent",
        "selection_steps": "Préinscription, dépôt du dossier, épreuve écrite, épreuve orale.",
        "documents": "Demande manuscrite, CV, copies certifiées des diplômes et relevés, CIN, "
        "attestation sur l'honneur ou de travail selon le cas, reçu de préinscription.",
        "apply_url": "https://estk.uit.ac.ma/candidatureDBT/",
        "source": (
            "https://est.uit.ac.ma/concours-dacces-au-diplome-de-bachelor-en-technologie-dbt-"
            "annee-universitaire-2026-2027/",
            "Concours d'accès au DBT 2026/2027 (08/09/2026)",
            "notice",
        ),
        "events": [
            (
                "application",
                "open",
                "Ouverture de la préinscription",
                "2026-07-31",
                None,
                "31 juillet 2026 → 30 août 2026 à 12h00",
            ),
            (
                "application",
                "close",
                "Clôture de la préinscription",
                "2026-08-30",
                None,
                "31 juillet 2026 → 30 août 2026 à 12h00",
            ),
            ("exam", "other", "Épreuve écrite", "2026-09-19", None, "19 septembre 2026"),
            ("exam", "other", "Épreuve orale", "2026-09-26", None, "26 septembre 2026"),
            ("results", "other", "Listes des admis", "2026-09-28", None, "28 septembre 2026"),
        ],
    },
    {
        "institution": "est-fes",
        "program": ("Diplôme de Bachelor en Technologie (DBT)", 3, "Technologie"),
        "title": "Candidature au Bachelor en Technologie (temps normal)",
        "pathway": "dossier",
        "entry_level": 3,
        "accepted_levels": [2],
        "diplomas": ["DUT"],
        "conditions": "Filières : Chaîne logistique globale, Génie électrique et systèmes "
        "embarqués, Génie logiciel, Production industrielle (mécatronique), Cybersécurité des "
        "systèmes intelligents connectés. La page ne donne pas de dates.",
        "conditions_evidence": "Photocopie du DUT ou diplôme équivalent",
        "selection_steps": "",
        "documents": "Demande manuscrite au directeur de l'ESTF, bac, DUT ou équivalent, relevés, "
        "CIN, déclaration sur l'honneur de non-emploi légalisée (un seul PDF par courriel).",
        "apply_url": "",
        "source": (
            "https://www.est-usmba.ac.ma/avis-de-candidature-par-diplome-de-bachelor-en-"
            "technologie-dbt-a-u-2026-2027/",
            "Avis de candidature, DBT temps normal 2026-2027",
            "notice",
        ),
        "events": [],
    },
]

# Pages officielles à surveiller pour la prochaine campagne (sans opportunité détaillée).
WATCH_ONLY = [
    (
        "encg-agadir",
        "https://encga.uiz.ac.ma/?p=5652",
        "Résultats de sélection TAFSEM 2026-2027 (08/09/2026)",
    ),
    ("encg-marrakech", "https://www.uca.ma/encg/fr/page/passerelle-s5-1", "Passerelle S5"),
    ("encg-marrakech", "https://www.uca.ma/encg/fr/page/passerelle-s7-1", "Passerelle S7"),
    ("ensa-marrakech", "https://ensa-marrakech.uca.ma/avis/", "Avis de l'ENSA Marrakech"),
    (
        "est-sale",
        "https://est.um5.ac.ma/diplome-de-bachelor-en-technologie/",
        "Diplôme de Bachelor en Technologie (EST Salé)",
    ),
    (
        "ensmr",
        "https://www.enim.ac.ma/avis-dinscription-et-de-reinscription-a-lensmr-au-titre-"
        "de-lannee-academique-2026-2027/",
        "Avis d'inscription ENSMR 2026-2027",
    ),
    (
        "ensa-tanger",
        "https://ensat.ac.ma/Portail/concours-dacces-2026-2027-liste-dattente/",
        "Concours d'accès 2026/2027 (ENSA Tanger)",
    ),
    ("ensa-safi", "https://ensas.uca.ma/Annonce/DetailsCarousel2/2135", "Annonces ENSA Safi"),
    ("ensa-berrechid", "https://www-ensab.uh1.ac.ma/", "Actualités ENSA Berrechid"),
    ("ensa-kenitra", "https://ensa.uit.ac.ma/", "Site de l'ENSA Kénitra"),
]

# Pistes trouvées sur des sites agrégateurs : jamais une preuve, à confirmer sur le site officiel.
LEADS = [
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-fes-"
        "2026",
        "ENCG Fès : TAFSEM 2026-2027",
        "Agrégateur : dépôt du 05/08/2026 au 05/09/2026, plateforme passerelle.encg.usmba.ac.ma.",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-1ere-cycle-ingenieur-ensa-"
        "agadir-2026",
        "ENSA Agadir : 1re année du cycle ingénieur 2026-2027",
        "Agrégateur : candidatures du 06/08 au 03/09/2026, plateforme concours.ensa-agadir.ac.ma.",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-1ere-cycle-ingenieur-ensam-"
        "casablanca-2026",
        "ENSAM Casablanca : 1re année du cycle ingénieur 2026-2027",
        "Agrégateur : pré-candidature du 31/07 au 31/08/2026, concours le 10/09/2026.",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "eljadida-2026",
        "ENCG El Jadida : TAFSEM 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "kenitra-2026",
        "ENCG Kénitra : TAFSEM 2026-2027 (doublon possible)",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "benimellal-2026",
        "ENCG Béni Mellal : TAFSEM 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "tanger-2026",
        "ENCG Tanger : TAFSEM 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "oujda-2026",
        "ENCG Oujda : TAFSEM 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-passerelle-encg-"
        "marrakech-2026",
        "ENCG Marrakech : TAFSEM 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-1ere-cycle-ingenieur-ensa-"
        "oujda-2026",
        "ENSA Oujda : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-1ere-cycle-ingenieur-ensa-"
        "khouribga-2026",
        "ENSA Khouribga : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-1ere-cycle-ingenieur-eniad-"
        "berkane-2026",
        "ENIAD Berkane : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-est-tetouan-2026",
        "EST Tétouan : Bachelor en Technologie 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-est-meknes-2026",
        "EST Meknès : Bachelor en Technologie 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-est-agadir-2026",
        "EST Agadir : Bachelor en Technologie 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-est-fkihbensaleh-2026",
        "EST Fkih Ben Saleh : Bachelor en Technologie 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-est-elkelaasraghna-2026",
        "EST El Kelaa des Sraghna : Bachelor 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-fst-settat-2026",
        "FST Settat : Licence Sciences et Techniques 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-fst-benimellal-2026",
        "FST Béni Mellal : Licence Sciences et Techniques 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-acces-licence_education-"
        "ens-casablanca-2026",
        "ENS Casablanca : Licence d'éducation 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-ens-tetouan-2026",
        "ENS Tétouan : Licence d'éducation 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/licence-professionnelle/concours-fp-sidibennour-2026",
        "FP Sidi Bennour : passerelle 3e année Licence Gestion 2026-2027",
        "",
    ),
    (
        "https://www.wadifapublic.ma/fr/tawjih/ehtp-casablanca/ingenieur/2026-2027/concours-1ere-"
        "cycle-ingenieur-ehtp-casablanca-2026",
        "EHTP : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://www.wadifapublic.ma/fr/tawjih/inpt-rabat/ingenieur/2026-2027/concours-1ere-cycle-"
        "ingenieur-inpt-rabat-2026",
        "INPT : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://orientation-chabab.com/master/concours-2eme-cycle-ingenieur-ensmr-rabat-2026",
        "ENSMR : accès en 2e année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://www.wadifapublic.ma/fr/tawjih/fst-settat/ingenieur/2026-2027/concours-1ere-cycle-"
        "ingenieur-fst-settat-2026",
        "FST Settat : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://www.wadifapublic.ma/fr/tawjih/fst-tanger/ingenieur/2026-2027/concours-1ere-cycle-"
        "ingenieur-fst-tanger-2026",
        "FST Tanger : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
    (
        "https://www.wadifapublic.ma/fr/tawjih/fst-marrakech/ingenieur/2026-2027/concours-1ere-"
        "cycle-ingenieur-fst-marrakech-2026",
        "FST Marrakech : 1re année du cycle ingénieur 2026-2027",
        "",
    ),
]
