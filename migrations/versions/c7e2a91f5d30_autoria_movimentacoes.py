"""Registra o autor de cada movimentação (RNF04)."""

from alembic import op

revision = "c7e2a91f5d30"
down_revision = "ba3a961ce640"
branch_labels = None
depends_on = None


def upgrade():
    # Movimentações anteriores a esta versão ficam sem autor.
    # ADD COLUMN evita recriar a tabela, que é referenciada por itens_movimentados.
    op.execute(
        "ALTER TABLE movimentacoes ADD COLUMN usuario_id INTEGER "
        "CONSTRAINT fk_movimentacoes_usuario_id_usuarios REFERENCES usuarios (id)"
    )


def downgrade():
    op.execute("ALTER TABLE movimentacoes DROP COLUMN usuario_id")
