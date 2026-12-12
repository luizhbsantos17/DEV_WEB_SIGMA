"""Controle de transação usado pelas classes de aplicação (CGT)."""

from sqlalchemy.exc import OperationalError

from persistencia.db import db


def confirmar():
    db.session.commit()


def desfazer():
    db.session.rollback()


def banco_ocupado(erro):
    """Indica se a falha veio do SQLite bloqueado por outra transação."""
    if not isinstance(erro, OperationalError):
        return False
    nome = getattr(erro.orig, "sqlite_errorname", "")
    return nome.startswith(("SQLITE_BUSY", "SQLITE_LOCKED")) or (
        str(erro.orig).lower() in ("database is locked", "database table is locked")
    )
