from django.contrib import admin

from .models import Animal, Manual


@admin.register(Animal)
class AnimalAdmin(admin.ModelAdmin):
    list_display = ("nome", "idade", "sexo", "porte", "criado_por", "criado_em")
    list_filter = ("sexo", "porte")
    search_fields = ("nome", "raca")
    readonly_fields = ("criado_em", "atualizado_em")


@admin.register(Manual)
class ManualAdmin(admin.ModelAdmin):
    list_display = ("animal", "status", "gerado_em", "criado_por")
    list_filter = ("status",)
    readonly_fields = ("gerado_em",)
