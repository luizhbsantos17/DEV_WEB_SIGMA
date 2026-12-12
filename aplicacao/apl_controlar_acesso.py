from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from aplicacao.erros import ContaAlterada, DadosInvalidos, LoginEmUso
from models.usuario import Usuario, erro_login, erro_senha, normalizar_login
from persistencia import transacao
from persistencia.usuario_dao import UsuarioDAO


class AplControlarAcesso:
    """UC06 – Efetuar Login e UC07 – Trocar Senha (RNF04)."""

    @staticmethod
    def obter_usuario_da_sessao(usuario_id, versao_sessao):
        """Usuário ativo dono da sessão, ou None se a sessão não vale mais."""
        usuario = UsuarioDAO.obter_por_id(usuario_id) if usuario_id else None
        if usuario and usuario.ativo and usuario.versao_sessao == versao_sessao:
            return usuario
        return None

    @staticmethod
    def autenticar(login, senha):
        """Retorna o usuário se login e senha conferem e a conta está ativa."""
        usuario = None
        if not erro_login(login):
            usuario = UsuarioDAO.obter_por_login(login)
        # A senha é sempre conferida, com ou sem usuário, para não revelar logins.
        senha_valida = Usuario.verificar_senha(usuario, senha)
        if usuario and usuario.ativo and senha_valida:
            return usuario
        return None

    @staticmethod
    def administrador_existe():
        return UsuarioDAO.administrador_existe()

    @staticmethod
    def criar_primeiro_administrador(login, senha, confirmacao=None):
        """Cria o primeiro administrador; devolve None se outro já foi criado."""
        login = normalizar_login(login)
        erro = erro_login(login) or erro_senha(senha)
        if not erro and confirmacao is not None and senha != confirmacao:
            erro = "As senhas devem ser iguais."
        if erro:
            raise DadosInvalidos(erro)
        try:
            criado = UsuarioDAO.inserir_primeiro_administrador(login, Usuario.gerar_hash(senha))
            transacao.confirmar()
        except IntegrityError as erro_banco:
            transacao.desfazer()
            raise LoginEmUso(f"O login {login} já está em uso.") from erro_banco
        return UsuarioDAO.obter_por_login(login) if criado else None

    @staticmethod
    def trocar_senha(usuario, atual, nova, confirmacao):
        erro = erro_senha(nova)
        if not Usuario.verificar_senha(usuario, atual):
            erro = "Senha atual inválida."
        elif nova != confirmacao:
            erro = "As novas senhas devem ser iguais."
        elif nova == atual:
            erro = "Escolha uma senha diferente da atual."
        if erro:
            raise DadosInvalidos(erro)

        usuario.alterar_senha(nova)
        try:
            transacao.confirmar()
        except StaleDataError as erro_banco:
            transacao.desfazer()
            raise ContaAlterada("A conta foi alterada. Entre novamente.") from erro_banco
