from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import CheckConstraint

from models.conversores import (
    LIMITE_ESTOQUE,
    decimal_cabe_no_estoque,
    decimal_para_formulario,
    para_data,
    para_decimal,
    texto,
)
from persistencia.db import db

UNIDADES = ["un", "m", "kg", "g", "rolo", "cx", "pç", "par"]


class OperacaoEstoqueInvalida(Exception):
    """Entrada ou saída recusada pelas regras do item de estoque."""


class ItemEstoque(db.Model):
    """Superclasse com os atributos e regras comuns a materiais e produtos."""

    __tablename__ = "itens_estoque"
    __table_args__ = (
        CheckConstraint(
            "quantidade >= 0", name="ck_item_quantidade_nao_negativa"
        ),  # RN01
        CheckConstraint("estoque_minimo >= 0", name="ck_item_minimo_nao_negativo"),
    )

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(20), nullable=False)
    nome = db.Column(db.String(100), nullable=False)
    cor = db.Column(db.String(40))
    unidade_medida = db.Column(db.String(10), nullable=False)
    preco = db.Column(db.Numeric(10, 2))
    data_compra = db.Column(db.Date)
    estoque_minimo = db.Column(db.Numeric(12, 3), nullable=False)
    estoque_medio = db.Column(db.Numeric(12, 3))
    estoque_maximo = db.Column(db.Numeric(12, 3))
    quantidade = db.Column(db.Numeric(12, 3), nullable=False, default=0)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    atualizado_em = db.Column(
        db.DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    __mapper_args__ = {"polymorphic_on": tipo, "polymorphic_identity": "item"}

    NOME_TIPO = "item"
    # Equivalente ao allowedFields do CI4: só estes campos podem vir do formulário.
    # quantidade, ativo, tipo e id NUNCA são preenchidos pelo usuário.
    CAMPOS_PERMITIDOS = [
        "nome",
        "cor",
        "unidade_medida",
        "preco",
        "data_compra",
        "estoque_minimo",
        "estoque_medio",
        "estoque_maximo",
    ]

    def __init__(self, **kwargs):
        kwargs.setdefault("quantidade", Decimal("0"))
        kwargs.setdefault("ativo", True)
        super().__init__(**kwargs)

    # ---------- propriedades ----------
    @property
    def descricao(self):
        return " - ".join(parte for parte in (self.nome, self.cor) if parte)

    @property
    def em_alerta(self):
        """RN05 / D1: alerta quando o saldo atinge (fica menor ou igual a) o mínimo."""
        return self.ativo and self.quantidade <= self.estoque_minimo

    @property
    def abaixo_do_medio(self):
        return (
            self.ativo
            and self.estoque_medio is not None
            and self.estoque_minimo < self.quantidade < self.estoque_medio
        )

    @property
    def acima_do_maximo(self):
        return (
            self.ativo
            and self.estoque_maximo is not None
            and self.quantidade > self.estoque_maximo
        )

    # ---------- regras do item ----------
    def creditar(self, quantidade):
        """Confere se a entrada é aceita e devolve o saldo resultante.

        A gravação do saldo é feita pela Camada de Gerência de Dados, por um
        comando condicionado ao saldo disponível (ItemEstoqueDAO.atualizar_saldo).
        """
        self._conferir_operacao(quantidade)
        novo_saldo = self.quantidade + quantidade
        if novo_saldo > LIMITE_ESTOQUE:
            raise OperacaoEstoqueInvalida(
                f"Item inativo ou saldo fora do limite numérico: {self.descricao}."
            )
        return novo_saldo

    def debitar(self, quantidade):
        """Confere se a saída é aceita (RN01: saldo nunca negativo) e devolve o novo saldo."""
        self._conferir_operacao(quantidade)
        if quantidade > self.quantidade:
            raise OperacaoEstoqueInvalida(f"Saldo insuficiente: {self.descricao}.")
        return self.quantidade - quantidade

    def _conferir_operacao(self, quantidade):
        if not self.ativo:
            raise OperacaoEstoqueInvalida(f"Item inativo: {self.descricao}.")
        if quantidade <= 0:
            raise OperacaoEstoqueInvalida(
                f"Informe uma quantidade maior que zero para {self.descricao}."
            )

    def inativar(self):
        """RN06: item com histórico é inativado para preservar as referências."""
        self.ativo = False

    def reativar(self):
        self.ativo = True

    # ---------- validação ----------
    @classmethod
    def validar(cls, dados, novo=False):
        """Valida o formulário. Retorna (valores convertidos, erros em português)."""
        valores, erros = {}, {}

        nome = texto(dados, "nome")
        if not nome:
            erros["nome"] = f"Informe o nome do {cls.NOME_TIPO}."
        elif not 2 <= len(nome) <= 100:
            erros["nome"] = "O nome deve ter entre 2 e 100 caracteres."
        valores["nome"] = nome

        cor = texto(dados, "cor")
        if len(cor) > 40:
            erros["cor"] = "A cor deve ter no máximo 40 caracteres."
        valores["cor"] = cor or None

        unidade = texto(dados, "unidade_medida")
        if unidade not in UNIDADES:
            erros["unidade_medida"] = "Selecione uma unidade de medida."
        valores["unidade_medida"] = unidade

        valores["estoque_minimo"] = cls._ler_decimal(
            dados,
            "estoque_minimo",
            erros,
            obrigatorio=True,
            vazio="Informe o estoque mínimo.",
            negativo="O estoque mínimo não pode ser negativo.",
            quantidade=True,
        )
        valores["estoque_medio"] = cls._ler_decimal(
            dados, "estoque_medio", erros,
            negativo="O estoque médio não pode ser negativo.", quantidade=True,
        )
        valores["estoque_maximo"] = cls._ler_decimal(
            dados, "estoque_maximo", erros,
            negativo="O estoque máximo não pode ser negativo.", quantidade=True,
        )
        minimo, medio, maximo = (
            valores[campo] if campo not in erros else None
            for campo in ("estoque_minimo", "estoque_medio", "estoque_maximo")
        )
        if minimo is not None and medio is not None and medio < minimo:
            erros["estoque_medio"] = "O estoque médio deve ser igual ou superior ao mínimo."
        if maximo is not None:
            if minimo is not None and maximo < minimo:
                erros["estoque_maximo"] = "O estoque máximo deve ser igual ou superior ao mínimo."
            elif medio is not None and maximo < medio:
                erros["estoque_maximo"] = "O estoque máximo deve ser igual ou superior ao médio."

        valores["preco"] = cls._ler_decimal(
            dados, "preco", erros, negativo="O preço não pode ser negativo."
        )

        try:
            data_compra = para_data(dados.get("data_compra"))
            if data_compra and data_compra > date.today():
                erros["data_compra"] = "A data da compra não pode ser futura."
        except ValueError:
            data_compra = None
            erros["data_compra"] = "Informe uma data válida."
        valores["data_compra"] = data_compra

        if novo:
            valores["quantidade_inicial"] = cls._ler_decimal(
                dados,
                "quantidade_inicial",
                erros,
                negativo="A quantidade inicial não pode ser negativa.",
                quantidade=True,
            )

        return valores, erros

    @staticmethod
    def _ler_decimal(
        dados, campo, erros, obrigatorio=False, vazio="", negativo="", quantidade=False
    ):
        try:
            valor = para_decimal(dados.get(campo))
        except ValueError:
            erros[campo] = "Informe um número válido (ex.: 12,5)."
            return None
        if valor is None and obrigatorio:
            erros[campo] = vazio
        elif valor is not None:
            if valor < 0:
                erros[campo] = negativo
            elif quantidade and not decimal_cabe_no_estoque(valor):
                erros[campo] = "Informe até nove dígitos inteiros e três casas decimais."
        return valor

    def preencher(self, valores):
        for campo in self.CAMPOS_PERMITIDOS:
            if campo in valores:
                setattr(self, campo, valores[campo])

    def para_formulario(self):
        return {
            "nome": self.nome,
            "cor": self.cor or "",
            "unidade_medida": self.unidade_medida,
            "preco": decimal_para_formulario(self.preco),
            "data_compra": self.data_compra.isoformat() if self.data_compra else "",
            "estoque_minimo": decimal_para_formulario(self.estoque_minimo),
            "estoque_medio": decimal_para_formulario(self.estoque_medio),
            "estoque_maximo": decimal_para_formulario(self.estoque_maximo),
        }
