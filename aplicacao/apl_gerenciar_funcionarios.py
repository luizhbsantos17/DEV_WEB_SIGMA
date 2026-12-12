from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm.exc import StaleDataError

from aplicacao.erros import ContaAlterada, DadosInvalidos, LoginEmUso
from models.usuario import PerfilUsuario, Usuario, erro_login, erro_senha, normalizar_login
from persistencia import transacao
from persistencia.usuario_dao import UsuarioDAO

CONTA_ALTERADA = "A conta foi alterada em outra sessão. Tente novamente."


class AplGerenciarFuncionarios:
    """UC08 – Gerenciar Funcionários (RNF04): contas mantidas pelo Administrador."""

    @staticmethod
    def listar():
        return UsuarioDAO.listar_funcionarios()

    @staticmethod
    def obter(usuario_id):
        """Conta de funcionário; contas de administrador não são gerenciadas aqui."""
        funcionario = UsuarioDAO.obter_por_id(usuario_id)
        if funcionario is None or funcionario.administrador:
            return None
        return funcionario

    @staticmethod
    def cadastrar(login, senha_temporaria):
        login = normalizar_login(login)
        erro = erro_login(login) or erro_senha(senha_temporaria)
        if erro:
            raise DadosInvalidos(erro)
        funcionario = Usuario(login=login, perfil=PerfilUsuario.FUNCIONARIO.value)
        funcionario.alterar_senha(senha_temporaria, temporaria=True)
        try:
            UsuarioDAO.salvar(funcionario)
            transacao.confirmar()
        except IntegrityError as erro_banco:
            transacao.desfazer()
            raise LoginEmUso("Já existe uma conta com esse login.") from erro_banco
        return funcionario

    @staticmethod
    def ativar(funcionario):
        funcionario.ativar()
        AplGerenciarFuncionarios._confirmar()

    @staticmethod
    def inativar(funcionario):
        """A inativação encerra as sessões e preserva a autoria dos registros."""
        funcionario.inativar()
        AplGerenciarFuncionarios._confirmar()

    @staticmethod
    def redefinir_senha(funcionario, senha_temporaria):
        erro = erro_senha(senha_temporaria)
        if erro:
            raise DadosInvalidos(erro)
        funcionario.alterar_senha(senha_temporaria, temporaria=True)
        AplGerenciarFuncionarios._confirmar()

    @staticmethod
    def _confirmar():
        try:
            transacao.confirmar()
        except StaleDataError as erro_banco:
            transacao.desfazer()
            raise ContaAlterada(CONTA_ALTERADA) from erro_banco
