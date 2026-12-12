from persistencia.item_estoque_dao import ItemEstoqueDAO, MaterialDAO, ProdutoDAO


class AplConsultarDashboard:
    """UC02 – Consultar Dashboard: saldo, indicadores e alertas (RF04, RF07)."""

    @staticmethod
    def consultar():
        """Não soma quantidades de itens com unidades de medida diferentes."""
        fora_dos_limites = ItemEstoqueDAO.listar_fora_dos_limites()
        return {
            "total_materiais": MaterialDAO.contar_ativos(),
            "total_produtos": ProdutoDAO.contar_ativos(),
            "alertas_baixo": [item for item in fora_dos_limites if item.em_alerta],
            "alertas_medio": [item for item in fora_dos_limites if item.abaixo_do_medio],
            "alertas_maximo": [item for item in fora_dos_limites if item.acima_do_maximo],
        }
