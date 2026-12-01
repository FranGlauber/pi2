from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import or_
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import joinedload

from app import app
from auth import cargo_required
from models.conexao import Session
from models.paciente_model import Paciente
from models.tipo_coleta_model import TipoColeta
from models.coleta_model import Coleta

CARGOS_PERMITIDOS = ("tecnico", "administrador")


# LISTAR + FORMULÁRIO
# /coletas?busca=maria        -> filtra a lista pelo nome ou CPF do paciente
# /coletas?editar=3           -> mostra o formulário preenchido com a coleta 3
@app.route("/coletas")
@cargo_required(*CARGOS_PERMITIDOS)
def listar_coletas():
    busca = request.args.get("busca", "").strip()
    editar_id = request.args.get("editar", type=int)

    with Session() as db:
        # joinedload traz paciente e tipo de coleta na mesma consulta
        consulta = db.query(Coleta).options(
            joinedload(Coleta.paciente), joinedload(Coleta.tipo_coleta)
        )

        if busca:
            consulta = consulta.join(Coleta.paciente).filter(
                or_(Paciente.nome.ilike(f"%{busca}%"), Paciente.cpf.ilike(f"%{busca}%"))
            )

        coletas = consulta.order_by(Coleta.data_criacao.desc(), Coleta.id.desc()).all()

        pacientes = db.query(Paciente).order_by(Paciente.nome).all()
        tipos = db.query(TipoColeta).order_by(TipoColeta.nome).all()
        coleta_edit = db.get(Coleta, editar_id) if editar_id else None

        return render_template(
            "coletas.html",
            coletas=coletas,
            pacientes=pacientes,
            tipos=tipos,
            coleta_edit=coleta_edit,
            busca=busca,
        )


# CRIAR
@app.route("/coleta/create", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def criar_coleta():
    paciente_id = request.form.get("paciente_id", type=int)
    tipo_coleta_id = request.form.get("tipo_coleta_id", type=int)

    if not paciente_id or not tipo_coleta_id:
        flash("Selecione o paciente e o tipo de coleta.")
        return redirect(url_for("listar_coletas"))

    with Session() as db:
        paciente = db.get(Paciente, paciente_id)
        tipo = db.get(TipoColeta, tipo_coleta_id)

        if not paciente or not tipo:
            flash("Paciente ou tipo de coleta não encontrado.")
            return redirect(url_for("listar_coletas"))

        nome_paciente = paciente.nome
        db.add(Coleta(paciente_id=paciente.id, tipo_coleta_id=tipo.id))
        db.commit()

    flash(f"Coleta registrada para {nome_paciente}.")
    return redirect(url_for("listar_coletas"))


# EDITAR (recebe o formulário preenchido e salva)
@app.route("/coleta/editar/<int:id>", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def editar_coleta(id):
    paciente_id = request.form.get("paciente_id", type=int)
    tipo_coleta_id = request.form.get("tipo_coleta_id", type=int)

    if not paciente_id or not tipo_coleta_id:
        flash("Selecione o paciente e o tipo de coleta.")
        return redirect(url_for("listar_coletas", editar=id))

    with Session() as db:
        coleta = db.get(Coleta, id)
        if not coleta:
            flash("Coleta não encontrada.")
            return redirect(url_for("listar_coletas"))

        if not db.get(Paciente, paciente_id) or not db.get(TipoColeta, tipo_coleta_id):
            flash("Paciente ou tipo de coleta não encontrado.")
            return redirect(url_for("listar_coletas", editar=id))

        # A data de criação do registro não muda
        coleta.paciente_id = paciente_id
        coleta.tipo_coleta_id = tipo_coleta_id
        db.commit()

    flash("Coleta atualizada.")
    return redirect(url_for("listar_coletas"))


# DELETAR (somente POST)
@app.route("/coleta/deletar/<int:id>", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def deletar_coleta(id):
    with Session() as db:
        coleta = db.get(Coleta, id)
        if coleta:
            try:
                db.delete(coleta)
                db.commit()
                flash("Coleta excluída.")
            except IntegrityError:
                # Acontece se outra tabela passar a depender desta coleta
                db.rollback()
                flash("Não é possível excluir: esta coleta já está em uso.")

    return redirect(url_for("listar_coletas"))