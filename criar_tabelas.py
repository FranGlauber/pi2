from models.conexao import Base, engine

# Importa todos os models para registrar as tabelas
from models.paciente_model import Paciente
from models.administrador_model import Funcionarios
from models.tipo_exame_model import TipoExame
from models.exame_model import Exames
from models.coleta_model import Coleta
from models.tipo_coleta_model import TipoColeta

# Cria as tabelas
Base.metadata.create_all(bind=engine)

print("Tabelas criadas com sucesso!")
