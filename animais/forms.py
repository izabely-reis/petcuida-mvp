from django import forms

from .models import Animal

GRUPOS = [
    (
        "Dados básicos",
        [
            "nome",
            "idade",
            "sexo",
            "porte",
            "raca",
            "castrado",
            "vacinado",
            "vermifugado",
        ],
    ),
    (
        "Comportamento",
        [
            "temperamento",
            "convive_com_criancas",
            "convive_com_outros_animais",
            "medos_e_gatilhos",
        ],
    ),
    ("Alimentação", ["tipo_alimentacao", "refeicoes_por_dia", "restricoes_alimentares"]),
    ("Rotina", ["passeios_por_dia", "rotina"]),
    ("Cuidados", ["cuidados_saude", "cuidados_gerais"]),
]


class AnimalForm(forms.ModelForm):
    class Meta:
        model = Animal
        fields = [campo for _, campos in GRUPOS for campo in campos]
        widgets = {
            "temperamento": forms.Textarea(attrs={"rows": 3}),
            "medos_e_gatilhos": forms.Textarea(attrs={"rows": 2}),
            "restricoes_alimentares": forms.Textarea(attrs={"rows": 2}),
            "rotina": forms.Textarea(attrs={"rows": 3}),
            "cuidados_saude": forms.Textarea(attrs={"rows": 3}),
            "cuidados_gerais": forms.Textarea(attrs={"rows": 3}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            classe = "form-select" if isinstance(campo.widget, forms.Select) else "form-control"
            campo.widget.attrs["class"] = classe

    def clean_nome(self):
        nome = " ".join(self.cleaned_data["nome"].split())
        if len(nome) < 2:
            raise forms.ValidationError("Informe o nome do animal (mínimo de 2 letras).")
        return nome

    def grupos(self):
        """Campos agrupados por seção, para exibir no template."""
        return [(titulo, [self[nome] for nome in campos]) for titulo, campos in GRUPOS]
