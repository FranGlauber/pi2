from models.conexao import *

class Coletas(Base):
 __tablename__ = "coletas"
 id = Column("id", Integer, primary_key=True, autoincrement=True)
 nome = Column("nome", String(200))
 descricao = Column("descricao", String(200))
 material = Column("material", String(100))
 prazo = Column("prazo", Integer)
 prazo_unidade = Column("prazo_unidade", String(20))
 status = Column("status", String(20))
 nome_paciente = Column("nome_paciente", String(200))

 
 def __init__(self, nome, descricao, material, prazo, prazo_unidade, status, nome_paciente):
    self.nome = nome
    self.descricao = descricao
    self.material = material
    self.prazo = prazo
    self.prazo_unidade = prazo_unidade
    self.status = status
    self.nome_paciente = nome_paciente