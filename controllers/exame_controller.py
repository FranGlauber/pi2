from flask import request, render_template, redirect, url_for, flash

from app import app
from auth import cargo_required
from models.conexao import Session
from models.paciente_model import Paciente
from models.exame_model import Exames

from sqlalchemy import func

@app.route("/registrar_exames")
@cargo_required("analista", "administrador")
def registrar_exames():
    with Session() as db:
        pacientes = db.query(Paciente).order_by(Paciente.nome).all()
        return render_template("registrar_exames.html", pacientes=pacientes)
    

@app.route("/exame/create", methods=["POST"])
@cargo_required("administrador", "analista")
def criar_exame():
    nome_paciente = request.form.get("nomePaciente", "").strip()

    with Session() as db:
        paciente = (
            db.query(Paciente)
            .filter(func.lower(Paciente.nome) == nome_paciente.lower())
            .first()
        )
        if not paciente:
            flash("Paciente não encontrado. Cadastre o paciente primeiro.")
            return redirect(url_for("registrar_exames"))

        exame = Exames(
            nome=request.form.get("nome", "").strip(),
            descricao=request.form.get("descricao", "").strip(),
            material=request.form.get("material"),
            prazo=request.form.get("prazo", type=int),
            prazo_unidade=request.form.get("prazoUnidade"),
            status=request.form.get("statusExame"),
            paciente_id=paciente.id,
        )
        db.add(exame)
        db.commit()

    flash("Exame cadastrado com sucesso.")
    return redirect(url_for("registrar_exames"))