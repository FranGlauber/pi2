from datetime import date, datetime

from flask import request, render_template, redirect, url_for, flash
from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload

from app import app
from auth import cargo_required
from models.conexao import Session
from models.paciente_model import Paciente
from models.tipo_exame_model import TipoExame
from models.exame_model import Exames

# Situação gravada no banco -> (classe CSS, texto exibido)
STATUS_INFO = {
    "pendente": ("aguardando", "Aguardando coleta"),
    "em_andamento": ("andamento", "Em andamento"),
    "concluido": ("concluido", "Concluído"),
}


# ---------------------------------------------------------------
# SOLICITAR EXAMES (GET abre a página, POST salva a solicitação)
# ---------------------------------------------------------------
@app.route("/solicitar_exames", methods=["GET", "POST"])
@cargo_required("recepcionista", "administrador")
def solicitar_exames():
    paciente_sel = None   # paciente escolhido (para manter na tela se houver erro)
    tipos_sel = []        # exames marcados (para manter na tela se houver erro)

    with Session() as db:

        if request.method == "POST":
            paciente_sel = request.form.get("paciente_id", type=int)
            tipos_sel = request.form.getlist("exame_ids", type=int)
            observacoes = request.form.get("observacoes", "").strip()

            erros = []

            # Datas (o input type="date" envia AAAA-MM-DD)
            data_solicitacao = None
            data_previsao = None

            try:
                data_solicitacao = datetime.strptime(request.form.get("data_solicitacao", ""), "%Y-%m-%d").date()
            except ValueError:
                erros.append("Informe a data da solicitação.")

            previsao_txt = request.form.get("data_previsao_coleta", "")
            if previsao_txt:
                try:
                    data_previsao = datetime.strptime(previsao_txt, "%Y-%m-%d").date()
                except ValueError:
                    erros.append("Previsão de coleta inválida.")

            if data_solicitacao and data_previsao and data_previsao < data_solicitacao:
                erros.append("A previsão de coleta não pode ser anterior à data da solicitação.")

            if not paciente_sel:
                erros.append("Selecione o paciente.")
            if not tipos_sel:
                erros.append("Selecione pelo menos um exame.")
            if len(observacoes) > 300:
                erros.append("As observações podem ter no máximo 300 caracteres.")

            # Confere no banco se o paciente e os tipos de exame realmente existem
            paciente = None
            tipos_escolhidos = []
            if not erros:
                paciente = db.get(Paciente, paciente_sel)
                tipos_escolhidos = db.query(TipoExame).filter(TipoExame.id.in_(tipos_sel)).all()

                if not paciente:
                    erros.append("Paciente não encontrado.")
                if len(tipos_escolhidos) != len(set(tipos_sel)):
                    erros.append("Um dos exames selecionados não existe mais.")

            if erros:
                for erro in erros:
                    flash(erro)
                # Não faz redirect: a página é exibida de novo com o que foi preenchido
            else:
                # Uma linha em "exames" para cada tipo de exame marcado
                for tipo in tipos_escolhidos:
                    db.add(Exames(
                        paciente_id=paciente.id,
                        tipo_exame_id=tipo.id,
                        status="pendente",
                        data_solicitacao=data_solicitacao,
                        data_previsao_coleta=data_previsao,
                        observacoes=observacoes or None,
                    ))
                db.commit()

                flash(f"{len(tipos_escolhidos)} exame(s) solicitado(s) para {paciente.nome}.")
                return redirect(url_for("solicitar_exames"))

        pacientes = db.query(Paciente).order_by(Paciente.nome).all()
        tipos = db.query(TipoExame).order_by(TipoExame.nome).all()

        return render_template(
            "solicitar_exames.html",
            pacientes=pacientes,
            tipos=tipos,
            paciente_sel=paciente_sel,
            tipos_sel=tipos_sel,
            hoje=date.today().isoformat(),
        )


# ---------------------------------------------------------------
# SITUAÇÃO DOS EXAMES (lista com filtros)
# ---------------------------------------------------------------
@app.route("/situacao_exames")
@cargo_required("recepcionista", "administrador")
def situacao_exames():
    busca = request.args.get("busca", "").strip()
    status = request.args.get("status", "")
    tipo_sel = request.args.get("tipo_exame", type=int)
    data_ini = request.args.get("data_ini", "")
    data_fim = request.args.get("data_fim", "")

    with Session() as db:
        # joinedload já traz paciente e tipo na mesma consulta
        consulta = db.query(Exames).options(
            joinedload(Exames.paciente), joinedload(Exames.tipo)
        )

        if busca:
            consulta = consulta.join(Exames.paciente).filter(
                or_(Paciente.nome.ilike(f"%{busca}%"), Paciente.cpf.ilike(f"%{busca}%"))
            )
        if status in STATUS_INFO:
            consulta = consulta.filter(Exames.status == status)
        if tipo_sel:
            consulta = consulta.filter(Exames.tipo_exame_id == tipo_sel)

        try:
            if data_ini:
                consulta = consulta.filter(
                    Exames.data_solicitacao >= datetime.strptime(data_ini, "%Y-%m-%d").date()
                )
            if data_fim:
                consulta = consulta.filter(
                    Exames.data_solicitacao <= datetime.strptime(data_fim, "%Y-%m-%d").date()
                )
        except ValueError:
            flash("Período inválido.")

        exames = consulta.order_by(Exames.data_solicitacao.desc(), Exames.id.desc()).all()

        # Cartões de resumo (contam todos os exames, sem os filtros)
        contagem = dict(
            db.query(Exames.status, func.count(Exames.id)).group_by(Exames.status).all()
        )
        solicitacoes_hoje = (
            db.query(func.count(Exames.id))
            .filter(Exames.data_solicitacao == date.today())
            .scalar()
        )
        total_pacientes = db.query(func.count(Paciente.id)).scalar()
        tipos_exame = db.query(TipoExame).order_by(TipoExame.nome).all()

        return render_template(
            "situacao_exames.html",
            exames=exames,
            tipos_exame=tipos_exame,
            status_info=STATUS_INFO,
            busca=busca,
            status=status,
            tipo_sel=tipo_sel,
            data_ini=data_ini,
            data_fim=data_fim,
            solicitacoes_hoje=solicitacoes_hoje,
            qtd_aguardando=contagem.get("pendente", 0),
            qtd_andamento=contagem.get("em_andamento", 0),
            qtd_concluidos=contagem.get("concluido", 0),
            total_pacientes=total_pacientes,
        )


# ---------------------------------------------------------------
# EDITAR EXAME (GET mostra o formulário, POST salva)
# ---------------------------------------------------------------
@app.route("/exame/editar/<int:id>", methods=["GET", "POST"])
@cargo_required("recepcionista", "administrador")
def editar_exame(id):
    with Session() as db:
        exame = db.get(Exames, id)
        if not exame:
            flash("Exame não encontrado.")
            return redirect(url_for("situacao_exames"))

        if request.method == "POST":
            tipo_id = request.form.get("tipo_exame_id", type=int)
            status = request.form.get("status", "")
            observacoes = request.form.get("observacoes", "").strip()

            erros = []

            tipo = db.get(TipoExame, tipo_id) if tipo_id else None
            if not tipo:
                erros.append("Selecione o tipo de exame.")
            if status not in STATUS_INFO:
                erros.append("Situação inválida.")
            if len(observacoes) > 300:
                erros.append("As observações podem ter no máximo 300 caracteres.")

            data_solicitacao = None
            data_previsao = None
            try:
                data_solicitacao = datetime.strptime(request.form.get("data_solicitacao", ""), "%Y-%m-%d").date()
            except ValueError:
                erros.append("Informe a data da solicitação.")

            previsao_txt = request.form.get("data_previsao_coleta", "")
            if previsao_txt:
                try:
                    data_previsao = datetime.strptime(previsao_txt, "%Y-%m-%d").date()
                except ValueError:
                    erros.append("Previsão de coleta inválida.")

            if data_solicitacao and data_previsao and data_previsao < data_solicitacao:
                erros.append("A previsão de coleta não pode ser anterior à data da solicitação.")

            if erros:
                for erro in erros:
                    flash(erro)
                return redirect(url_for("editar_exame", id=id))

            exame.tipo_exame_id = tipo.id
            exame.status = status
            exame.data_solicitacao = data_solicitacao
            exame.data_previsao_coleta = data_previsao
            exame.observacoes = observacoes or None
            db.commit()

            flash("Exame atualizado com sucesso.")
            return redirect(url_for("situacao_exames"))

        tipos = db.query(TipoExame).order_by(TipoExame.nome).all()
        return render_template("editar_exame.html", exame=exame, tipos=tipos, status_info=STATUS_INFO)