"""CtrlDashboard: painel com indicadores e alertas de estoque (subsistema estoque)."""

from flask import Blueprint, render_template

from aplicacao.apl_consultar_dashboard import AplConsultarDashboard

bp = Blueprint("dashboard", __name__)


@bp.get("/")
@bp.get("/dashboard")
def index():
    return render_template("dashboard/index.html", resumo=AplConsultarDashboard.consultar_dashboard())
