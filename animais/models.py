from django.conf import settings
from django.core.validators import MaxValueValidator, MinValueValidator
from django.db import models
from django.urls import reverse


class SimNao(models.TextChoices):
    SIM = "sim", "Sim"
    NAO = "nao", "Não"
    NAO_SEI = "nao_sei", "Não sei"


class Animal(models.Model):
    """Cão acolhido, com as informações usadas para gerar o manual."""

    class Sexo(models.TextChoices):
        MACHO = "M", "Macho"
        FEMEA = "F", "Fêmea"

    class Porte(models.TextChoices):
        PEQUENO = "P", "Pequeno"
        MEDIO = "M", "Médio"
        GRANDE = "G", "Grande"

    # Dados básicos
    nome = models.CharField("Nome", max_length=100)
    idade = models.CharField(
        "Idade aproximada", max_length=50, help_text="Ex.: 2 anos e 3 meses"
    )
    sexo = models.CharField("Sexo", max_length=1, choices=Sexo.choices)
    porte = models.CharField("Porte", max_length=1, choices=Porte.choices)
    raca = models.CharField(
        "Raça", max_length=100, blank=True, default="SRD (sem raça definida)"
    )
    castrado = models.CharField(
        "Castrado(a)", max_length=10, choices=SimNao.choices, default=SimNao.NAO_SEI
    )
    vacinado = models.CharField(
        "Vacinas em dia", max_length=10, choices=SimNao.choices, default=SimNao.NAO_SEI
    )
    vermifugado = models.CharField(
        "Vermifugado(a)", max_length=10, choices=SimNao.choices, default=SimNao.NAO_SEI
    )

    # Comportamento
    temperamento = models.TextField(
        "Temperamento",
        help_text="Como o cão se comporta no dia a dia (calmo, brincalhão, tímido...).",
    )
    convive_com_criancas = models.CharField(
        "Convive bem com crianças",
        max_length=10,
        choices=SimNao.choices,
        default=SimNao.NAO_SEI,
    )
    convive_com_outros_animais = models.CharField(
        "Convive bem com outros animais",
        max_length=10,
        choices=SimNao.choices,
        default=SimNao.NAO_SEI,
    )
    medos_e_gatilhos = models.TextField(
        "Medos e gatilhos",
        blank=True,
        help_text="Ex.: barulho de fogos, ficar sozinho, visitas.",
    )

    # Alimentação
    tipo_alimentacao = models.CharField(
        "Tipo de alimentação",
        max_length=150,
        blank=True,
        help_text="Ex.: ração seca para adultos.",
    )
    refeicoes_por_dia = models.PositiveSmallIntegerField(
        "Refeições por dia",
        default=2,
        validators=[MinValueValidator(1), MaxValueValidator(8)],
    )
    restricoes_alimentares = models.TextField(
        "Restrições alimentares", blank=True, help_text="Alimentos a evitar, alergias."
    )

    # Rotina
    passeios_por_dia = models.PositiveSmallIntegerField(
        "Passeios por dia",
        default=2,
        validators=[MaxValueValidator(10)],
    )
    rotina = models.TextField(
        "Rotina",
        blank=True,
        help_text="Horários de sono, brincadeiras, onde dorme, tempo sozinho.",
    )

    # Cuidados
    cuidados_saude = models.TextField(
        "Cuidados com a saúde",
        blank=True,
        help_text="Tratamentos, medicações e acompanhamento em andamento.",
    )
    cuidados_gerais = models.TextField(
        "Outros cuidados",
        blank=True,
        help_text="Banho, escovação, higiene, adaptação ao novo lar.",
    )

    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="animais_cadastrados",
    )
    criado_em = models.DateTimeField(auto_now_add=True)
    atualizado_em = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["nome"]
        verbose_name = "animal"
        verbose_name_plural = "animais"

    def __str__(self):
        return self.nome

    def get_absolute_url(self):
        return reverse("animal_detalhe", args=[self.pk])


class Manual(models.Model):
    """Registro de cada geração de manual em PDF (com sucesso ou erro)."""

    class Status(models.TextChoices):
        GERADO = "gerado", "Gerado"
        ERRO = "erro", "Erro"

    animal = models.ForeignKey(
        Animal, on_delete=models.CASCADE, related_name="manuais"
    )
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="manuais_gerados",
    )
    gerado_em = models.DateTimeField(auto_now_add=True)
    arquivo = models.FileField(upload_to="manuais/", blank=True)
    status = models.CharField(
        max_length=10, choices=Status.choices, default=Status.GERADO
    )
    mensagem_erro = models.TextField(blank=True)

    class Meta:
        ordering = ["-gerado_em", "-id"]
        verbose_name = "manual"
        verbose_name_plural = "manuais"

    def __str__(self):
        return f"Manual de {self.animal} ({self.get_status_display()})"
