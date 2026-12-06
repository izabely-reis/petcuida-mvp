# PetCuida — MVP

Aplicação web para voluntários registrarem informações de cães acolhidos e gerarem um manual personalizado em PDF para apoiar a adoção responsável.

## Tecnologias

- Python 3.12
- Django 5.2
- SQLite 3
- Bootstrap 5.3.3
- ReportLab 5.1.0

## Funcionalidades

- Login e logout de voluntários (autenticação nativa do Django).
- Cadastro e listagem de animais, com busca por nome ou raça e paginação.
- Consulta dos dados cadastrados.
- Geração de manual PDF e histórico de gerações com status `gerado` ou `erro`.
- Download do PDF por uma rota protegida (os arquivos não ficam acessíveis por URL pública).
- Rotas protegidas por autenticação, formulários com CSRF e validação no servidor.

## Estrutura do projeto

```
manage.py
requirements.txt
config/            configurações, URLs, WSGI/ASGI
animais/           aplicação principal
  models.py        Animal e Manual
  forms.py         formulário de cadastro e validações
  views.py         telas, geração e download do PDF
  pdf.py           montagem do manual com ReportLab
  templates/       telas em Bootstrap (animais/ e registration/)
  tests.py         testes automatizados
```

## Executar localmente

> Recomendado: Python 3.12 instalado.
> Rode os comandos **dentro da pasta do projeto** (a que contém `manage.py`), uma linha por vez.

### Windows (PowerShell)

```
py -3.12 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Se o PowerShell bloquear o `Activate.ps1` ("a execução de scripts foi desabilitada neste sistema"), libere uma vez para o seu usuário:

```
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned
```

Se o comando `python` responder "Python não foi encontrado", o ambiente virtual não está ativo. Ative-o (`(.venv)` deve aparecer no início da linha) ou use `py -3.12` no lugar de `python`.

### Linux / macOS

```
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Acesse http://127.0.0.1:8000/ e entre com o usuário criado em `createsuperuser`. O painel administrativo fica em `/admin/`.

## Como usar

1. Entre com o seu usuário de voluntário.
2. Em **Cadastrar animal**, preencha os dados básicos, comportamento, alimentação, rotina e cuidados.
3. Na página do animal, clique em **Gerar manual em PDF**.
4. Use **Abrir PDF** para visualizar ou baixar o manual. Cada geração fica registrada no histórico, com o status `gerado` ou `erro`.
5. Compartilhe o PDF com o adotante fora do sistema.

## Variáveis de ambiente

| Variável | Padrão | Uso |
| --- | --- | --- |
| `DJANGO_DEBUG` | `True` | Use `False` em produção. |
| `DJANGO_SECRET_KEY` | chave insegura de desenvolvimento | **Obrigatória** quando `DJANGO_DEBUG=False`. |
| `DJANGO_ALLOWED_HOSTS` | `localhost,127.0.0.1` | Hosts permitidos, separados por vírgula. |
| `DJANGO_HTTPS` | `False` | Com `True`, ativa redirecionamento para HTTPS, cookies seguros e HSTS. |

O projeto não lê arquivos `.env` automaticamente. O `.env.example` é só um modelo. No PowerShell, defina com `$env:NOME = "valor"`; no Linux/macOS, com `export NOME=valor`.

## Testes automatizados

```
python manage.py test
```

Os testes cobrem autenticação (login, logout, rotas protegidas), cadastro com dados válidos e inválidos, listagem, busca e paginação, geração do PDF (sucesso e falha com registro de `erro`), download protegido e a montagem do PDF com acentos, caracteres especiais e textos longos.

### Cobertura de testes

```
pip install coverage
coverage run manage.py test
coverage report -m
```

O arquivo `.coveragerc` ignora migrations, `manage.py`, os testes e os arquivos de configuração (`settings`, `wsgi`, `asgi`). A linha `TOTAL` do relatório traz a porcentagem.

### Integração contínua (GitHub Actions)

O workflow `.github/workflows/tests.yml` roda a cada `push` e Pull Request para `main`: instala as dependências, confere se as migrations estão commitadas e executa os testes com cobertura. O resultado aparece na aba **Actions** do repositório.

## Acesso por celular na mesma rede

Defina o IP local do computador em `DJANGO_ALLOWED_HOSTS` e execute `python manage.py runserver 0.0.0.0:8000`. No PowerShell:

```
$env:DJANGO_ALLOWED_HOSTS = "127.0.0.1,localhost,IP-DO-COMPUTADOR"
python manage.py runserver 0.0.0.0:8000
```

Acesse `http://IP-DO-COMPUTADOR:8000/` no celular conectado à mesma rede. Se não abrir, verifique se o Firewall do Windows está bloqueando a porta 8000. Não exponha o servidor de desenvolvimento à internet.

## Modelo de dados

- `Animal`: dados básicos, comportamento, alimentação, rotina e cuidados.
- `Manual`: FK para `Animal`, data de geração, arquivo PDF, status e mensagem de erro.
- Relacionamento: um Animal pode possuir vários Manuais (1:N).

## Versionamento com Git e GitHub

Crie um repositório vazio no GitHub e, na pasta do projeto, execute:

```
git init
git add .
git commit -m "chore: estrutura inicial do projeto Django"
git branch -M main
git remote add origin https://github.com/SEU-USUARIO/petcuida-mvp.git
git push -u origin main
```

### Estratégia de branches e commits

Trabalhe em branches curtas por funcionalidade e abra Pull Requests para `main`:

```
git checkout -b feat/autenticacao
# implemente e teste
git add .
git commit -m "feat: adiciona autenticação de voluntários"
git push -u origin feat/autenticacao
```

Sugestão de sequência de commits:

1. `chore: estrutura inicial do projeto Django`
2. `feat: implementa autenticação de voluntários`
3. `feat: adiciona cadastro e listagem de animais`
4. `feat: gera manual personalizado em PDF`
5. `test: adiciona testes do fluxo principal`
6. `docs: documenta instalação e validação do MVP`

Use mensagens no padrão Conventional Commits (`feat`, `fix`, `test`, `docs`, `refactor`, `chore`). Não versione `db.sqlite3`, arquivos em `media/`, senhas, chaves secretas ou dados reais de adotantes/voluntários. Não envie o projeto compactado (`.zip`): suba as pastas e arquivos diretamente. Faça commits pequenos e execute os testes antes de integrar alterações.

## Limitações desta versão

- Protótipo/MVP local: não inclui hospedagem pública, integração com WhatsApp, QR Code, aplicativo nativo ou acompanhamento pós-adoção.
- O PDF é gerado no servidor local; o compartilhamento com o adotante é realizado pelo voluntário fora do sistema.
- Cadastro de usuários é administrativo: crie contas de voluntários pelo Django Admin ou `createsuperuser`.
- A edição e a exclusão de animais são feitas pelo Django Admin (`/admin/`).
- A aplicação não substitui avaliação ou orientação veterinária.

## Antes de produção

Defina `DJANGO_SECRET_KEY` forte via variável de ambiente, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_HTTPS=True` com HTTPS configurado, e armazenamento/backup apropriados. Rode `python manage.py check --deploy` para revisar as configurações. Configure também proteção contra tentativas repetidas de login (rate limiting), política de retenção dos PDFs e permissões de acesso aos arquivos. O servidor `runserver` é apenas para desenvolvimento.
