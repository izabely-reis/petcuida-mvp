"""Geração do manual de cuidados em PDF (ReportLab)."""
from io import BytesIO
from xml.sax.saxutils import escape

from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

COR_PRIMARIA = colors.HexColor("#2F6F5E")
COR_FUNDO_SECAO = colors.HexColor("#E8F3EF")
COR_BORDA = colors.HexColor("#CFDAD6")

DICAS = [
    "Nos primeiros dias, reserve um cantinho tranquilo para o cão se acostumar "
    "com a casa, sem pressa para apresentá-lo a todas as pessoas.",
    "Mantenha a alimentação atual no início. Se for trocar a ração, faça a "
    "transição aos poucos, misturando a antiga com a nova.",
    "Siga a rotina de refeições e passeios descrita neste manual e ajuste com calma.",
    "Nos passeios, use guia e coleira ou peitoral bem ajustados, e uma plaquinha "
    "de identificação com o seu telefone.",
    "Agende uma consulta com um(a) veterinário(a) logo no início e mantenha "
    "vacinas e vermífugos em dia.",
    "Em caso de dúvidas sobre comportamento ou saúde, procure orientação "
    "profissional e fale com o voluntário ou a ONG responsável.",
]

AVISO = (
    "Este manual reúne as informações registradas pelo voluntário responsável "
    "e não substitui avaliação ou orientação veterinária."
)


def _limpar(valor):
    """Converte para texto compatível com as fontes padrão do PDF (Latin-1/cp1252)."""
    texto = "" if valor is None else str(valor)
    texto = texto.replace("\r\n", "\n").replace("\r", "\n").strip()
    return texto.encode("cp1252", errors="replace").decode("cp1252")


def _para(valor, vazio="Não informado"):
    """Texto seguro para usar dentro de um Paragraph (escapa XML e quebra linhas)."""
    texto = _limpar(valor) or vazio
    return escape(texto).replace("\n", "<br/>")


def _estilos():
    base = getSampleStyleSheet()
    return {
        "titulo": ParagraphStyle(
            "Titulo",
            parent=base["Title"],
            fontName="Helvetica-Bold",
            fontSize=26,
            leading=30,
            alignment=TA_LEFT,
            textColor=COR_PRIMARIA,
            spaceAfter=2,
        ),
        "subtitulo": ParagraphStyle(
            "Subtitulo",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=12,
            leading=16,
            textColor=colors.HexColor("#555555"),
            spaceAfter=10,
        ),
        "secao": ParagraphStyle(
            "Secao",
            parent=base["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=13,
            leading=16,
            textColor=COR_PRIMARIA,
            backColor=COR_FUNDO_SECAO,
            borderPadding=(4, 6, 4, 6),
            spaceBefore=16,
            spaceAfter=10,
            keepWithNext=1,  # evita título de seção sozinho no fim da página
        ),
        "corpo": ParagraphStyle(
            "Corpo",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            spaceAfter=6,
        ),
        "tabela": ParagraphStyle(
            "Tabela",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=14,
        ),
        "marcador": ParagraphStyle(
            "Marcador",
            parent=base["Normal"],
            fontName="Helvetica",
            fontSize=10.5,
            leading=15,
            leftIndent=14,
            bulletIndent=2,
            spaceAfter=4,
        ),
        "aviso": ParagraphStyle(
            "Aviso",
            parent=base["Normal"],
            fontName="Helvetica-Oblique",
            fontSize=9.5,
            leading=13,
            textColor=colors.HexColor("#555555"),
            backColor=colors.HexColor("#F6F6F6"),
            borderPadding=(6, 8, 6, 8),
            spaceBefore=18,
        ),
    }


def _rodape(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#666666"))
    canvas.drawString(2 * cm, 1.2 * cm, "PetCuida - manual de cuidados")
    canvas.drawRightString(A4[0] - 2 * cm, 1.2 * cm, f"Página {doc.page}")
    canvas.restoreState()


def gerar_manual_pdf(animal, gerado_em=None):
    """Gera o manual personalizado do animal e devolve os bytes do PDF."""
    gerado_em = timezone.localtime(gerado_em or timezone.now())
    estilos = _estilos()

    def campo(rotulo, valor):
        return Paragraph(
            f"<b>{escape(rotulo)}:</b> {_para(valor)}", estilos["corpo"]
        )

    historia = [
        Paragraph("Manual de cuidados", estilos["titulo"]),
        Paragraph(
            f"{_para(animal.nome)} &nbsp;|&nbsp; gerado em {gerado_em:%d/%m/%Y}",
            estilos["subtitulo"],
        ),
    ]

    # Dados básicos (valores curtos, então cabem numa tabela)
    linhas = [
        ("Nome", animal.nome),
        ("Idade aproximada", animal.idade),
        ("Sexo", animal.get_sexo_display()),
        ("Porte", animal.get_porte_display()),
        ("Raça", animal.raca),
        ("Castrado(a)", animal.get_castrado_display()),
        ("Vacinas em dia", animal.get_vacinado_display()),
        ("Vermifugado(a)", animal.get_vermifugado_display()),
    ]
    tabela = Table(
        [
            [
                Paragraph(f"<b>{escape(rotulo)}</b>", estilos["tabela"]),
                Paragraph(_para(valor), estilos["tabela"]),
            ]
            for rotulo, valor in linhas
        ],
        colWidths=[4.5 * cm, 12.5 * cm],
    )
    tabela.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.25, COR_BORDA),
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#F4F8F6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    historia += [Paragraph("Dados básicos", estilos["secao"]), tabela]

    historia += [
        Paragraph("Comportamento", estilos["secao"]),
        campo("Temperamento", animal.temperamento),
        campo("Convive bem com crianças", animal.get_convive_com_criancas_display()),
        campo(
            "Convive bem com outros animais",
            animal.get_convive_com_outros_animais_display(),
        ),
        campo("Medos e gatilhos", animal.medos_e_gatilhos),
        Paragraph("Alimentação", estilos["secao"]),
        campo("Tipo de alimentação", animal.tipo_alimentacao),
        campo("Refeições por dia", animal.refeicoes_por_dia),
        campo("Restrições alimentares", animal.restricoes_alimentares),
        Paragraph("Rotina", estilos["secao"]),
        campo("Passeios por dia", animal.passeios_por_dia),
        campo("Como é o dia a dia", animal.rotina),
        Paragraph("Cuidados", estilos["secao"]),
        campo("Saúde", animal.cuidados_saude),
        campo("Outros cuidados", animal.cuidados_gerais),
        Paragraph("Dicas para os primeiros dias", estilos["secao"]),
    ]
    for dica in DICAS:
        historia.append(Paragraph(escape(dica), estilos["marcador"], bulletText="-"))

    historia += [Spacer(1, 4), Paragraph(escape(AVISO), estilos["aviso"])]

    buffer = BytesIO()
    documento = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2 * cm,
        bottomMargin=2 * cm,
        title=_limpar(f"Manual de cuidados - {animal.nome}"),
        author="PetCuida",
    )
    documento.build(historia, onFirstPage=_rodape, onLaterPages=_rodape)
    return buffer.getvalue()
