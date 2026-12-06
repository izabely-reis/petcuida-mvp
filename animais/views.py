import logging

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.text import slugify
from django.views.decorators.http import require_POST

from .forms import AnimalForm
from .models import Animal, Manual
from .pdf import gerar_manual_pdf

logger = logging.getLogger(__name__)

ANIMAIS_POR_PAGINA = 20


@login_required
def home(request):
    contexto = {
        "total_animais": Animal.objects.count(),
        "total_gerados": Manual.objects.filter(status=Manual.Status.GERADO).count(),
        "total_erros": Manual.objects.filter(status=Manual.Status.ERRO).count(),
        "ultimos_animais": Animal.objects.order_by("-criado_em")[:5],
    }
    return render(request, "animais/home.html", contexto)


@login_required
def animal_lista(request):
    busca = request.GET.get("q", "").strip()
    animais = Animal.objects.all()
    if busca:
        animais = animais.filter(Q(nome__icontains=busca) | Q(raca__icontains=busca))
    pagina = Paginator(animais, ANIMAIS_POR_PAGINA).get_page(request.GET.get("page"))
    return render(request, "animais/animal_lista.html", {"pagina": pagina, "busca": busca})


@login_required
def animal_novo(request):
    if request.method == "POST":
        form = AnimalForm(request.POST)
        if form.is_valid():
            animal = form.save(commit=False)
            animal.criado_por = request.user
            animal.save()
            messages.success(request, f"{animal.nome} foi cadastrado com sucesso.")
            return redirect(animal)
    else:
        form = AnimalForm()
    return render(request, "animais/animal_form.html", {"form": form})


@login_required
def animal_detalhe(request, pk):
    animal = get_object_or_404(Animal, pk=pk)
    return render(
        request,
        "animais/animal_detalhe.html",
        {"animal": animal, "manuais": animal.manuais.select_related("criado_por")},
    )


@login_required
@require_POST
def manual_gerar(request, pk):
    animal = get_object_or_404(Animal, pk=pk)
    try:
        conteudo = gerar_manual_pdf(animal)
        nome_arquivo = (
            f"manual-{slugify(animal.nome) or 'animal'}-{animal.pk}-"
            f"{timezone.now():%Y%m%d%H%M%S}.pdf"
        )
        manual = Manual(
            animal=animal, criado_por=request.user, status=Manual.Status.GERADO
        )
        manual.arquivo.save(nome_arquivo, ContentFile(conteudo), save=False)
        manual.save()
    except Exception as erro:  # noqa: BLE001 - qualquer falha vira um registro de erro
        logger.exception("Falha ao gerar o manual do animal %s", animal.pk)
        Manual.objects.create(
            animal=animal,
            criado_por=request.user,
            status=Manual.Status.ERRO,
            mensagem_erro=f"{type(erro).__name__}: {erro}"[:500],
        )
        messages.error(
            request,
            "Não foi possível gerar o manual. A falha foi registrada no histórico.",
        )
    else:
        messages.success(request, "Manual gerado com sucesso.")
    return redirect("animal_detalhe", pk=animal.pk)


@login_required
def manual_historico(request):
    manuais = Manual.objects.select_related("animal", "criado_por")
    pagina = Paginator(manuais, ANIMAIS_POR_PAGINA).get_page(request.GET.get("page"))
    return render(request, "animais/manual_historico.html", {"pagina": pagina})


@login_required
def manual_download(request, pk):
    manual = get_object_or_404(Manual, pk=pk, status=Manual.Status.GERADO)
    if not manual.arquivo:
        raise Http404("Este manual não possui arquivo.")
    try:
        arquivo = manual.arquivo.open("rb")
    except FileNotFoundError as erro:
        raise Http404("Arquivo do manual não encontrado.") from erro
    nome = f"manual-{slugify(manual.animal.nome) or 'animal'}.pdf"
    return FileResponse(arquivo, content_type="application/pdf", filename=nome)
