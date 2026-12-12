from aplicacao.apl_cadastrar_item import AplCadastrarItem
from models.produto import Produto
from persistencia.item_estoque_dao import ProdutoDAO


class AplCadastrarProduto(AplCadastrarItem):
    """UC01 – Cadastrar Produto (RF08, RN02)."""

    modelo = Produto
    dao = ProdutoDAO
