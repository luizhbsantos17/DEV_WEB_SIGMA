import re
from enum import Enum
from uuid import uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from sqlalchemy import CheckConstraint

from persistencia.db import db

SENHA_MINIMA = 8
SENHA_MAXIMA = 128

_hasher = PasswordHasher()
_hash_ausente = _hasher.hash(uuid4().hex)


class PerfilUsuario(str, Enum):
    ADMINISTRADOR = "admin"
    FUNCIONARIO = "funcionario"


def normalizar_login(login):
    return (login or "").strip().lower()


def erro_login(login):
    if not re.fullmatch(r"[a-z0-9][a-z0-9._-]{2,39}", login):
        return "Use de 3 a 40 caracteres no login: letras, números, ponto, hífen ou sublinhado."


def erro_senha(senha):
    if len(senha) < SENHA_MINIMA:
        return f"Use pelo menos {SENHA_MINIMA} caracteres na senha."
    if len(senha) > SENHA_MAXIMA:
        return f"A senha pode ter até {SENHA_MAXIMA} caracteres."


class Usuario(db.Model):
    """Conta de acesso. A inativação preserva a autoria dos registros."""

    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint("perfil IN ('admin', 'funcionario')", name="ck_usuario_perfil"),
    )

    id = db.Column(db.Integer, primary_key=True)
    login = db.Column(db.String(40), nullable=False, unique=True)
    senha_hash = db.Column(db.String(255), nullable=False)
    perfil = db.Column(db.String(15), nullable=False)
    ativo = db.Column(db.Boolean, nullable=False, default=True)
    troca_obrigatoria = db.Column(db.Boolean, nullable=False, default=False)
    versao_sessao = db.Column(db.String(32), nullable=False)

    __mapper_args__ = {
        "version_id_col": versao_sessao,
        "version_id_generator": lambda _: uuid4().hex,
    }

    @property
    def administrador(self):
        return self.perfil == PerfilUsuario.ADMINISTRADOR.value

    @staticmethod
    def gerar_hash(senha):
        return _hasher.hash(senha)

    def alterar_senha(self, nova_senha, temporaria=False):
        self.senha_hash = self.gerar_hash(nova_senha)
        self.troca_obrigatoria = temporaria

    def ativar(self):
        self.ativo = True

    def inativar(self):
        """A conta deixa de entrar no sistema, mas continua como autora dos registros."""
        self.ativo = False

    @staticmethod
    def verificar_senha(usuario, senha):
        if not senha or len(senha) > SENHA_MAXIMA:
            return False
        senha_hash = usuario.senha_hash if usuario else _hash_ausente
        try:
            return _hasher.verify(senha_hash, senha)
        except VerifyMismatchError:
            return False
