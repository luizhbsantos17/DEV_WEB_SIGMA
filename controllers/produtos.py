"""CtrlProdutos: cadastro de produtos (subsistema estoque)."""

from aplicacao.apl_cadastrar_produto import AplCadastrarProduto
from controllers.itens import criar_blueprint_itens

bp = criar_blueprint_itens(
    "produtos", AplCadastrarProduto, titulo="Produtos", singular="Produto"
)
