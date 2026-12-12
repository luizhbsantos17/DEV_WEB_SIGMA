# SIGMA — Sistema Interno de Gestão de Material Armazenado

Controle de estoque de materiais e produtos para uma pequena empresa têxtil.
Disciplina de Desenvolvimento Web — IFES, turma 2024/2, grupo G3.

## Integrantes
- Halisson Julio
- João Vitor Scheidegger
- Luiz Henrique Batista
- Rafael Marques

## Tecnologias
Python 3.10+, Flask, Flask-SQLAlchemy, Flask-Migrate (Alembic), Flask-WTF (CSRF),
Argon2id, SQLite, Bootstrap 5 e Bootstrap Icons.

## Instalação

### Windows (PowerShell)
```bash
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```
Se o PowerShell bloquear a ativação, rode `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` ou use o `cmd` com `.venv\Scripts\activate.bat`.

### Linux / macOS
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Edite o `.env` e troque a `SECRET_KEY`. Para gerar uma chave:
`python -c "import secrets; print(secrets.token_hex(32))"`

## Criar o banco de dados
```bash
flask db upgrade
```

O estoque começa vazio. O comando `flask seed` é opcional para demonstrações e
precisa do administrador já criado, porque as movimentações de exemplo são
registradas em nome dele.

## Executar
```bash
flask run
```
Acesse http://127.0.0.1:5000 no computador que executa o SIGMA. No primeiro
acesso, defina e confirme uma senha de pelo menos 8 caracteres para a conta
`admin`. Depois de entrar, abra **Funcionários** para criar as contas de
operação. Cada funcionário deve trocar a senha temporária no primeiro acesso.

Para uma instalação acessada pela rede, crie a primeira conta pelo terminal
com `flask criar-admin admin` antes de disponibilizar o SIGMA. Sirva o sistema
por HTTPS e defina `SESSION_COOKIE_SECURE=1` no ambiente.

Para executar os testes com bancos SQLite temporários:

```
python -m unittest discover -s tests -v
```

## Arquitetura
Segue o Documento de Projeto do SIGMA: dois subsistemas (estoque e acesso),
cada um em três camadas, numa arquitetura fechada (cada camada usa só a de baixo).

| Camada | Componente | Pacote |
|---|---|---|
| Interface com o Usuário | Interação Humana (CIH) | `templates/`, `static/` |
| Interface com o Usuário | Controle de Interação (CCI) | `controllers/` (Blueprints) |
| Lógica de Negócio | Gerência de Tarefas (CGT) | `aplicacao/` |
| Lógica de Negócio | Domínio do Problema (CDP) | `models/` |
| Gerência de Dados | Gerência de Dados (CGD) | `persistencia/` (DAO + SQLAlchemy) |

| Subsistema | Controlador | Classe de aplicação | DAO |
|---|---|---|---|
| estoque | `materiais.py` | `AplCadastrarMaterial` | `MaterialDAO` |
| estoque | `produtos.py` | `AplCadastrarProduto` | `ProdutoDAO` |
| estoque | `dashboard.py` | `AplConsultarDashboard` | `ItemEstoqueDAO` |
| estoque | `movimentacoes.py` | `AplControlarMovimentacao` | `MovimentacaoDAO`, `ItemEstoqueDAO` |
| acesso | `acesso.py` | `AplControlarAcesso` | `UsuarioDAO` |
| acesso | `funcionarios.py` | `AplGerenciarFuncionarios` | `UsuarioDAO` |

- Os controladores chamam apenas as classes de aplicação.
- As classes de aplicação controlam a transação (`persistencia/transacao.py`);
  os DAOs nunca confirmam.
- `ItemEstoqueDAO.atualizar_saldo` grava o saldo por um `UPDATE` condicionado ao
  saldo disponível, que não deixa o saldo ficar negativo mesmo com acessos simultâneos.

## Regras de negócio implementadas
| Regra | Onde |
|---|---|
| RN01: saldo nunca negativo | `ItemEstoque.debitar` + `ItemEstoqueDAO.atualizar_saldo` + CHECK no banco |
| RN02: campos obrigatórios | `validar()` de cada Model |
| RN03: movimentações definitivas | sem rotas de exclusão + listener que bloqueia delete/update |
| RN04: saldo só muda por movimentação | quantidade fora de `CAMPOS_PERMITIDOS` |
| RN05: avisos conforme os limites do item | Saldo ≤ mínimo, entre mínimo e médio ou acima do máximo |
| RN06: item com movimentação é inativado | `AplCadastrarItem.excluir` |

## Segurança e correspondência com o barema
| Barema (CI4) | SIGMA (Flask) |
|---|---|
| filtro csrf + `csrf_field()` | `CSRFProtect` global + `csrf_token()` em todo formulário |
| autenticação e autorização | Sessão individual e verificação de conta ativa e perfil no servidor |
| `esc()` | autoescape do Jinja2 (nenhum `|safe` no projeto) |
| `allowedFields` | `CAMPOS_PERMITIDOS` em cada Model |
| `(:num)` | `<int:item_id>` |
| POST em ações que alteram dados | salvar, atualizar, excluir, reativar e registrar são POST |
| credenciais no `.env` | `SECRET_KEY` só no `.env` (fora do Git) |
| migrations e seeders | Flask-Migrate (`flask db upgrade`) e `flask seed` |
