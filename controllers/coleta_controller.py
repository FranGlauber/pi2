import math
from datetime import date, datetime, time, timedelta

from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import func, or_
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


# ---------------------------------------------------------------
# COLETAS REALIZADAS (histórico, somente consulta)
# Filtros: busca (nome ou CPF), data_ini, data_fim, tipo_coleta, pagina
# ---------------------------------------------------------------
POR_PAGINA = 10


@app.route("/coletas_realizadas")
@cargo_required(*CARGOS_PERMITIDOS)
def coletas_realizadas():
    busca = request.args.get("busca", "").strip()
    data_ini = request.args.get("data_ini", "")
    data_fim = request.args.get("data_fim", "")
    tipo_sel = request.args.get("tipo_coleta", type=int)
    pagina = request.args.get("pagina", 1, type=int)

    with Session() as db:
        # Consulta base com os filtros (usada para a lista e para os cartões)
        filtro = db.query(Coleta)

        if busca:
            filtro = filtro.join(Coleta.paciente).filter(
                or_(Paciente.nome.ilike(f"%{busca}%"), Paciente.cpf.ilike(f"%{busca}%"))
            )
        if tipo_sel:
            filtro = filtro.filter(Coleta.tipo_coleta_id == tipo_sel)

        try:
            if data_ini:
                inicio = datetime.strptime(data_ini, "%Y-%m-%d")
                filtro = filtro.filter(Coleta.data_criacao >= inicio)
            if data_fim:
                # até o fim do dia escolhido
                fim_dia = datetime.strptime(data_fim, "%Y-%m-%d") + timedelta(days=1)
                filtro = filtro.filter(Coleta.data_criacao < fim_dia)
        except ValueError:
            flash("Período inválido.")

        # Cartões de resumo
        total = filtro.count()
        pacientes_atendidos = filtro.with_entities(
            func.count(func.distinct(Coleta.paciente_id))
        ).scalar()
        ultima = filtro.order_by(Coleta.data_criacao.desc(), Coleta.id.desc()).first()
        ultima_data = ultima.data_criacao if ultima else None

        inicio_hoje = datetime.combine(date.today(), time.min)
        hoje_qtd = (
            db.query(func.count(Coleta.id))
            .filter(Coleta.data_criacao >= inicio_hoje)
            .scalar()
        )

        # Paginação
        total_paginas = max(1, math.ceil(total / POR_PAGINA))
        pagina = min(max(pagina, 1), total_paginas)
        deslocamento = (pagina - 1) * POR_PAGINA

        coletas = (
            filtro.options(joinedload(Coleta.paciente), joinedload(Coleta.tipo_coleta))
            .order_by(Coleta.data_criacao.desc(), Coleta.id.desc())
            .offset(deslocamento)
            .limit(POR_PAGINA)
            .all()
        )

        # Números da paginação; None vira "..." na tela. Ex.: [1, None, 4, 5, 6, None, 12]
        numeros = sorted({1, total_paginas, pagina - 1, pagina, pagina + 1})
        numeros = [n for n in numeros if 1 <= n <= total_paginas]
        paginas = []
        anterior = 0
        for n in numeros:
            if n - anterior > 1:
                paginas.append(None)
            paginas.append(n)
            anterior = n

        tipos = db.query(TipoColeta).order_by(TipoColeta.nome).all()

        return render_template(
            "coletas_realizadas.html",
            coletas=coletas,
            tipos=tipos,
            busca=busca,
            data_ini=data_ini,
            data_fim=data_fim,
            tipo_sel=tipo_sel,
            filtrado=bool(busca or data_ini or data_fim or tipo_sel),
            total=total,
            pacientes_atendidos=pacientes_atendidos,
            hoje_qtd=hoje_qtd,
            ultima_data=ultima_data,
            pagina=pagina,
            total_paginas=total_paginas,
            paginas=paginas,
            inicio=deslocamento + 1 if total else 0,
            fim=deslocamento + len(coletas),
        )