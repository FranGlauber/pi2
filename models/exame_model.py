from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from models.conexao import Base
from models.paciente_model import Paciente  # garante que a tabela de pacientes está registrada


class Exames(Base):
    __tablename__ = "exames"

    id = Column(Integer, primary_key=True)

    # Campos do formulário
    nome = Column(String(150), nullable=False)             # id="nome"
    descricao = Column(Text, nullable=False)                # id="descricao"
    material = Column(String(50), nullable=False)           # id="material"
    prazo = Column(Integer, nullable=False)                 # id="prazo" (1 a 365)
    prazo_unidade = Column(String(10), nullable=False, default="horas")  # "horas" ou "dias"
    status = Column(String(10), nullable=False, default="ativo")         # "ativo" ou "inativo"

    # Chave estrangeira: guarda só o id do paciente já cadastrado
    paciente_id = Column(Integer, ForeignKey("pacientes.id"), nullable=False)

    criado_em = Column(DateTime, default=datetime.now)

    # Relacionamento: dá acesso a todos os dados do paciente (nome, cpf, telefone...)
    paciente = relationship("Paciente", backref="exames")

    @property
    def prazo_texto(self):
        return f"{self.prazo} {self.prazo_unidade}"

    @property
    def paciente_nome(self):
        return self.paciente.nome if self.paciente else ""

    def __repr__(self):
        return f"<Exame {self.nome} - Paciente {self.paciente_id}>"