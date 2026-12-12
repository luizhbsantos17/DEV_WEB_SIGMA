from uuid import uuid4

from sqlalchemy import literal, select

from models.usuario import PerfilUsuario, Usuario
from persistencia.dao_base import DAOBase
from persistencia.db import db


class UsuarioDAO(DAOBase):
    modelo = Usuario

    @classmethod
    def obter_por_login(cls, login):
        return Usuario.query.filter_by(login=login).one_or_none()

    @classmethod
    def administrador_existe(cls):
        consulta = (
            select(Usuario.id).where(Usuario.perfil == PerfilUsuario.ADMINISTRADOR.value).limit(1)
        )
        return db.session.scalar(consulta) is not None

    @classmethod
    def obter_administrador(cls):
        return Usuario.query.filter_by(
            perfil=PerfilUsuario.ADMINISTRADOR.value, ativo=True
        ).order_by(Usuario.id).first()

    @classmethod
    def listar_funcionarios(cls):
        return (
            Usuario.query.filter_by(perfil=PerfilUsuario.FUNCIONARIO.value)
            .order_by(Usuario.login)
            .all()
        )

    @classmethod
    def inserir_primeiro_administrador(cls, login, senha_hash):
        """Insere o administrador só se ainda não houver nenhum. Retorna se inseriu."""
        tabela = Usuario.__table__
        administrador = (
            select(tabela.c.id).where(tabela.c.perfil == PerfilUsuario.ADMINISTRADOR.value).exists()
        )
        # A verificação faz parte do INSERT para serializar a criação no SQLite.
        cadastro = select(
            literal(login), literal(senha_hash), literal(PerfilUsuario.ADMINISTRADOR.value),
            literal(True), literal(False), literal(uuid4().hex),
        ).where(~administrador)
        comando = tabela.insert().from_select(
            ["login", "senha_hash", "perfil", "ativo", "troca_obrigatoria", "versao_sessao"],
            cadastro,
        )
        return db.session.execute(comando).rowcount == 1
