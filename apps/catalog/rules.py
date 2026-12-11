"""Règles métier du catalogue, codées en un seul endroit."""

# Champs critiques : la veille (lot E) ne peut jamais les modifier sans proposition acceptée.
CRITICAL_FIELDS = frozenset(
    {
        "accepted_diplomas",
        "accepted_specialties",
        "accepted_levels",
        "conditions",
        "entry_level",
        "events",
        "fee_kind",
        "fee_amount",
        "fee_note",
        "documents",
        "recognition",
        "accreditation",
        "accreditation_start",
        "accreditation_end",
    }
)

# Champs dont la fiche publique affiche le statut de provenance.
TRACKED_OPPORTUNITY_FIELDS = (
    ("conditions", "Conditions d'accès"),
    ("accepted_diplomas", "Diplômes acceptés"),
    ("accepted_specialties", "Spécialités recevables"),
    ("selection_steps", "Étapes de sélection"),
    ("fees", "Frais"),
    ("documents", "Pièces demandées"),
)
