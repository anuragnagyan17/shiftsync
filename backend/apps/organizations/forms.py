from apps.models import Role, Shift
from django import forms


class ShiftForm(forms.ModelForm):
    class Meta:
        model = Shift
        fields = ["role", "start", "end", "required_staff"]

    def __init__(self, org, data):
        super().__init__(data)
        self.fields["role"].queryset = Role.objects.filter(organization=org)
        self.fields["required_staff"] = forms.IntegerField(min_value=1, max_value=500)
