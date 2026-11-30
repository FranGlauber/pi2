from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from models.conexao import Base


class ResultadoExame(Base):
    __tablename__ = "resultados_exames"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Cada exame solicitado terá seu próprio registro de resultado.
    exame_id = Column(
        Integer,
        ForeignKey("exames.id"),
        nullable=False,
        unique=True
    )

    resultado = Column(Text, nullable=False)
    unidade = Column(String(50), nullable=True)
    valor_referencia = Column(String(150), nullable=True)
    observacoes = Column(Text, nullable=True)

    status = Column(String(20), nullable=False, default="registrado")

    registrado_por_id = Column(
        Integer,
        ForeignKey("funcionarios.id"),
        nullable=True
    )

    criado_em = Column(DateTime, default=datetime.now, nullable=False)
    atualizado_em = Column(
        DateTime,
        default=datetime.now,
        onupdate=datetime.now,
        nullable=False
    )

    exame = relationship("Exames")
    responsavel = relationship("Funcionarios")

    def __repr__(self):
        return (
            f"<ResultadoExame exame_id={self.exame_id} "
            f"status={self.status}>"
        )
