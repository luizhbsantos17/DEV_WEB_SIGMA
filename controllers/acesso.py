"""CtrlAcesso: login, configuração inicial, saída e troca de senha (subsistema acesso)."""

from urllib.parse import urlsplit

import click
from flask import (
    Blueprint, abort, current_app, flash, g, redirect, render_template, request, session, url_for,
)
from flask.cli import with_appcontext

from aplicacao.apl_controlar_acesso import AplControlarAcesso
from aplicacao.erros import ContaAlterada, DadosInvalidos, LoginEmUso
from models.usuario import erro_login, normalizar_login

bp = Blueprint("auth", __name__)
LOGIN_INICIAL = "admin"


def verificar_acesso():
    """Executado antes de toda requisição: confere a sessão (RNF04)."""
    endpoint = request.endpoint
    if endpoint in (None, "static"):
        return

    usuario_id = session.get("usuario_id")
    usuario = AplControlarAcesso.obter_usuario_da_sessao(usuario_id, session.get("versao_sessao"))
    if usuario:
        g.usuario = usuario
    else:
        if usuario_id:
            session.clear()
        if endpoint not in ("auth.login", "auth.configuracao_inicial"):
            return redirect(url_for("auth.login"))
        return

    if endpoint == "auth.sair":
        return
    if usuario.troca_obrigatoria and endpoint != "auth.trocar_senha":
        return redirect(url_for("auth.trocar_senha"))


def iniciar_sessao(usuario):
    session.clear()
    session.permanent = True
    session["usuario_id"] = usuario.id
    session["versao_sessao"] = usuario.versao_sessao


def configuracao_local():
    if current_app.config["SESSION_COOKIE_SECURE"]:
        return False
    if request.remote_addr not in ("127.0.0.1", "::1"):
        return False
    if any(
        nome == "Forwarded" or nome == "X-Real-Ip" or nome.startswith("X-Forwarded-")
        for nome in request.headers.keys()
    ):
        return False
    return urlsplit(request.host_url).hostname in ("localhost", "127.0.0.1", "::1")


@bp.route("/configuracao-inicial", methods=["GET", "POST"])
def configuracao_inicial():
    if not configuracao_local():
        abort(403)
    if AplControlarAcesso.administrador_existe():
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        try:
            usuario = AplControlarAcesso.criar_primeiro_administrador(
                LOGIN_INICIAL, request.form.get("senha", ""), request.form.get("confirmacao"),
            )
        except DadosInvalidos as erro:
            flash(str(erro), "danger")
            return render_template("auth/configuracao.html", login=LOGIN_INICIAL), 400
        except LoginEmUso as erro:
            flash(str(erro), "danger")
            return render_template("auth/configuracao.html", login=LOGIN_INICIAL), 409
        if usuario is None:
            return redirect(url_for("auth.login"))

        iniciar_sessao(usuario)
        flash("Conta de administrador criada.", "success")
        return redirect(url_for("dashboard.index"))

    return render_template("auth/configuracao.html", login=LOGIN_INICIAL)


@bp.route("/login", methods=["GET", "POST"])
def login():
    if g.get("usuario"):
        return redirect(url_for("dashboard.index"))
    if configuracao_local() and not AplControlarAcesso.administrador_existe():
        return redirect(url_for("auth.configuracao_inicial"))
    nome = ""
    if request.method == "POST":
        nome = normalizar_login(request.form.get("login"))
        usuario = AplControlarAcesso.autenticar(nome, request.form.get("senha", ""))
        if usuario:
            iniciar_sessao(usuario)
            destino = "auth.trocar_senha" if usuario.troca_obrigatoria else "dashboard.index"
            return redirect(url_for(destino))
        flash("Login ou senha inválidos.", "danger")
        return render_template("auth/login.html", login=nome), 401
    return render_template("auth/login.html", login=nome)


@bp.post("/sair")
def sair():
    session.clear()
    return redirect(url_for("auth.login"))


@bp.route("/conta/senha", methods=["GET", "POST"])
def trocar_senha():
    usuario = g.usuario
    if request.method == "POST":
        try:
            AplControlarAcesso.trocar_senha(
                usuario,
                request.form.get("senha_atual", ""),
                request.form.get("senha", ""),
                request.form.get("confirmacao"),
            )
        except DadosInvalidos as erro:
            flash(str(erro), "danger")
        except ContaAlterada as erro:
            session.clear()
            flash(str(erro), "warning")
            return redirect(url_for("auth.login"))
        else:
            iniciar_sessao(usuario)
            flash("Senha alterada.", "success")
            return redirect(url_for("dashboard.index"))
    return render_template("auth/senha.html")


@click.command("criar-admin")
@click.argument("login")
@with_appcontext
def criar_admin(login):
    """Cria a primeira conta de administrador."""
    login = normalizar_login(login)
    erro = erro_login(login)
    if erro:
        raise click.ClickException(erro)
    if AplControlarAcesso.administrador_existe():
        raise click.ClickException("Já existe uma conta de administrador.")
    senha = click.prompt("Senha", hide_input=True, confirmation_prompt=True)
    try:
        usuario = AplControlarAcesso.criar_primeiro_administrador(login, senha)
    except DadosInvalidos as erro_dados:
        raise click.ClickException(str(erro_dados)) from erro_dados
    except LoginEmUso as erro_banco:
        raise click.ClickException("Já existe uma conta com esse login.") from erro_banco
    if usuario is None:
        raise click.ClickException("Já existe uma conta de administrador.")
    click.echo(f"Administrador {login} criado.")
