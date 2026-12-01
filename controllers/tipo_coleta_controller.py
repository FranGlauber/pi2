from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError

from app import app
from auth import cargo_required
from models.conexao import Session
from models.tipo_coleta_model import TipoColeta   # ajuste se o arquivo do model tiver outro nome

# Opções do select "Material coletado" (as mesmas do formulário original)
MATERIAIS_COLETA = ["Sangue venoso", "Sangue capilar", "Urina", "Fezes", "Swab"]

CARGOS_PERMITIDOS = ("tecnico", "administrador")


# LISTAR + FORMULÁRIO
# Abrir /registrar_coletas?editar=3 mostra o mesmo formulário preenchido com o tipo 3.
@app.route("/registrar_coletas")
@cargo_required(*CARGOS_PERMITIDOS)
def registrar_coletas():
    editar_id = request.args.get("editar", type=int)

    with Session() as db:
        tipos = db.query(TipoColeta).order_by(TipoColeta.nome).all()
        tipo_edit = db.get(TipoColeta, editar_id) if editar_id else None

        return render_template(
            "registrar_coletas.html",
            tipos=tipos,
            tipo_edit=tipo_edit,
            materiais=MATERIAIS_COLETA,
        )


# CRIAR
@app.route("/tipo_coleta/create", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def criar_tipo_coleta():
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    material = request.form.get("material", "")
    prazo = request.form.get("prazo", type=int)

    if not nome or not descricao or material not in MATERIAIS_COLETA or prazo is None or not 1 <= prazo <= 365:
        flash("Preencha todos os campos corretamente (prazo entre 1 e 365 dias).")
        return redirect(url_for("registrar_coletas"))

    if len(nome) > 200 or len(descricao) > 200:
        flash("Nome e descrição podem ter no máximo 200 caracteres.")
        return redirect(url_for("registrar_coletas"))

    with Session() as db:
        repetido = db.query(TipoColeta).filter(func.lower(TipoColeta.nome) == nome.lower()).first()
        if repetido:
            flash("Já existe um tipo de coleta com esse nome.")
            return redirect(url_for("registrar_coletas"))

        db.add(TipoColeta(nome=nome, descricao=descricao, material=material, prazo=prazo))
        db.commit()

    flash("Tipo de coleta cadastrado com sucesso.")
    return redirect(url_for("registrar_coletas"))


# EDITAR (recebe o formulário preenchido e salva)
@app.route("/tipo_coleta/editar/<int:id>", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def editar_tipo_coleta(id):
    nome = request.form.get("nome", "").strip()
    descricao = request.form.get("descricao", "").strip()
    material = request.form.get("material", "")
    prazo = request.form.get("prazo", type=int)

    if not nome or not descricao or material not in MATERIAIS_COLETA or prazo is None or not 1 <= prazo <= 365:
        flash("Preencha todos os campos corretamente (prazo entre 1 e 365 dias).")
        return redirect(url_for("registrar_coletas", editar=id))

    if len(nome) > 200 or len(descricao) > 200:
        flash("Nome e descrição podem ter no máximo 200 caracteres.")
        return redirect(url_for("registrar_coletas", editar=id))

    with Session() as db:
        tipo = db.get(TipoColeta, id)
        if not tipo:
            flash("Tipo de coleta não encontrado.")
            return redirect(url_for("registrar_coletas"))

        # O nome não pode ser igual ao de OUTRO tipo
        repetido = (
            db.query(TipoColeta)
            .filter(func.lower(TipoColeta.nome) == nome.lower(), TipoColeta.id != id)
            .first()
        )
        if repetido:
            flash("Já existe outro tipo de coleta com esse nome.")
            return redirect(url_for("registrar_coletas", editar=id))

        tipo.nome = nome
        tipo.descricao = descricao
        tipo.material = material
        tipo.prazo = prazo
        db.commit()

    flash("Tipo de coleta atualizado.")
    return redirect(url_for("registrar_coletas"))


# DELETAR (somente POST)
@app.route("/tipo_coleta/deletar/<int:id>", methods=["POST"])
@cargo_required(*CARGOS_PERMITIDOS)
def deletar_tipo_coleta(id):
    with Session() as db:
        tipo = db.get(TipoColeta, id)
        if tipo:
            try:
                db.delete(tipo)
                db.commit()
                flash("Tipo de coleta excluído.")
            except IntegrityError:
                # Acontece quando já existem coletas usando esse tipo
                db.rollback()
                flash("Não é possível excluir: este tipo de coleta já está em uso.")

    return redirect(url_for("registrar_coletas"))