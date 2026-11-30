from datetime import datetime

from flask import jsonify, request, session
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import joinedload, selectinload

from app import app
from auth import cargo_required
from models.conexao import Session
from models.laudo_model import Laudo
from models.resultado_model import ResultadoExame
from models.exame_model import Exames
from models.coleta_model import Coleta


def serializar_laudo(resultado):
    exame = resultado.exame
    paciente = exame.paciente if exame else None
    tipo = exame.tipo if exame else None

    coletas = sorted(
        exame.coletas if exame else [],
        key=lambda coleta: coleta.data_coleta or datetime.min,
        reverse=True
    )

    coleta = coletas[0] if coletas else None
    laudo = resultado.laudo if hasattr(resultado, "laudo") else None

    if laudo:
        status = laudo.status
    elif resultado.status == "liberado":
        status = "pronto"
    elif resultado.status == "registrado":
        status = "emanalise"
    else:
        status = "aguardando"

    data_coleta = coleta.data_coleta if coleta else None

    return {
        "resultado_id": resultado.id,
        "laudo_id": laudo.id if laudo else None,
        "exame_id": exame.id if exame else None,
        "paciente_id": paciente.id if paciente else None,
        "paciente": paciente.nome if paciente else "Paciente não identificado",
        "cpf": paciente.cpf if paciente else "",
        "exame": tipo.nome if tipo else "Exame não identificado",
        "solicitacao": exame.id if exame else None,
        "material": coleta.material if coleta else "",
        "data_coleta": data_coleta.strftime("%Y-%m-%d") if data_coleta else "",
        "horario_coleta": data_coleta.strftime("%H:%M") if data_coleta else "",
        "resultado": resultado.resultado,
        "unidade": resultado.unidade or "",
        "valor_referencia": resultado.valor_referencia or "",
        "observacoes": resultado.observacoes or "",
        "status": status,
        "emitido_em": laudo.emitido_em.isoformat() if laudo and laudo.emitido_em else None,
        "validado_em": laudo.validado_em.isoformat() if laudo and laudo.validado_em else None
    }


def consulta_resultados(db):
    return (
        db.query(ResultadoExame)
        .join(ResultadoExame.exame)
        .options(
            joinedload(ResultadoExame.exame).joinedload(Exames.paciente),
            joinedload(ResultadoExame.exame).joinedload(Exames.tipo),
            selectinload(ResultadoExame.exame)
                .selectinload(Exames.coletas)
        )
        .order_by(ResultadoExame.criado_em.desc(), ResultadoExame.id.desc())
    )


@app.route("/api/analista/laudos", methods=["GET"])
@cargo_required("analista", "administrador")
def api_listar_laudos():
    try:
        with Session() as db:
            resultados = consulta_resultados(db).all()

            dados = []
            for resultado in resultados:
                laudo = (
                    db.query(Laudo)
                    .filter(Laudo.resultado_id == resultado.id)
                    .first()
                )
                resultado.laudo = laudo
                dados.append(serializar_laudo(resultado))

            return jsonify({
                "sucesso": True,
                "total": len(dados),
                "laudos": dados
            }), 200

    except SQLAlchemyError:
        app.logger.exception("Erro ao consultar laudos.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível consultar os laudos."
        }), 503


@app.route("/api/analista/laudos", methods=["POST"])
@cargo_required("analista", "administrador")
def api_emitir_laudo():
    dados = request.get_json(silent=True) or {}
    resultado_id = dados.get("resultado_id")

    if not isinstance(resultado_id, int) or resultado_id <= 0:
        return jsonify({
            "sucesso": False,
            "mensagem": "Informe um resultado válido."
        }), 400

    try:
        with Session() as db:
            resultado = db.get(ResultadoExame, resultado_id)

            if not resultado:
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Resultado não encontrado."
                }), 404

            if resultado.status != "liberado":
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Somente resultados liberados podem gerar laudos."
                }), 409

            existente = (
                db.query(Laudo)
                .filter(Laudo.resultado_id == resultado_id)
                .first()
            )

            if existente:
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Este exame já possui um laudo."
                }), 409

            laudo = Laudo(
                resultado_id=resultado_id,
                status="emitido",
                emitido_por_id=session.get("user_id"),
                emitido_em=datetime.now()
            )

            db.add(laudo)
            db.commit()

            return jsonify({
                "sucesso": True,
                "mensagem": "Laudo emitido com sucesso.",
                "laudo_id": laudo.id,
                "resultado_id": resultado_id,
                "status": laudo.status
            }), 201

    except IntegrityError:
        app.logger.warning("Tentativa de emiss?o duplicada para um resultado.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Este exame j? possui um laudo."
        }), 409

    except SQLAlchemyError:
        app.logger.exception("Erro ao emitir laudo.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível emitir o laudo."
        }), 503


@app.route("/api/analista/laudos/<int:laudo_id>/validar", methods=["POST"])
@cargo_required("analista", "administrador")
def api_validar_laudo(laudo_id):
    try:
        with Session() as db:
            laudo = db.get(Laudo, laudo_id)

            if not laudo:
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Laudo não encontrado."
                }), 404

            if laudo.status != "emitido":
                return jsonify({
                    "sucesso": False,
                    "mensagem": "Somente laudos emitidos podem ser validados."
                }), 409

            laudo.status = "validado"
            laudo.validado_por_id = session.get("user_id")
            laudo.validado_em = datetime.now()

            db.commit()

            return jsonify({
                "sucesso": True,
                "mensagem": "Laudo validado com sucesso.",
                "laudo_id": laudo.id,
                "status": laudo.status
            }), 200

    except SQLAlchemyError:
        app.logger.exception("Erro ao validar laudo.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível validar o laudo."
        }), 503
