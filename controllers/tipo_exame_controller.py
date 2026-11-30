from flask import request, render_template, redirect, url_for, flash
from sqlalchemy.exc import IntegrityError

from app import app
from auth import cargo_required
from models.conexao import Session
from models.tipo_exame_model import TipoExame

# Opções do select "Material biológico" (usadas nos templates)
MATERIAIS = ["Sangue", "Soro", "Plasma", "Urina", "Fezes", "Saliva", "Swab/Secreção", "Outro"]


# LISTAR
@app.route("/cadastro_exames")
@cargo_required("administrador", "analista")
def cadastro_exames():
    with Session() as db:
        tipos = db.query(TipoExame).order_by(TipoExame.nome).all()
        return render_template("cadastro_exames.html", tipos=tipos, materiais=MATERIAIS)


# CRIAR
@app.route("/tipo_exame/create", methods=["POST"])
@cargo_required("administrador", "analista")
def criar_tipo_exame():
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    material = request.form.get("material", "")
    prazo = request.form.get("prazo", type=int)

    if not nome or not descricao or not material or not prazo:
        flash("Preencha todos os campos.")
        return redirect(url_for("cadastro_exames"))

    with Session() as db:
        try:
            db.add(TipoExame(nome=nome, descricao=descricao, material=material, prazo=prazo))
            db.commit()
            flash("Tipo de exame cadastrado com sucesso.")
        except IntegrityError:
            db.rollback()
            flash("Já existe um tipo de exame com esse nome.")

    return redirect(url_for("cadastro_exames"))


# EDITAR (GET mostra o formulário, POST salva)
@app.route("/tipo_exame/editar/<int:id>", methods=["GET", "POST"])
@cargo_required("administrador", "analista")
def editar_tipo_exame(id):
    with Session() as db:
        tipo = db.get(TipoExame, id)
        if not tipo:
            flash("Tipo de exame não encontrado.")
            return redirect(url_for("cadastro_exames"))

        if request.method == "POST":
            tipo.nome = request.form.get("nome", "").strip()
            tipo.descricao = request.form.get("descricao", "").strip()
            tipo.material = request.form.get("material", "")
            tipo.prazo = request.form.get("prazo", type=int)

            try:
                db.commit()
                flash("Tipo de exame atualizado.")
                return redirect(url_for("cadastro_exames"))
            except IntegrityError:
                db.rollback()
                flash("Não foi possível salvar. Verifique os campos e se o nome já existe.")
                return redirect(url_for("editar_tipo_exame", id=id))

        return render_template("editar_tipo_exame.html", tipo=tipo, materiais=MATERIAIS)


# DELETAR (somente POST)
@app.route("/tipo_exame/deletar/<int:id>", methods=["POST"])
@cargo_required("administrador", "analista")
def deletar_tipo_exame(id):
    with Session() as db:
        tipo = db.get(TipoExame, id)
        if tipo:
            try:
                db.delete(tipo)
                db.commit()
                flash("Tipo de exame excluído.")
            except IntegrityError:
                db.rollback()
                flash("Não é possível excluir: este tipo de exame já está em uso.")

    return redirect(url_for("cadastro_exames"))