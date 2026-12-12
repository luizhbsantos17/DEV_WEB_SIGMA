"""CtrlFuncionarios: contas dos funcionários, exclusivo do Administrador (subsistema acesso)."""

from flask import Blueprint, abort, flash, g, redirect, render_template, request, url_for

from aplicacao.apl_gerenciar_funcionarios import AplGerenciarFuncionarios
from aplicacao.erros import ContaAlterada, ErroAplicacao

bp = Blueprint("admin", __name__, url_prefix="/admin")


@bp.before_request
def verificar_administrador():
    if not g.usuario.administrador:
        abort(403)


def buscar_funcionario(usuario_id):
    funcionario = AplGerenciarFuncionarios.obter(usuario_id)
    if funcionario is None:
        abort(404)
    return funcionario


@bp.get("/funcionarios")
def funcionarios():
    return render_template(
        "auth/funcionarios.html", funcionarios=AplGerenciarFuncionarios.listar()
    )


@bp.post("/funcionarios")
def criar_funcionario():
    try:
        funcionario = AplGerenciarFuncionarios.cadastrar(
            request.form.get("login"), request.form.get("senha", "")
        )
    except ErroAplicacao as erro:
        flash(str(erro), "danger")
    else:
        flash(f"Conta de {funcionario.login} criada.", "success")
    return redirect(url_for("admin.funcionarios"))


@bp.post("/funcionarios/<int:usuario_id>/status")
def status_funcionario(usuario_id):
    funcionario = buscar_funcionario(usuario_id)
    status = request.form.get("ativo")
    if status not in ("0", "1"):
        abort(400)
    try:
        if status == "1":
            AplGerenciarFuncionarios.ativar(funcionario)
        else:
            AplGerenciarFuncionarios.inativar(funcionario)
    except ErroAplicacao as erro:
        flash(str(erro), "warning")
    else:
        flash("Situação da conta atualizada.", "success")
    return redirect(url_for("admin.funcionarios"))


@bp.post("/funcionarios/<int:usuario_id>/senha")
def senha_funcionario(usuario_id):
    funcionario = buscar_funcionario(usuario_id)
    try:
        AplGerenciarFuncionarios.redefinir_senha(funcionario, request.form.get("senha", ""))
    except ContaAlterada as erro:
        flash(str(erro), "warning")
    except ErroAplicacao as erro:
        flash(str(erro), "danger")
    else:
        flash("Senha temporária definida. As sessões anteriores foram encerradas.", "success")
    return redirect(url_for("admin.funcionarios"))
