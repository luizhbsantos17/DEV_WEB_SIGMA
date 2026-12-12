from datetime import datetime
from enum import Enum

from sqlalchemy import CheckConstraint, event

from persistencia.db import db


class TipoMovimentacao(str, Enum):
    ENTRADA = "ENTRADA"
    SAIDA = "SAIDA"

    @property
    def rotulo(self):
        return {"ENTRADA": "Entrada", "SAIDA": "Saída"}[self.value]


class Movimentacao(db.Model):
    """Entrada ou saída de estoque. Registro definitivo (RN03)."""

    __tablename__ = "movimentacoes"
    __table_args__ = (
        CheckConstraint("tipo IN ('ENTRADA', 'SAIDA')", name="ck_movimentacao_tipo"),
    )

    id = db.Column(db.Integer, primary_key=True)
    tipo = db.Column(db.String(10), nullable=False)
    data = db.Column(db.Date, nullable=False)
    observacao = db.Column(db.String(255))
    criado_em = db.Column(db.DateTime, nullable=False, default=datetime.now)
    # Autor do registro (RNF04). Vazio apenas em movimentações anteriores à autoria.
    usuario_id = db.Column(
        db.Integer, db.ForeignKey("usuarios.id", name="fk_movimentacoes_usuario_id_usuarios")
    )

    itens = db.relationship(
        "ItemMovimentado", back_populates="movimentacao", order_by="ItemMovimentado.id"
    )
    autor = db.relationship("Usuario")

    TIPOS = {tipo.value: tipo.rotulo for tipo in TipoMovimentacao}

    @property
    def tipo_rotulo(self):
        return self.TIPOS.get(self.tipo, self.tipo)

    def adicionar_item(self, item, quantidade):
        self.itens.append(ItemMovimentado(item_id=item.id, quantidade=quantidade))


class ItemMovimentado(db.Model):
    """Linha da movimentação: qual item e quanto (como a linha de uma nota fiscal)."""

    __tablename__ = "itens_movimentados"
    __table_args__ = (
        CheckConstraint(
            "quantidade > 0", name="ck_item_movimentado_quantidade_positiva"
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    movimentacao_id = db.Column(
        db.Integer, db.ForeignKey("movimentacoes.id"), nullable=False
    )
    item_id = db.Column(db.Integer, db.ForeignKey("itens_estoque.id"), nullable=False)
    quantidade = db.Column(db.Numeric(12, 3), nullable=False)

    movimentacao = db.relationship("Movimentacao", back_populates="itens")
    item = db.relationship("ItemEstoque")


@event.listens_for(Movimentacao, "before_delete")
@event.listens_for(Movimentacao, "before_update")
@event.listens_for(ItemMovimentado, "before_delete")
@event.listens_for(ItemMovimentado, "before_update")
def bloquear_alteracao(_mapper, _conexao, _alvo):
    """RN03: a trilha de movimentações é definitiva."""
    raise RuntimeError(
        "Movimentações são definitivas e não podem ser alteradas nem apagadas (RN03)."
    )
