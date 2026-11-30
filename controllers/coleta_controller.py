from datetime import datetime

from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import joinedload

from app import app
from auth import cargo_required
from models.conexao import Session
from models.coleta_model import Coleta
from models.exame_model import Exames


@app.route("/api/analista/coletas", methods=["GET"])
@cargo_required("analista", "administrador")
def api_coletas_analista():
    try:
        with Session() as db:
            coletas = (
                db.query(Coleta)
                .options(
                    joinedload(Coleta.paciente),
                    joinedload(Coleta.responsavel),
                    joinedload(Coleta.exames).joinedload(Exames.tipo)
                )
                .order_by(Coleta.data_coleta.desc(), Coleta.id.desc())
                .all()
            )

            resultado = []

            for coleta in coletas:
                exames = []

                for exame in coleta.exames:
                    exames.append({
                        "id": exame.id,
                        "nome": exame.tipo.nome if exame.tipo else "Exame não identificado",
                        "status": exame.status
                    })

                status_exames = [exame["status"] for exame in exames]

                if "em_andamento" in status_exames:
                    status = "em_andamento"
                elif status_exames and all(s == "concluido" for s in status_exames):
                    status = "concluido"
                else:
                    status = "pendente"

                data_coleta = coleta.data_coleta

                resultado.append({
                    "id": coleta.id,
                    "paciente_id": coleta.paciente_id,
                    "paciente": (
                        coleta.paciente.nome if coleta.paciente else "Paciente não identificado"
                    ),
                    "tecnico": (
                        coleta.responsavel.nome if coleta.responsavel else "Não informado"
                    ),
                    "exames": exames,
                    "solicitacoes": [exame["id"] for exame in exames],
                    "material": coleta.material,
                    "data": data_coleta.strftime("%Y-%m-%d") if data_coleta else "",
                    "horario": data_coleta.strftime("%H:%M") if data_coleta else "",
                    "status": status,
                    "status_coleta": coleta.status,
                    "observacoes": coleta.observacoes or ""
                })

            return jsonify({
                "sucesso": True,
                "total": len(resultado),
                "coletas": resultado
            }), 200

    except SQLAlchemyError:
        app.logger.exception("Erro ao consultar coletas do Analista.")
        return jsonify({
            "sucesso": False,
            "mensagem": "Não foi possível consultar as coletas. Verifique a conexão e as tabelas do banco de dados."
        }), 503
