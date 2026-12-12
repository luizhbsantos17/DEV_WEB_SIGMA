from datetime import date

from sqlalchemy.exc import OperationalError

from models.conversores import (
    data_ou_none,
    decimal_cabe_no_estoque,
    para_data,
    para_decimal,
)
from models.item_estoque import OperacaoEstoqueInvalida
from models.movimentacao import Movimentacao, TipoMovimentacao
from persistencia import transacao
from persistencia.item_estoque_dao import ItemEstoqueDAO
from persistencia.movimentacao_dao import MovimentacaoDAO


def _ler_id(valor):
    valor = (valor or "").strip()
    if valor.isascii() and valor.isdigit() and len(valor) <= 19 and int(valor) < 2**63:
        return int(valor)
    return None


class AplControlarMovimentacao:
    """UC04 – Registrar Movimentação (RF02, RF03) e UC05 – Consultar Histórico (RF06)."""

    @classmethod
    def registrar(cls, tipo, data_movimentacao, linhas, autor, observacao=""):
        """Registra uma entrada ou saída com um ou mais itens.

        linhas: pares (item_id, quantidade) como vieram do formulário.
        Tudo ou nada: se alguma linha for inválida ou deixar saldo negativo
        (RN01), nada é gravado (RNF06). Retorna (movimentacao, erros).
        """
        erros = []

        tipo = (tipo or "").strip().upper()
        if tipo not in Movimentacao.TIPOS:
            erros.append("Selecione o tipo da movimentação (entrada ou saída).")

        try:
            data_movimentacao = para_data(data_movimentacao)
            if data_movimentacao is None:
                erros.append("Informe a data da movimentação.")
            elif data_movimentacao > date.today():
                erros.append("A data da movimentação não pode ser futura.")
        except ValueError:
            data_movimentacao = None
            erros.append("Informe uma data válida.")

        observacao = (observacao or "").strip()
        if len(observacao) > 255:
            erros.append("A observação deve ter no máximo 255 caracteres.")

        itens = cls._validar_linhas(linhas, erros)
        if erros:
            return None, erros

        try:
            movimentacao = cls.lancar(
                TipoMovimentacao(tipo), data_movimentacao, observacao, itens, autor
            )
            transacao.confirmar()
        except OperacaoEstoqueInvalida as erro:
            transacao.desfazer()
            return None, [str(erro)]
        except OperationalError as erro:
            transacao.desfazer()
            if transacao.banco_ocupado(erro):
                return None, ["O estoque está sendo atualizado. Tente novamente."]
            raise
        return movimentacao, []

    @staticmethod
    def lancar(tipo, data, observacao, itens, autor):
        """Lança a movimentação e atualiza os saldos sem confirmar a transação.

        Usado por registrar() e pelo cadastro de itens (quantidade inicial).
        Lança OperacaoEstoqueInvalida se alguma linha for recusada.
        """
        movimentacao = Movimentacao(
            tipo=tipo.value, data=data, observacao=observacao or None,
            usuario_id=autor.id if autor else None,
        )
        # Atualiza na ordem dos ids para que transações simultâneas não se travem.
        for item, quantidade in sorted(itens, key=lambda linha: linha[0].id):
            if tipo == TipoMovimentacao.SAIDA:
                item.debitar(quantidade)
                recusa = f"Saldo insuficiente ou item inativo: {item.descricao}."
            else:
                item.creditar(quantidade)
                recusa = f"Item inativo ou saldo fora do limite numérico: {item.descricao}."
            if not ItemEstoqueDAO.atualizar_saldo(item, tipo, quantidade):
                raise OperacaoEstoqueInvalida(recusa)
        for item, quantidade in itens:
            movimentacao.adicionar_item(item, quantidade)
        MovimentacaoDAO.salvar(movimentacao)
        return movimentacao

    @staticmethod
    def _validar_linhas(linhas, erros):
        """Valida cada linha item/quantidade e devolve os pares (item, Decimal)."""
        itens, vistos, preenchidas = [], set(), 0
        for numero, (item_id, quantidade_texto) in enumerate(linhas, start=1):
            item_id = (item_id or "").strip()
            quantidade_texto = (quantidade_texto or "").strip()
            if not item_id and not quantidade_texto:
                continue
            preenchidas += 1

            identificador = _ler_id(item_id)
            item = ItemEstoqueDAO.obter_por_id(identificador) if identificador else None
            if item is None or not item.ativo:
                erros.append(f"Linha {numero}: selecione um item ativo.")
                continue
            if item.id in vistos:
                erros.append(
                    f"Linha {numero}: {item.descricao} já foi informado em outra linha."
                )
                continue
            vistos.add(item.id)

            try:
                quantidade = para_decimal(quantidade_texto)
            except ValueError:
                quantidade = None
            if quantidade is None or quantidade <= 0:
                erros.append(
                    f"Linha {numero}: informe uma quantidade maior que zero para {item.descricao}."
                )
                continue
            if not decimal_cabe_no_estoque(quantidade):
                erros.append(
                    f"Linha {numero}: informe até nove dígitos inteiros e três casas decimais."
                )
                continue

            itens.append((item, quantidade))

        if preenchidas == 0:
            erros.append("Adicione pelo menos um item à movimentação.")
        return itens

    @staticmethod
    def consultar_historico(filtros, pagina=1, por_pagina=20):
        """Filtros de item, tipo e período; valores inválidos são ignorados."""
        tipo = filtros.get("tipo")
        return MovimentacaoDAO.consultar_historico(
            {
                "item_id": _ler_id(filtros.get("item_id")),
                "tipo": tipo if tipo in Movimentacao.TIPOS else None,
                "data_inicio": data_ou_none(filtros.get("data_inicio")),
                "data_fim": data_ou_none(filtros.get("data_fim")),
            },
            pagina,
            por_pagina,
        )

    @staticmethod
    def listar_itens_ativos():
        return ItemEstoqueDAO.listar_ativos()

    @staticmethod
    def listar_itens():
        return ItemEstoqueDAO.listar_todos()
