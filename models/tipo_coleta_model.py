from models.conexao import *

class TipoColeta(Base):
 __tablename__ = "tipos_coleta"
 id = Column("id", Integer, primary_key=True, autoincrement=True)
 nome = Column("nome", String(200))
 descricao = Column("descricao", String(200))
 material = Column("material", String(100))
 prazo = Column("prazo", Integer)


 
 def __init__(self, nome, descricao, material, prazo):
    self.nome = nome
    self.descricao = descricao
    self.material = material
    self.prazo = prazo
