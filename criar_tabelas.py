from models.conexao import Base, engine

# Importa todos os models
from models.paciente_model import Paciente
from models.administrador_model import Funcionarios
from models.coleta_model import Coleta
from models.exame_model import Exames
from models.tipo_coleta_model import TipoColeta
from models.tipo_exame_model import TipoExame


# Cria as tabelas
Base.metadata.create_all(bind=engine)

print("Tabelas criadas com sucesso!")