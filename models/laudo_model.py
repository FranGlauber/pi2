from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from models.conexao import Base
from models.resultado_model import ResultadoExame
from models.administrador_model import Funcionarios


class Laudo(Base):
    __tablename__ = "laudos"

    id = Column(Integer, primary_key=True, autoincrement=True)

    resultado_id = Column(
        Integer,
        ForeignKey("resultados_exames.id"),
        nullable=False,
        unique=True
    )

    status = Column(String(20), nullable=False, default="pronto")

    emitido_por_id = Column(Integer, ForeignKey("funcionarios.id"), nullable=True)
    validado_por_id = Column(Integer, ForeignKey("funcionarios.id"), nullable=True)

    criado_em = Column(DateTime, default=datetime.now, nullable=False)
    emitido_em = Column(DateTime, nullable=True)
    validado_em = Column(DateTime, nullable=True)

    resultado = relationship("ResultadoExame")

    responsavel_emissao = relationship(
        "Funcionarios",
        foreign_keys=[emitido_por_id]
    )

    responsavel_validacao = relationship(
        "Funcionarios",
        foreign_keys=[validado_por_id]
    )

    def __repr__(self):
        return f"<Laudo id={self.id} resultado_id={self.resultado_id} status={self.status}>"
