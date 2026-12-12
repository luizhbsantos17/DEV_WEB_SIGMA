"""CtrlMateriais: cadastro de materiais (subsistema estoque)."""

from aplicacao.apl_cadastrar_material import AplCadastrarMaterial
from controllers.itens import criar_blueprint_itens

bp = criar_blueprint_itens(
    "materiais", AplCadastrarMaterial, titulo="Materiais", singular="Material"
)
