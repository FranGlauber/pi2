from datetime import datetime

from sqlalchemy import (
    Column, Integer, String, Text, DateTime, ForeignKey, Table
)
from sqlalchemy.orm import relationship

from models.conexao import Base
from models.paciente_model import Paciente
from models.administrador_model import Funcionarios
from models.exame_model import Exames


# Uma coleta pode reunir v?rios exames solicitados.
coleta_exames = Table(
    "coleta_exames",
    Base.metadata,
    Column("coleta_id", Integer, ForeignKey("coletas.id"), primary_key=True),
    Column("exame_id", Integer, ForeignKey("exames.id"), primary_key=True)
)


class Coleta(Base):
    __tablename__ = "coletas"

    id = Column(Integer, primary_key=True, autoincrement=True)

    paciente_id = Column(
        Integer,
        ForeignKey("pacientes.id"),
        nullable=False
    )

    tecnico_id = Column(
        Integer,
        ForeignKey("funcionarios.id"),
        nullable=False
    )

    data_coleta = Column(DateTime, nullable=False)
    material = Column(String(100), nullable=False)
    observacoes = Column(Text, nullable=True)

    status = Column(
        String(30),
        nullable=False,
        default="recebida"
    )

    criado_em = Column(DateTime, default=datetime.now)

    paciente = relationship("Paciente")
    responsavel = relationship("Funcionarios")

    exames = relationship(
        "Exames",
        secondary=coleta_exames,
        backref="coletas"
    )

    def __repr__(self):
        return f"<Coleta id={self.id} paciente={self.paciente_id} status={self.status}>"
