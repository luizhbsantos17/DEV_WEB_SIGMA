from persistencia.item_estoque_dao import ItemEstoqueDAO, MaterialDAO, ProdutoDAO


class AplConsultarDashboard:
    """UC02 – Consultar Dashboard: saldo, indicadores e alertas (RF04, RF07)."""

    @staticmethod
    def consultar_dashboard():
        """Não soma quantidades de itens com unidades de medida diferentes."""
        em_alerta = ItemEstoqueDAO.listar_em_alerta()
        return {
            "total_materiais": MaterialDAO.contar_ativos(),
            "total_produtos": ProdutoDAO.contar_ativos(),
            "alertas_baixo": [item for item in em_alerta if item.em_alerta],
            "alertas_medio": [item for item in em_alerta if item.abaixo_do_medio],
            "alertas_maximo": [item for item in em_alerta if item.acima_do_maximo],
        }
