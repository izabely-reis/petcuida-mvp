import shutil
import tempfile
from unittest import mock

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Animal, Manual
from .pdf import gerar_manual_pdf

MEDIA_TESTE = tempfile.mkdtemp(prefix="petcuida-testes-")


def tearDownModule():
    shutil.rmtree(MEDIA_TESTE, ignore_errors=True)


def dados_formulario(**extra):
    """Dados válidos para o formulário de cadastro."""
    dados = {
        "nome": "Thor",
        "idade": "2 anos",
        "sexo": "M",
        "porte": "M",
        "raca": "SRD",
        "castrado": "sim",
        "vacinado": "sim",
        "vermifugado": "nao_sei",
        "temperamento": "Calmo e carinhoso.",
        "convive_com_criancas": "sim",
        "convive_com_outros_animais": "nao_sei",
        "medos_e_gatilhos": "Fogos de artifício.",
        "tipo_alimentacao": "Ração seca para adultos",
        "refeicoes_por_dia": 2,
        "restricoes_alimentares": "",
        "passeios_por_dia": 2,
        "rotina": "Dorme dentro de casa.",
        "cuidados_saude": "",
        "cuidados_gerais": "",
    }
    dados.update(extra)
    return dados


@override_settings(MEDIA_ROOT=MEDIA_TESTE)
class BaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.usuario = get_user_model().objects.create_user(
            "voluntaria", password="senha-segura-123"
        )
        cls.animal = Animal.objects.create(
            nome="Mel",
            idade="3 anos",
            sexo=Animal.Sexo.FEMEA,
            porte=Animal.Porte.PEQUENO,
            temperamento="Brincalhona.",
            criado_por=cls.usuario,
        )

    def entrar(self):
        self.client.force_login(self.usuario)


class AutenticacaoTests(BaseTestCase):
    def test_home_exige_login(self):
        resposta = self.client.get(reverse("home"))
        self.assertRedirects(resposta, "/login/?next=/")

    def test_rotas_protegidas_redirecionam_para_login(self):
        rotas = [
            reverse("animal_lista"),
            reverse("animal_novo"),
            reverse("animal_detalhe", args=[self.animal.pk]),
            reverse("manual_historico"),
            reverse("manual_download", args=[1]),
        ]
        for rota in rotas:
            with self.subTest(rota=rota):
                resposta = self.client.get(rota)
                self.assertEqual(resposta.status_code, 302)
                self.assertTrue(resposta["Location"].startswith("/login/"))

    def test_gerar_manual_exige_login(self):
        resposta = self.client.post(reverse("manual_gerar", args=[self.animal.pk]))
        self.assertEqual(resposta.status_code, 302)
        self.assertTrue(resposta["Location"].startswith("/login/"))
        self.assertEqual(Manual.objects.count(), 0)

    def test_login_valido(self):
        resposta = self.client.post(
            reverse("login"),
            {"username": "voluntaria", "password": "senha-segura-123"},
        )
        self.assertRedirects(resposta, reverse("home"))

    def test_login_invalido(self):
        resposta = self.client.post(
            reverse("login"), {"username": "voluntaria", "password": "errada"}
        )
        self.assertEqual(resposta.status_code, 200)
        self.assertTrue(resposta.context["form"].errors)
        self.assertContains(resposta, "Usuário ou senha incorretos")

    def test_logout_por_post(self):
        self.entrar()
        resposta = self.client.post(reverse("logout"))
        self.assertRedirects(resposta, reverse("login"))
        self.assertEqual(self.client.get(reverse("home")).status_code, 302)

    def test_logout_por_get_nao_e_permitido(self):
        self.entrar()
        self.assertEqual(self.client.get(reverse("logout")).status_code, 405)

    def test_usuario_logado_nao_ve_tela_de_login(self):
        self.entrar()
        resposta = self.client.get(reverse("login"))
        self.assertRedirects(resposta, reverse("home"))


class AnimalTests(BaseTestCase):
    def setUp(self):
        self.entrar()

    def test_home_mostra_resumo(self):
        resposta = self.client.get(reverse("home"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Mel")
        self.assertEqual(resposta.context["total_animais"], 1)

    def test_lista_mostra_animais(self):
        resposta = self.client.get(reverse("animal_lista"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Mel")

    def test_lista_busca_por_nome(self):
        Animal.objects.create(
            nome="Bidu",
            idade="1 ano",
            sexo="M",
            porte="G",
            temperamento="Agitado.",
        )
        resposta = self.client.get(reverse("animal_lista"), {"q": "bidu"})
        self.assertContains(resposta, "Bidu")
        self.assertNotContains(resposta, "Mel")

    def test_lista_busca_sem_resultado(self):
        resposta = self.client.get(reverse("animal_lista"), {"q": "inexistente"})
        self.assertContains(resposta, "Nenhum animal encontrado")

    def test_lista_vazia(self):
        Animal.objects.all().delete()
        resposta = self.client.get(reverse("animal_lista"))
        self.assertContains(resposta, "Nenhum animal cadastrado ainda")

    def test_lista_paginada(self):
        Animal.objects.bulk_create(
            [
                Animal(
                    nome=f"Cão {i:02d}",
                    idade="1 ano",
                    sexo="M",
                    porte="P",
                    temperamento="Calmo.",
                )
                for i in range(25)
            ]
        )
        pagina_1 = self.client.get(reverse("animal_lista"))
        self.assertEqual(pagina_1.context["pagina"].paginator.num_pages, 2)
        pagina_2 = self.client.get(reverse("animal_lista"), {"page": 2})
        self.assertEqual(pagina_2.status_code, 200)
        self.assertContains(pagina_2, "Anterior")

    def test_formulario_de_cadastro_abre(self):
        resposta = self.client.get(reverse("animal_novo"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Cadastrar animal")

    def test_cadastro_valido_cria_animal(self):
        resposta = self.client.post(reverse("animal_novo"), dados_formulario())
        animal = Animal.objects.get(nome="Thor")
        self.assertRedirects(resposta, animal.get_absolute_url())
        self.assertEqual(animal.criado_por, self.usuario)

    def test_cadastro_normaliza_espacos_do_nome(self):
        self.client.post(reverse("animal_novo"), dados_formulario(nome="  Rex   Jr  "))
        self.assertTrue(Animal.objects.filter(nome="Rex Jr").exists())

    def test_cadastro_sem_nome_e_rejeitado(self):
        resposta = self.client.post(reverse("animal_novo"), dados_formulario(nome=""))
        self.assertEqual(resposta.status_code, 200)
        self.assertIn("nome", resposta.context["form"].errors)
        self.assertFalse(Animal.objects.filter(nome="").exists())

    def test_cadastro_com_nome_muito_curto_e_rejeitado(self):
        resposta = self.client.post(reverse("animal_novo"), dados_formulario(nome="A"))
        self.assertIn("nome", resposta.context["form"].errors)

    def test_cadastro_com_valores_fora_do_limite(self):
        resposta = self.client.post(
            reverse("animal_novo"),
            dados_formulario(refeicoes_por_dia=0, passeios_por_dia=50),
        )
        erros = resposta.context["form"].errors
        self.assertIn("refeicoes_por_dia", erros)
        self.assertIn("passeios_por_dia", erros)
        self.assertEqual(Animal.objects.filter(nome="Thor").count(), 0)

    def test_cadastro_com_opcao_invalida_e_rejeitado(self):
        resposta = self.client.post(
            reverse("animal_novo"), dados_formulario(sexo="X", porte="Z")
        )
        self.assertIn("sexo", resposta.context["form"].errors)
        self.assertIn("porte", resposta.context["form"].errors)

    def test_detalhe_mostra_dados(self):
        resposta = self.client.get(self.animal.get_absolute_url())
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Brincalhona.")
        self.assertContains(resposta, "Nenhum manual gerado para este animal")

    def test_detalhe_inexistente_retorna_404(self):
        resposta = self.client.get(reverse("animal_detalhe", args=[9999]))
        self.assertEqual(resposta.status_code, 404)

    def test_representacoes_em_texto(self):
        self.assertEqual(str(self.animal), "Mel")
        manual = Manual.objects.create(animal=self.animal, status=Manual.Status.ERRO)
        self.assertEqual(str(manual), "Manual de Mel (Erro)")


class ManualTests(BaseTestCase):
    def setUp(self):
        self.entrar()
        self.url_gerar = reverse("manual_gerar", args=[self.animal.pk])

    def test_gerar_exige_post(self):
        self.assertEqual(self.client.get(self.url_gerar).status_code, 405)
        self.assertEqual(Manual.objects.count(), 0)

    def test_gerar_cria_manual_com_pdf(self):
        resposta = self.client.post(self.url_gerar, follow=True)
        self.assertRedirects(resposta, self.animal.get_absolute_url())
        manual = Manual.objects.get()
        self.assertEqual(manual.status, Manual.Status.GERADO)
        self.assertEqual(manual.criado_por, self.usuario)
        self.assertEqual(manual.animal, self.animal)
        with manual.arquivo.open("rb") as arquivo:
            conteudo = arquivo.read()
        self.assertTrue(conteudo.startswith(b"%PDF"))
        self.assertContains(resposta, "Manual gerado com sucesso")

    def test_gerar_varias_vezes_mantem_historico(self):
        self.client.post(self.url_gerar)
        self.client.post(self.url_gerar)
        self.assertEqual(self.animal.manuais.count(), 2)

    def test_falha_na_geracao_registra_erro(self):
        with mock.patch(
            "animais.views.gerar_manual_pdf", side_effect=RuntimeError("falha simulada")
        ), self.assertLogs("animais.views", level="ERROR"):
            resposta = self.client.post(self.url_gerar, follow=True)
        manual = Manual.objects.get()
        self.assertEqual(manual.status, Manual.Status.ERRO)
        self.assertIn("falha simulada", manual.mensagem_erro)
        self.assertFalse(manual.arquivo)
        self.assertContains(resposta, "Não foi possível gerar o manual")

    def test_download_devolve_pdf(self):
        self.client.post(self.url_gerar)
        manual = Manual.objects.get()
        resposta = self.client.get(reverse("manual_download", args=[manual.pk]))
        self.assertEqual(resposta.status_code, 200)
        self.assertEqual(resposta["Content-Type"], "application/pdf")
        self.assertTrue(b"".join(resposta.streaming_content).startswith(b"%PDF"))
        resposta.close()

    def test_download_de_manual_com_erro_retorna_404(self):
        manual = Manual.objects.create(animal=self.animal, status=Manual.Status.ERRO)
        resposta = self.client.get(reverse("manual_download", args=[manual.pk]))
        self.assertEqual(resposta.status_code, 404)

    def test_download_sem_arquivo_retorna_404(self):
        manual = Manual.objects.create(animal=self.animal, status=Manual.Status.GERADO)
        resposta = self.client.get(reverse("manual_download", args=[manual.pk]))
        self.assertEqual(resposta.status_code, 404)

    def test_download_com_arquivo_removido_retorna_404(self):
        self.client.post(self.url_gerar)
        manual = Manual.objects.get()
        manual.arquivo.delete(save=False)
        resposta = self.client.get(reverse("manual_download", args=[manual.pk]))
        self.assertEqual(resposta.status_code, 404)

    def test_historico_lista_manuais(self):
        self.client.post(self.url_gerar)
        Manual.objects.create(animal=self.animal, status=Manual.Status.ERRO)
        resposta = self.client.get(reverse("manual_historico"))
        self.assertEqual(resposta.status_code, 200)
        self.assertContains(resposta, "Gerado")
        self.assertContains(resposta, "Erro")

    def test_historico_vazio(self):
        resposta = self.client.get(reverse("manual_historico"))
        self.assertContains(resposta, "Nenhum manual foi gerado ainda")

    def test_detalhe_mostra_historico_do_animal(self):
        self.client.post(self.url_gerar)
        resposta = self.client.get(self.animal.get_absolute_url())
        self.assertContains(resposta, "Abrir PDF")


class GeracaoDePdfTests(BaseTestCase):
    def assert_pdf_valido(self, conteudo):
        self.assertTrue(conteudo.startswith(b"%PDF"))
        self.assertIn(b"%%EOF", conteudo[-20:])

    def test_pdf_com_acentos_e_campos_vazios(self):
        self.assert_pdf_valido(gerar_manual_pdf(self.animal))

    def test_pdf_com_texto_longo_ocupa_varias_paginas(self):
        self.animal.cuidados_saude = "Cuidado diário com acentuação. " * 800
        self.animal.rotina = "\n".join(f"Linha {i} da rotina." for i in range(300))
        conteudo = gerar_manual_pdf(self.animal)
        self.assert_pdf_valido(conteudo)
        self.assertGreater(conteudo.count(b"/Type /Page\n"), 2)

    def test_pdf_com_palavra_enorme_sem_espacos(self):
        self.animal.temperamento = "A" * 3000
        self.assert_pdf_valido(gerar_manual_pdf(self.animal))

    def test_pdf_com_caracteres_especiais_e_emoji(self):
        self.animal.nome = "Bolt <&> 🐶"
        self.animal.temperamento = "Gosta de <b>brincar</b> & correr 🐾"
        self.assert_pdf_valido(gerar_manual_pdf(self.animal))
