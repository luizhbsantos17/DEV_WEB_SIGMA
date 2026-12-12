from datetime import date, timedelta

import click
from flask.cli import with_appcontext

from aplicacao.apl_cadastrar_material import AplCadastrarMaterial
from aplicacao.apl_cadastrar_produto import AplCadastrarProduto
from aplicacao.apl_controlar_movimentacao import AplControlarMovimentacao
from persistencia.usuario_dao import UsuarioDAO


@click.command("seed")
@with_appcontext
def seed_command():
    """Popula o banco com dados de exemplo para a demonstração.

    Os dados passam pelas classes de aplicação, com as mesmas regras da interface.
    As movimentações de exemplo são registradas em nome do administrador (RNF04),
    por isso ele precisa existir antes.
    """
    if AplControlarMovimentacao.listar_itens():
        click.echo("O banco já possui itens; nada foi alterado.")
        return

    autor = UsuarioDAO.obter_administrador()
    if autor is None:
        raise click.ClickException(
            "Crie o administrador antes (primeiro acesso pelo navegador ou "
            "'flask criar-admin admin') e rode 'flask seed' de novo."
        )

    hoje = date.today()

    def cadastrar(apl, dados):
        item, erros = apl.salvar(dados, autor=autor)
        if erros:
            raise click.ClickException(f"Dados de exemplo inválidos: {erros}")
        return item

    def material(nome, cor, unidade, preco, minimo, composicao):
        return cadastrar(AplCadastrarMaterial, {
            "nome": nome,
            "cor": cor,
            "unidade_medida": unidade,
            "preco": preco,
            "estoque_minimo": minimo,
            "composicao": composicao,
            "data_compra": (hoje - timedelta(days=20)).isoformat(),
        })

    def produto(nome, cor, preco, minimo, genero, tamanho, categoria="Geral"):
        return cadastrar(AplCadastrarProduto, {
            "nome": nome,
            "cor": cor,
            "unidade_medida": "un",
            "preco": preco,
            "estoque_minimo": minimo,
            "genero": genero,
            "tamanho": tamanho,
            "categoria": categoria,
        })

    malha = material(
        "Malha algodão penteado", "Branco", "m", "18.90", "30", "100% algodão"
    )
    tricoline = material(
        "Tecido tricoline", "Azul marinho", "m", "22.50", "20", "100% algodão"
    )
    linha = material(
        "Linha de costura", "Preto", "rolo", "6.50", "10", "100% poliéster"
    )
    elastico = material(
        "Elástico chato 3 cm", "Branco", "m", "1.20", "50", "Poliéster/elastano"
    )
    botao = material("Botão 4 furos", "Bege", "un", "0.15", "200", "Poliéster")
    material("Zíper 15 cm", "Preto", "un", "1.80", "40", "Nylon")

    camiseta_m = produto("Camiseta básica", "Branco", "39.90", "10", "Unissex", "M")
    camiseta_g = produto("Camiseta básica", "Branco", "39.90", "10", "Unissex", "G")
    calca = produto("Calça jeans", "Azul", "129.90", "5", "Feminino", "40")
    vestido = produto("Vestido infantil", "Rosa", "79.90", "4", "Feminino", "Único", "Infantil")
    bermuda = produto("Bermuda sarja", "Cáqui", "69.90", "5", "Masculino", "42")

    def movimentar(tipo, dias_atras, observacao, linhas):
        _, erros = AplControlarMovimentacao.registrar(
            tipo=tipo,
            data_movimentacao=(hoje - timedelta(days=dias_atras)).isoformat(),
            linhas=[(str(item.id), quantidade) for item, quantidade in linhas],
            autor=autor,
            observacao=observacao,
        )
        if erros:
            raise click.ClickException(f"Movimentação de exemplo inválida: {erros}")

    movimentar(
        "ENTRADA",
        20,
        "Compra do fornecedor Têxtil Sul",
        [
            (malha, "120"),
            (tricoline, "60"),
            (linha, "25"),
            (elastico, "200"),
            (botao, "1000"),
        ],
    )
    movimentar(
        "ENTRADA",
        15,
        "Produção da semana",
        [
            (camiseta_m, "40"),
            (camiseta_g, "30"),
            (calca, "12"),
            (vestido, "8"),
            (bermuda, "6"),
        ],
    )
    movimentar(
        "SAIDA", 10, "Uso na produção", [(malha, "95"), (linha, "12"), (elastico, "80")]
    )
    movimentar(
        "SAIDA",
        5,
        "Vendas da semana",
        [(camiseta_m, "32"), (calca, "4"), (vestido, "2"), (bermuda, "6")],
    )
    movimentar("SAIDA", 2, "Uso na produção", [(tricoline, "15"), (botao, "300")])

    AplCadastrarProduto.excluir(bermuda)  # item com movimentações é inativado (RN06)
    click.echo("Dados de exemplo criados.")
