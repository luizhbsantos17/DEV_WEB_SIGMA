from aplicacao.apl_cadastrar_item import AplCadastrarItem
from models.material import Material
from persistencia.item_estoque_dao import MaterialDAO


class AplCadastrarMaterial(AplCadastrarItem):
    """UC03 – Cadastrar Material (RF01)."""

    modelo = Material
    dao = MaterialDAO
