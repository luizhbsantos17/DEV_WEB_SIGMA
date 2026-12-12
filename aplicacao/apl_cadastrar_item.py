from datetime import date

from sqlalchemy.exc import IntegrityError

from aplicacao.apl_controlar_movimentacao import AplControlarMovimentacao
from models.item_estoque import OperacaoEstoqueInvalida
from models.movimentacao import TipoMovimentacao
from persistencia import transacao


class AplCadastrarItem:
    """Cadastro comum a materiais e produtos: criar, consultar, atualizar e retirar.

    As subclasses informam a classe de domínio (modelo) e o DAO correspondente.
    Cada operação roda em uma única transação (RNF06).
    """

    modelo = None
    dao = None

    @classmethod
    def listar(cls, busca="", inativos=False, pagina=1, por_pagina=20):
        return cls.dao.listar(busca, inativos, pagina, por_pagina)

    @classmethod
    def obter(cls, item_id):
        return cls.dao.obter_por_id(item_id)

    @classmethod
    def salvar(cls, dados, item=None, autor=None):
        """Cadastra um item novo ou atualiza o item informado. Retorna (item, erros)."""
        if item is None:
            return cls._criar(dados, autor)
        erros = cls._atualizar(item, dados)
        return (None if erros else item), erros

    @classmethod
    def _criar(cls, dados, autor):
        """Cadastra o item. A quantidade inicial vira uma ENTRADA no histórico (RN04)."""
        valores, erros = cls.modelo.validar(dados, novo=True)
        if erros:
            return None, erros

        item = cls.modelo()
        item.preencher(valores)
        cls.dao.salvar(item)

        quantidade_inicial = valores.get("quantidade_inicial")
        try:
            if quantidade_inicial:
                AplControlarMovimentacao.lancar(
                    TipoMovimentacao.ENTRADA,
                    valores["data_compra"] or date.today(),
                    "Saldo inicial do cadastro",
                    [(item, quantidade_inicial)],
                    autor,
                )
            transacao.confirmar()
        except OperacaoEstoqueInvalida as erro:
            transacao.desfazer()
            return None, {"quantidade_inicial": str(erro)}
        return item, {}

    @classmethod
    def _atualizar(cls, item, dados):
        valores, erros = cls.modelo.validar(dados)
        if erros:
            return erros
        item.preencher(valores)
        transacao.confirmar()
        return {}

    @classmethod
    def excluir(cls, item):
        """RN06: item com movimentações é inativado; sem movimentações, é excluído."""
        if cls.dao.possui_movimentacoes(item):
            item.inativar()
            transacao.confirmar()
            return "inativado"
        cls.dao.excluir(item)
        try:
            transacao.confirmar()
        except IntegrityError:
            # Uma movimentação foi registrada entre a verificação e a exclusão.
            transacao.desfazer()
            if not cls.dao.possui_movimentacoes(item):
                raise
            item.inativar()
            transacao.confirmar()
            return "inativado"
        return "excluido"

    @classmethod
    def reativar(cls, item):
        item.reativar()
        transacao.confirmar()
