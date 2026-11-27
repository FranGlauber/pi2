from flask import request, render_template, redirect, url_for, flash

from app import app
from auth import cargo_required
from models.conexao import Session
from models.paciente_model import Paciente
from models.exame_model import Exames


@app.route("/registrar_exames")
@cargo_required("analista", "administrador")
def registrar_exames():
    with Session() as db:
        pacientes = db.query(Paciente).order_by(Paciente.nome).all()
        return render_template("registrar_exames.html", pacientes=pacientes)