from django import forms


class CarnetFormMixin:
    """Applique les classes du système Carnet aux champs et relie l'aide aux champs."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, field in self.fields.items():
            widget = field.widget
            if isinstance(widget, (forms.CheckboxInput, forms.RadioSelect)):
                continue
            classes = widget.attrs.get("class", "")
            widget.attrs["class"] = f"{classes} field__input".strip()
            if field.help_text:
                widget.attrs.setdefault("aria-describedby", f"id_{self.add_prefix(name)}_aide")
