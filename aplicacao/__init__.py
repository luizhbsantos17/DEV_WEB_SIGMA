"""Componente de Gerência de Tarefas (CGT): classes de aplicação.

Controlam a execução dos casos de uso e as transações. Os controladores da
interface acionam apenas estas classes; elas usam as classes de domínio
(models) e os DAOs (persistencia).

Subsistema estoque: AplCadastrarMaterial, AplCadastrarProduto,
AplConsultarDashboard e AplControlarMovimentacao.
Subsistema acesso: AplControlarAcesso e AplGerenciarFuncionarios.
"""

from aplicacao.apl_cadastrar_material import AplCadastrarMaterial
from aplicacao.apl_cadastrar_produto import AplCadastrarProduto
from aplicacao.apl_consultar_dashboard import AplConsultarDashboard
from aplicacao.apl_controlar_acesso import AplControlarAcesso
from aplicacao.apl_controlar_movimentacao import AplControlarMovimentacao
from aplicacao.apl_gerenciar_funcionarios import AplGerenciarFuncionarios

__all__ = [
    "AplCadastrarMaterial",
    "AplCadastrarProduto",
    "AplConsultarDashboard",
    "AplControlarMovimentacao",
    "AplControlarAcesso",
    "AplGerenciarFuncionarios",
]
