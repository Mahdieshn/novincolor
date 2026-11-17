from django import forms


class CategoryIconInput(forms.TextInput):
    template_name = "catalog/widgets/icon_input.html"

    class Media:
        css = {"all": ("catalog/icon-input.css",)}
        js = ("catalog/icon-input.js",)
