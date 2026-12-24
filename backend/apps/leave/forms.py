from django import forms

from apps.leave.services import has_overlapping_leave


class LeaveForm(forms.Form):
    start_date = forms.DateField(widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    end_date = forms.DateField(widget=forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"}))
    reason = forms.CharField(required=False, widget=forms.Textarea(attrs={"rows": 2, "placeholder": "Optional"}))

    def __init__(self, *args, employee, **kwargs):
        super().__init__(*args, **kwargs)
        self.employee = employee

    def clean(self):
        data = super().clean()
        start, end = data.get("start_date"), data.get("end_date")
        if start and end:
            if end < start:
                self.add_error("end_date", "End date cannot be before start date.")
            elif has_overlapping_leave(self.employee, start, end):
                raise forms.ValidationError("You already have a pending or approved leave in these dates.")
        return data
