from datetime import datetime
import re
import os
from flask import Flask, render_template, request, redirect, url_for, session, flash
from sqlalchemy.orm import selectinload
from werkzeug.security import check_password_hash

# Segurança e autenticação
from app import *
from auth import login_required, cargo_required

# MODELS
from models.conexao import Base, Session, engine
from models.administrador_model import *
from models.paciente_model import *
from models.exame_model import *
from models.tipo_coleta_model import *
from models.tipo_exame_model import *
from models.coleta_model import Coleta
from models.resultado_model import ResultadoExame
from models.laudo_model import Laudo

# CONTROLLERS
from controllers.administrador_controller import *
from controllers.paciente_controller import *
from controllers.exame_controller import *
from controllers.coleta_controller import *
from controllers.resultado_controller import *
from controllers.laudo_controller import *
from controllers.tipo_exame_controller import *


# Mapeia cada cargo para a rota do seu dashboard.
# Ajuste as chaves para ficarem IGUAIS ao que está salvo na coluna cargo.
DASHBOARD_POR_CARGO = {
    "administrador": "administracao",
    "recepcionista": "recepcao",
    "tecnico": "tecnico",
    "analista": "analista",
}


def normalizar_cargo(cargo):
    """Evita erro por maiúscula/minúscula ou espaço sobrando no banco."""
    return (cargo or "").strip().lower()


# ---------------------------------------------------------------
# LOGIN / LOGOUT
# ---------------------------------------------------------------
@app.route("/")
def index():
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login():
    # Quem já está logado vai direto para o seu painel
    if "user_id" in session:
        return redirect(url_for("dashboard"))

    if request.method == "GET":
        return render_template("login.html")

    email = request.form.get("email", "").strip()
    senha = request.form.get("senha", "")

    if not email or not senha:
        return render_template("login.html", error="Preencha email e senha.")

    with Session() as db:
        user = db.query(Funcionarios).filter(Funcionarios.email == email).first()

        # 1) usuário existe  2) senha confere com o hash
        if not user or not check_password_hash(user.senha, senha):
            return render_template("login.html", error="Email ou senha incorretos.")

        # 3) cargo precisa ser um dos cargos conhecidos
        cargo = normalizar_cargo(user.cargo)
        if cargo not in DASHBOARD_POR_CARGO:
            return render_template(
                "login.html",
                error="Seu cargo não tem acesso ao sistema. Fale com o administrador."
            )

        session.clear()
        session["user_id"] = user.id
        session["user_name"] = user.nome
        session["cargo"] = cargo

    return redirect(url_for("dashboard"))


@app.route("/dashboard")
@login_required
def dashboard():
    """Redireciona cada usuário para o painel do seu cargo."""
    destino = DASHBOARD_POR_CARGO.get(session.get("cargo"))
    if not destino:
        session.clear()
        return redirect(url_for("login"))
    return redirect(url_for(destino))


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------------------------------------------------------------
# ADMINISTRADOR
# ---------------------------------------------------------------
@app.route("/administracao")
@cargo_required("administrador")
def administracao():
    return render_template("dashboard_admin.html")

@app.route("/perfil")
@cargo_required("administrador")
def perfil_administrador():
    return render_template("perfil.html")

@app.route("/cadastro_consulta_funcionarios")
def cadastro_funcionarios():
    return render_template("cadastro_consulta_funcionarios.html")

@app.route("/consultar_pacientes")
def consultar_paciente():
    return render_template("consulta_pacientes.html")

@app.route("/relatorios")
def relatorios():
    return render_template("relatorios.html")

@app.route("/perfil_admin")
def perfil_admin():
    return render_template("perfil_admin.html")

# ---------------------------------------------------------------
# RECEPÇÃO
# ---------------------------------------------------------------
@app.route("/recepcao")
@cargo_required("recepcionista", "administrador")
def recepcao():
    with Session() as db:
        pacientes = db.query(Paciente).order_by(Paciente.nome).all()
        return render_template("dashboard_recepcao.html", pacientes=pacientes)


@app.route("/pacientes")
@cargo_required("recepcionista", "administrador")
def pacientes():
    return render_template("pacientes.html")


# ---------------------------------------------------------------
# TÉCNICO
# ---------------------------------------------------------------
@app.route("/tecnico")
@cargo_required("tecnico", "administrador")
def tecnico():
    return render_template("dashboard_tecnico.html")


@app.route("/registrar_coletas")
@cargo_required("tecnico", "administrador")
def registrar_coletas():
    return render_template("registrar_coletas.html")


@app.route("/coletas_realizadas")
@cargo_required("tecnico", "administrador")
def coletas_realizadas():
    return render_template("coletas_realizadas.html")

@app.route("/perfil_tecnico")
@cargo_required("tecnico", "administrador")
def perfil_tecnico():
    return render_template("perfil_tecnico.html")


# ---------------------------------------------------------------
# ANALISTA
# ---------------------------------------------------------------
@app.route("/analista")
@cargo_required("analista", "administrador")
def analista():
    return render_template("dashboard_analista.html")


@app.route("/coletas_recebidas")
@cargo_required("analista", "administrador")
def coletas_recebidas():
    return render_template("coletas_recebidas.html")


@app.route("/registro_resultados")
@cargo_required("analista", "administrador")
def registro_resultados():
    return render_template("registro_resultados.html")


@app.route("/emissao_laudos")
@cargo_required("analista", "administrador")
def emissao_laudos():
    return render_template("emissao_laudos.html")


@app.route("/historico_exames")
@cargo_required("analista", "administrador")
def historico_exames():
    try:
        with Session() as db:
            exames = (
                db.query(Exames)
                .options(
                    joinedload(Exames.paciente),
                    joinedload(Exames.tipo),
                    selectinload(Exames.coletas),
                )
                .order_by(Exames.data_solicitacao.desc(), Exames.id.desc())
                .all()
            )

            historico = []

            for exame in exames:
                paciente = exame.paciente
                tipo = exame.tipo

                coletas = sorted(
                    exame.coletas,
                    key=lambda item: (item.data_coleta or datetime.min, item.id),
                    reverse=True,
                )
                coleta = coletas[0] if coletas else None

                resultado = (
                    db.query(ResultadoExame)
                    .filter(ResultadoExame.exame_id == exame.id)
                    .first()
                )

                laudo = None
                if resultado:
                    laudo = (
                        db.query(Laudo)
                        .filter(Laudo.resultado_id == resultado.id)
                        .first()
                    )

                status_exame = (exame.status or "").lower()

                if status_exame in ("cancelado", "cancelada"):
                    status = "cancelado"
                    status_texto = "Cancelado"
                elif resultado and resultado.status == "liberado":
                    status = "liberado"
                    status_texto = "Liberado"
                elif resultado or status_exame == "em_andamento":
                    status = "analise"
                    status_texto = "Em an?lise"
                else:
                    status = "aguardando"
                    status_texto = "Aguardando"

                data_coleta = coleta.data_coleta if coleta else None
                data_resultado = None
                if resultado:
                    data_resultado = resultado.atualizado_em or resultado.criado_em

                nome = paciente.nome if paciente else "Paciente n?o identificado"
                partes_nome = nome.split()
                iniciais = (
                    (partes_nome[0][0] + partes_nome[-1][0]).upper()
                    if len(partes_nome) > 1
                    else nome[:2].upper()
                )

                historico.append({
                    "exame_id": exame.id,
                    "coleta_id": coleta.id if coleta else "",
                    "paciente": nome,
                    "cpf": paciente.cpf if paciente else "",
                    "iniciais": iniciais,
                    "exame": tipo.nome if tipo else "Exame n?o identificado",
                    "material": coleta.material if coleta and coleta.material else "N?o informado",
                    "data_coleta": data_coleta.strftime("%d/%m/%Y") if data_coleta else "-",
                    "hora_coleta": data_coleta.strftime("%H:%M") if data_coleta else "",
                    "data_resultado": data_resultado.strftime("%d/%m/%Y") if data_resultado else "-",
                    "hora_resultado": data_resultado.strftime("%H:%M") if data_resultado else "",
                    "status": status,
                    "status_texto": status_texto,
                    "laudo_status": laudo.status if laudo else "",
                })

            tipos_exame = sorted({
                item["exame"] for item in historico
                if item["exame"] != "Exame n?o identificado"
            })

            hoje = datetime.now()
            meses = [
                "janeiro", "fevereiro", "mar?o", "abril", "maio", "junho",
                "julho", "agosto", "setembro", "outubro", "novembro", "dezembro"
            ]
            dias = [
                "segunda-feira", "ter?a-feira", "quarta-feira", "quinta-feira",
                "sexta-feira", "s?bado", "domingo"
            ]
            data_extenso = f"{hoje.day} de {meses[hoje.month - 1]} de {hoje.year}"
            dia_semana = dias[hoje.weekday()]

            return render_template(
                "historico_exames.html",
                historico=historico,
                data_extenso=data_extenso,
                dia_semana=dia_semana,
                total_exames=len(historico),
                total_analise=sum(1 for item in historico if item["status"] == "analise"),
                total_liberados=sum(1 for item in historico if item["status"] == "liberado"),
                total_aguardando=sum(1 for item in historico if item["status"] == "aguardando"),
                total_cancelados=sum(1 for item in historico if item["status"] == "cancelado"),
                total_laudos=sum(1 for item in historico if item["laudo_status"] in ("emitido", "validado")),
                tipos_exame=tipos_exame,
            )

    except Exception:
        app.logger.exception("Erro ao carregar o hist?rico de exames.")
        flash("N?o foi poss?vel carregar o hist?rico de exames.", "erro")
        return render_template(
            "historico_exames.html",
            historico=[],
            total_exames=0,
            total_analise=0,
            total_liberados=0,
            total_aguardando=0,
            total_cancelados=0,
            total_laudos=0,
            tipos_exame=[],
        )
@app.route("/perfil_analista")
@cargo_required("analista", "administrador")
def perfil_analista():
    return render_template("perfil_analista.html")


# ---------------------------------------------------------------
# COMUM A TODOS OS LOGADOS
# ---------------------------------------------------------------
@app.route("/perfil")
@login_required
def perfil():
    return render_template("perfil.html")


if __name__ == "__main__":
    app.run(debug=os.getenv("FLASK_DEBUG", "false").lower() in ("1", "true", "yes"))
