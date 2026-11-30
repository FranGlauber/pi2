from sqlalchemy import Column, Integer, String, Text

from models.conexao import Base


class TipoExame(Base):
    """Catálogo dos exames oferecidos (ex.: Hemograma completo).
    Não é o exame realizado por um paciente, apenas a definição do tipo."""

    __tablename__ = "tipos_exame"

    id = Column(Integer, primary_key=True, autoincrement=True)
    nome = Column(String(150), nullable=False, unique=True)
    descricao = Column(Text, nullable=False)
    material = Column(String(50), nullable=False)   # Sangue, Urina, Fezes...
    prazo = Column(Integer, nullable=False)         # prazo estimado do resultado, em dias

    @property
    def prazo_texto(self):
        return f"{self.prazo} dia" if self.prazo == 1 else f"{self.prazo} dias"

    def __repr__(self):
        return f"<TipoExame {self.nome}>"