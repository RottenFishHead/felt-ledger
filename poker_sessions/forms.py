from decimal import Decimal, ROUND_HALF_UP
from django import forms
from django.db.models.functions import Lower
from .models import Location, PokerSession


class SessionForm(forms.ModelForm):
    NEW_LOCATION_ADDRESS_FIELDS = ("new_location_street", "new_location_city", "new_location_state", "new_location_postal_code")

    new_location_name = forms.CharField(max_length=120, required=False, label="Location name")
    new_location_street = forms.CharField(max_length=255, required=False, label="Street address")
    new_location_city = forms.CharField(max_length=100, required=False, label="City")
    new_location_state = forms.CharField(max_length=50, required=False, label="State")
    new_location_postal_code = forms.CharField(max_length=20, required=False, label="ZIP code")
    new_location_rating = forms.ChoiceField(
        choices=Location.RATING_CHOICES,
        required=False,
        label="Rating",
    )

    class Meta:
        model = PokerSession
        fields = ["location", "game", "stakes", "buy_in", "notes"]
        widgets = {
            "game": forms.Select(),
            "stakes": forms.Select(),
            "buy_in": forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "placeholder": "0.00"}),
            "cash_out": forms.TextInput(attrs={"inputmode": "decimal", "autocomplete": "off", "placeholder": "0.00"}),
            "notes": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name in ("game", "stakes"):
            field = self.fields[name]
            field.choices = sorted(field.choices, key=lambda choice: str(choice[1]).casefold())
        self.fields["location"].queryset = self.fields["location"].queryset.order_by(Lower("name"), "pk")

    def clean(self):
        cleaned = super().clean()
        new_name = cleaned.get("new_location_name", "").strip()
        for field in self.NEW_LOCATION_ADDRESS_FIELDS:
            cleaned[field] = cleaned.get(field, "").strip()
        has_address = any(cleaned[field] for field in self.NEW_LOCATION_ADDRESS_FIELDS)
        if new_name and cleaned.get("location"):
            self.add_error("location", "Choose a saved location or enter a new one, not both.")
        elif not new_name and has_address:
            self.add_error("new_location_name", "Enter a location name to save this address.")
        cleaned["new_location_name"] = new_name
        return cleaned


class SessionEditForm(SessionForm):
    time_played = forms.DecimalField(
        required=False,
        label="Time played",
        help_text="Enter decimal hours; for example, 6.5 is 6 hours 30 minutes.",
        max_digits=12,
        decimal_places=4,
        min_value=Decimal("0"),
        widget=forms.NumberInput(attrs={"placeholder": "6.5", "step": "0.0001"}),
    )

    class Meta:
        model = SessionForm.Meta.model
        fields = ["location", "game", "stakes", "buy_in", "cash_out", "notes"]
        widgets = SessionForm.Meta.widgets

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.instance and self.instance.pk and not self.is_bound:
            total_minutes = self.instance.elapsed_seconds // 60
            self.initial["time_played"] = (
                Decimal(total_minutes) / Decimal("60")
            ).quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP).normalize()

    def clean_time_played(self):
        value = self.cleaned_data["time_played"]
        if value is None:
            return None
        total_minutes = int((value * 60).quantize(Decimal("1"), rounding=ROUND_HALF_UP))
        return total_minutes * 60

    def clean(self):
        cleaned = super().clean()
        if self.instance.status == PokerSession.FINISHED and cleaned.get("cash_out") is None:
            self.add_error("cash_out", "A completed session needs a cash-out amount.")
        return cleaned
