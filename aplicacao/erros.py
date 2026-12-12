"""Falhas que as classes de aplicação informam aos controladores."""


class ErroAplicacao(Exception):
    """Base: a mensagem já está em linguagem do usuário."""


class DadosInvalidos(ErroAplicacao):
    pass


class LoginEmUso(ErroAplicacao):
    pass


class ContaAlterada(ErroAplicacao):
    """A conta mudou em outra sessão enquanto a operação acontecia."""
