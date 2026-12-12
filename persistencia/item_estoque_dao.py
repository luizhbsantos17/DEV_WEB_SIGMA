from sqlalchemy import BigInteger, cast, func, or_

from models.conversores import LIMITE_ESTOQUE
from models.item_estoque import ItemEstoque
from models.material import Material
from models.movimentacao import ItemMovimentado, TipoMovimentacao
from models.produto import Produto
from persistencia.dao_base import DAOBase
from persistencia.db import db


class ItemEstoqueDAO(DAOBase):
    modelo = ItemEstoque

    @classmethod
    def listar_paginado(cls, busca="", inativos=False, pagina=1, por_pagina=20):
        consulta = cls.modelo.query.filter(cls.modelo.ativo.is_(not inativos))
        if busca:
            consulta = consulta.filter(cls.modelo.nome.ilike(f"%{busca}%"))
        return consulta.order_by(cls.modelo.nome).paginate(
            page=pagina, per_page=por_pagina, error_out=False
        )

    @classmethod
    def listar_ativos(cls):
        return (
            cls.modelo.query.filter_by(ativo=True)
            .order_by(cls.modelo.tipo, cls.modelo.nome)
            .all()
        )

    @classmethod
    def listar_todos(cls):
        return cls.modelo.query.order_by(cls.modelo.nome).all()

    @classmethod
    def contar_ativos(cls):
        return cls.modelo.query.filter_by(ativo=True).count()

    @classmethod
    def listar_fora_dos_limites(cls):
        """Itens ativos com saldo no mínimo, abaixo do médio ou acima do máximo."""
        item = cls.modelo
        return (
            item.query.filter(
                item.ativo.is_(True),
                or_(
                    item.quantidade <= item.estoque_minimo,
                    item.quantidade < item.estoque_medio,
                    item.quantidade > item.estoque_maximo,
                ),
            )
            .order_by(item.nome)
            .all()
        )

    @classmethod
    def possui_movimentacoes(cls, item):
        return (
            db.session.query(ItemMovimentado.id).filter_by(item_id=item.id).first()
            is not None
        )

    @classmethod
    def atualizar_saldo(cls, item, quantidade, tipo):
        """Grava o novo saldo com um comando condicionado ao saldo disponível.

        Impede saldo negativo (RN01) mesmo com acessos simultâneos. Retorna
        False quando o item ficou inativo ou o saldo mudou e não comporta a
        operação. Não confirma a transação.
        """
        tabela = ItemEstoque.__table__
        # O SQLite pode representar NUMERIC como ponto flutuante. Compare e
        # some milésimos inteiros para que uma saída no limite use o saldo exato.
        saldo = cast(func.round(tabela.c.quantidade * 1000), BigInteger)
        unidades = int(quantidade * 1000)
        comando = tabela.update().where(
            tabela.c.id == item.id, tabela.c.ativo.is_(True)
        )
        if tipo == TipoMovimentacao.SAIDA:
            comando = comando.where(saldo >= unidades)
            novo_saldo = saldo - unidades
        else:
            novo_saldo = saldo + unidades
            comando = comando.where(novo_saldo <= int(LIMITE_ESTOQUE * 1000))
        resultado = db.session.execute(comando.values(quantidade=novo_saldo / 1000.0))
        # O objeto em memória passa a ler o saldo gravado no banco.
        db.session.expire(item, ["quantidade"])
        return resultado.rowcount == 1


class MaterialDAO(ItemEstoqueDAO):
    modelo = Material


class ProdutoDAO(ItemEstoqueDAO):
    modelo = Produto
