from datetime import datetime

from flask import jsonify, request, session
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from app import app
from auth import cargo_required
from models.conexao import Session
from models.exame_model import Exames
from models.resultado_model import ResultadoExame


@app.route("/api/analista/resultados", methods=["GET"])
@cargo_required("analista", "administrador")
def api_resultados_analista():
    try:
        with Session() as db:
            exames = (
                db.query(Exames)
                .filter(Exames.coletas.any())
                .options(
                    joinedload(Exames.paciente),
                    joinedload(Exames.tipo),
                    joinedload(Exames.coletas),
                )
                .order_by(Exames.data_solicitacao.desc(), Exames.id.desc())
                .all()
            )

            resultados = []

            for exame in exames:
                registro = (
                    db.query(ResultadoExame)
                    .filter(ResultadoExame.exame_id == exame.id)
                    .first()
                )

                coletas = sorted(
                    exame.coletas,
                    key=lambda item: (item.data_coleta or datetime.min, item.id),
                    reverse=True,
                )
                coleta = coletas[0] if coletas else None
                data_coleta = coleta.data_coleta if coleta else None

                if registro and registro.status == "liberado":
                    status = "liberado"
                elif registro or exame.status == "em_andamento":
                    status = "analise"
                else:
                    status = "aguardando"

                resultados.append({
                    "exame_id": exame.id,
                    "resultado_id": registro.id if registro else None,
                    "paciente": exame.paciente.nome if exame.paciente else "Paciente não identificado",
                    "cpf": getattr(exame.paciente, "cpf", "") if exame.paciente else "",
                    "exame": exame.tipo.nome if exame.tipo else "Exame não identificado",
                    "material": coleta.material if coleta else "Não informado",
                    "data_coleta": data_coleta.strftime("%Y-%m-%d") if data_coleta else "",
                    "horario_coleta": data_coleta.strftime("%H:%M") if data_coleta else "",
                    "status": status,
                    "resultado": registro.resultado if registro else "",
                    "unidade": registro.unidade if registro else "",
                    "valor_referencia": registro.valor_referencia if registro else "",
                    "observacoes": registro.observacoes if registro else "",
                })

            return jsonify({
                "sucesso": True,
                "total": len(resultados),
                "resultados": resultados,
            }), 200

    except SQLAlchemyError:
        app.logger.exception("Erro ao consultar resultados do Analista.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível consultar os resultados. Verifique a conexão e as tabelas do banco de dados.",
        }), 503


@app.route("/api/analista/resultados", methods=["POST"])
@cargo_required("analista", "administrador")
def api_registrar_resultado():
    dados = request.get_json(silent=True) or {}

    try:
        exame_id = int(dados.get("exame_id"))
    except (TypeError, ValueError):
        return jsonify({"sucesso": False, "mensagem": "Informe um exame válido."}), 400

    resultado_txt = str(dados.get("resultado", "")).strip()
    unidade = str(dados.get("unidade", "")).strip()
    referencia = str(dados.get("valor_referencia", "")).strip()
    observacoes = str(dados.get("observacoes", "")).strip()

    if not resultado_txt:
        return jsonify({"sucesso": False, "mensagem": "Informe o resultado do exame."}), 400

    if len(unidade) > 50 or len(referencia) > 150:
        return jsonify({"sucesso": False, "mensagem": "Unidade ou referência excede o limite permitido."}), 400

    try:
        with Session() as db:
            exame = (
                db.query(Exames)
                .filter(Exames.id == exame_id)
                .filter(Exames.coletas.any())
                .first()
            )

            if not exame:
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Exame não encontrado ou ainda sem coleta registrada.",
                }), 404

            registro = (
                db.query(ResultadoExame)
                .filter(ResultadoExame.exame_id == exame_id)
                .first()
            )

            if registro is None:
                registro = ResultadoExame(
                    exame_id=exame_id,
                    registrado_por_id=session.get("user_id"),
                    resultado=resultado_txt,
                    unidade=unidade or None,
                    valor_referencia=referencia or None,
                    observacoes=observacoes or None,
                    status="registrado",
                )
                db.add(registro)
            else:
                if registro.status == "liberado":
                    return jsonify({
                        "sucesso": False,
                        "mensagem": "Este resultado já foi liberado e não pode ser alterado.",
                    }), 409

                registro.resultado = resultado_txt
                registro.unidade = unidade or None
                registro.valor_referencia = referencia or None
                registro.observacoes = observacoes or None
                registro.registrado_por_id = session.get("user_id")
                registro.atualizado_em = datetime.now()

            exame.status = "concluido"
            db.commit()

            return jsonify({
                "sucesso": True,
                "mensagem": "Resultado registrado com sucesso.",
                "resultado_id": registro.id,
                "exame_id": exame.id,
                "status": registro.status,
            }), 201

    except SQLAlchemyError:
        app.logger.exception("Erro ao registrar resultado laboratorial.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível salvar o resultado. Verifique a conexão e as tabelas do banco de dados.",
        }), 503


@app.route("/api/analista/resultados/<int:resultado_id>/liberar", methods=["POST"])
@cargo_required("analista", "administrador")
def api_liberar_resultado(resultado_id):
    try:
        with Session() as db:
            registro = db.get(ResultadoExame, resultado_id)

            if not registro:
                return jsonify({"sucesso": False, "mensagem": "Resultado não encontrado."}), 404

            if not registro.resultado:
                return jsonify({"sucesso": False, "mensagem": "Preencha o resultado antes de liberar."}), 400

            registro.status = "liberado"
            registro.atualizado_em = datetime.now()
            db.commit()

            return jsonify({
                "sucesso": True,
                "mensagem": "Resultado liberado com sucesso.",
                "resultado_id": registro.id,
                "status": registro.status,
            }), 200

    except SQLAlchemyError:
        app.logger.exception("Erro ao liberar resultado laboratorial.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível liberar o resultado. Verifique a conexão e as tabelas do banco de dados.",
        }), 503
