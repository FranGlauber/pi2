from datetime import datetime

from sqlalchemy import Column, Integer, String, Date, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from models.conexao import Base
from models.paciente_model import Paciente      # garante que a tabela de pacientes está registrada
from models.tipo_exame_model import TipoExame   # garante que a tabela de tipos está registrada


class Exames(Base):
    """Exame solicitado para um paciente (uma linha por tipo de exame solicitado)."""

    __tablename__ = "exames"

    id = Column(Integer, primary_key=True, autoincrement=True)

    # Chaves estrangeiras
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)
    tipo_exame_id = Column(Integer, ForeignKey("tipos_exame.id"), nullable=False)

    # Dados da solicitação
    status = Column(String(20), nullable=False, default="pendente")
    data_solicitacao = Column(Date, nullable=False)
    data_previsao_coleta = Column(Date, nullable=True)
    observacoes = Column(String(300), nullable=True)

    criado_em = Column(DateTime, default=datetime.now)

    # Relacionamentos: dão acesso aos dados completos de cada lado
    paciente = relationship("Paciente", backref="exames")
    tipo = relationship("TipoExame", backref="exames")

    def __repr__(self):
        return f"<Exame paciente={self.paciente_id} tipo={self.tipo_exame_id} status={self.status}>"