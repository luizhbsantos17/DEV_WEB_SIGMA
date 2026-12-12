"""CtrlMovimentacoes: registro de entradas e saídas e histórico (subsistema estoque)."""

from datetime import date

from flask import (
    Blueprint,
    current_app,
    flash,
    g,
    redirect,
    render_template,
    request,
    url_for,
)

from aplicacao.apl_controlar_movimentacao import AplControlarMovimentacao

bp = Blueprint("movimentacoes", __name__, url_prefix="/movimentacoes")


@bp.get("")
def listar():
    filtros = {
        campo: request.args.get(campo, "")
        for campo in ("item_id", "tipo", "data_inicio", "data_fim")
    }
    pagina = request.args.get("pagina", 1, type=int)
    paginacao = AplControlarMovimentacao.consultar_historico(
        filtros, pagina, current_app.config["ITENS_POR_PAGINA"]
    )
    return render_template(
        "movimentacoes/lista.html",
        paginacao=paginacao,
        filtros=filtros,
        itens=AplControlarMovimentacao.listar_itens(),
    )


def exibir_formulario(valores, linhas, erros):
    itens = AplControlarMovimentacao.listar_itens_ativos()
    return render_template(
        "movimentacoes/nova.html",
        itens=itens,
        itens_por_id={str(item.id): item for item in itens},
        valores=valores,
        linhas=linhas,
        erros=erros,
    )


@bp.get("/nova")
def nova():
    valores = {
        "tipo": request.args.get("tipo", "ENTRADA"),
        "data": date.today().isoformat(),
        "observacao": "",
    }
    linhas = [{"item_id": request.args.get("item_id", ""), "quantidade": ""}]
    return exibir_formulario(valores, linhas, [])


@bp.post("/registrar")
def registrar():
    ids = request.form.getlist("item_id")
    quantidades = request.form.getlist("quantidade")
    if len(ids) != len(quantidades):
        movimentacao, erros = None, ["Informe um item e uma quantidade em cada linha."]
    else:
        movimentacao, erros = AplControlarMovimentacao.registrar(
            tipo=request.form.get("tipo"),
            data_movimentacao=request.form.get("data"),
            linhas=list(zip(ids, quantidades)),
            autor=g.usuario,
            observacao=request.form.get("observacao"),
        )
    if erros:
        linhas = [
            {"item_id": item_id, "quantidade": quantidade}
            for item_id, quantidade in zip(ids, quantidades)
        ] or [{}]
        return exibir_formulario(request.form, linhas, erros)
    flash(f"{movimentacao.tipo_rotulo} registrada com sucesso.", "success")
    return redirect(url_for("movimentacoes.listar"))
