from models.conexao import *

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from datetime import datetime

class Exames(Base):
    __tablename__ = "exames"

    id = Column(Integer, primary_key=True)
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)
    tipo_exame_id = Column(Integer, ForeignKey("tipos_exame.id"), nullable=False)
    status = Column(String(20), default="pendente")
    criado_em = Column(DateTime, default=datetime.now)

    paciente = relationship("Paciente", backref="exames")
    tipo = relationship("TipoExame", backref="exames")