from models.movimentacao import ItemMovimentado, Movimentacao
from persistencia.dao_base import DAOBase


class MovimentacaoDAO(DAOBase):
    modelo = Movimentacao

    @classmethod
    def consultar_historico(cls, filtros, pagina=1, por_pagina=20):
        """Movimentações da mais recente para a mais antiga, com os filtros informados.

        filtros: item_id, tipo, data_inicio e data_fim, já convertidos (None = sem filtro).
        """
        item_id = filtros.get("item_id")
        tipo = filtros.get("tipo")
        data_inicio = filtros.get("data_inicio")
        data_fim = filtros.get("data_fim")
        consulta = Movimentacao.query
        if item_id is not None:
            consulta = consulta.filter(
                Movimentacao.itens.any(ItemMovimentado.item_id == item_id)
            )
        if tipo is not None:
            consulta = consulta.filter(Movimentacao.tipo == tipo)
        if data_inicio:
            consulta = consulta.filter(Movimentacao.data >= data_inicio)
        if data_fim:
            consulta = consulta.filter(Movimentacao.data <= data_fim)
        return consulta.order_by(
            Movimentacao.data.desc(), Movimentacao.id.desc()
        ).paginate(page=pagina, per_page=por_pagina, error_out=False)
