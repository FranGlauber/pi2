from datetime import datetime

from sqlalchemy import Column, Integer, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from models.conexao import Base
from models.paciente_model import Paciente        # garante que a tabela de pacientes está registrada
from models.tipo_coleta_model import TipoColeta   # garante que a tabela de tipos de coleta está registrada


class Coleta(Base):
    """Coleta realizada em um paciente, de um determinado tipo de coleta."""

    __tablename__ = "coletas"

    id = Column("id", Integer, primary_key=True, autoincrement=True)

    # Chaves estrangeiras
    paciente_id = Column("paciente_id", Integer, ForeignKey("pacientes.id"), nullable=False)
    tipo_coleta_id = Column("tipo_coleta_id", Integer, ForeignKey("tipos_coleta.id"), nullable=False)

    # Data e hora em que o registro foi criado (preenchida automaticamente)
    data_criacao = Column("data_criacao", DateTime, default=datetime.now, nullable=False)

    # Relacionamentos: dão acesso a todos os dados de cada lado
    #   coleta.paciente.nome / coleta.tipo_coleta.material
    #   paciente.coletas / tipo_coleta.coletas
    paciente = relationship("Paciente", backref="coletas")
    tipo_coleta = relationship("TipoColeta", backref="coletas")

    def __init__(self, paciente_id, tipo_coleta_id):
        self.paciente_id = paciente_id
        self.tipo_coleta_id = tipo_coleta_id