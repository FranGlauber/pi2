"""
Cria dados de teste: 5 registros em cada tabela
(pacientes, tipos de exame, tipos de coleta, exames e coletas).

Como usar (na raiz do projeto, onde fica o main.py):
    python criar_dados_teste.py

Pode ser executado mais de uma vez: o que já existe é ignorado.
Os usuários (funcionários) continuam sendo criados pelo criar_usuarios.py.
"""
from datetime import date, datetime, time, timedelta

from sqlalchemy import Date, DateTime, Integer
from sqlalchemy.exc import SQLAlchemyError

from models.conexao import Base, Session, engine
from models.paciente_model import Paciente
from models.tipo_exame_model import TipoExame
from models.tipo_coleta_model import TipoColeta   # ajuste se o arquivo do model tiver outro nome
from models.exame_model import Exames
from models.coleta_model import Coleta

hoje = date.today()


def dia(dias_atras):
    """Data de 'hoje' menos N dias."""
    return hoje - timedelta(days=dias_atras)


def momento(dias_atras, hora, minuto):
    """Data e hora de 'hoje' menos N dias, num horário fixo."""
    return datetime.combine(dia(dias_atras), time(hora, minuto))


def gerar_cpf(base9):
    """Completa 9 dígitos com os 2 dígitos verificadores, para o CPF ser válido."""
    numeros = [int(d) for d in base9]
    for _ in range(2):
        pesos = range(len(numeros) + 1, 1, -1)
        soma = sum(n * p for n, p in zip(numeros, pesos))
        numeros.append((soma * 10) % 11 % 10)
    s = "".join(str(n) for n in numeros)
    return f"{s[:3]}.{s[3:6]}.{s[6:9]}-{s[9:]}"


# ===============================================================
# DADOS DE TESTE (pode alterar)
# ===============================================================

# O model de pacientes não foi enviado, então os campos abaixo são os mais comuns.
# O script usa apenas os que existem de fato na tabela (veja a mensagem ao rodar).
PACIENTES = [
    {"nome": "Maria Aparecida Silva", "cpf": gerar_cpf("529982247"), "telefone": "(88) 99911-1001",
     "data": date(1985, 3, 12), "sexo": "Feminino", "email": "maria.silva@teste.com",
     "endereco": "Rua das Flores, 120", "cidade": "Juazeiro do Norte"},
    {"nome": "João Ferreira Santos", "cpf": gerar_cpf("111444777"), "telefone": "(88) 99922-2002",
     "data": date(1978, 7, 25), "sexo": "Masculino", "email": "joao.santos@teste.com",
     "endereco": "Av. Padre Cícero, 450", "cidade": "Juazeiro do Norte"},
    {"nome": "Carla Mendes Oliveira", "cpf": gerar_cpf("168995350"), "telefone": "(88) 99933-3003",
     "data": date(1992, 11, 3), "sexo": "Feminino", "email": "carla.oliveira@teste.com",
     "endereco": "Rua São José, 88", "cidade": "Crato"},
    {"nome": "Paulo Henrique Lima", "cpf": gerar_cpf("453178287"), "telefone": "(88) 99944-4004",
     "data": date(1969, 1, 30), "sexo": "Masculino", "email": "paulo.lima@teste.com",
     "endereco": "Travessa do Comércio, 15", "cidade": "Barbalha"},
    {"nome": "Fernanda Souza Alves", "cpf": gerar_cpf("123456789"), "telefone": "(88) 99955-5005",
     "data": date(2001, 9, 18), "sexo": "Feminino", "email": "fernanda.alves@teste.com",
     "endereco": "Rua Nova, 300", "cidade": "Juazeiro do Norte"},
]

TIPOS_EXAME = [
    {"nome": "Hemograma completo", "material": "Sangue", "prazo": 1,
     "descricao": "Avalia as células do sangue (hemácias, leucócitos e plaquetas). Jejum de 4 horas recomendado."},
    {"nome": "Glicemia em jejum", "material": "Sangue", "prazo": 1,
     "descricao": "Mede a glicose no sangue. Jejum de 8 a 12 horas."},
    {"nome": "Colesterol total e frações", "material": "Sangue", "prazo": 2,
     "descricao": "Avalia colesterol total, HDL, LDL e VLDL. Jejum de 12 horas."},
    {"nome": "Urina tipo I (EAS)", "material": "Urina", "prazo": 1,
     "descricao": "Análise física, química e microscópica da urina. Usar a primeira urina da manhã, jato médio."},
    {"nome": "Parasitológico de fezes", "material": "Fezes", "prazo": 3,
     "descricao": "Pesquisa de parasitas intestinais. Coletar amostra fresca em frasco próprio."},
]

TIPOS_COLETA = [
    {"nome": "Coleta de sangue venoso", "material": "Sangue venoso", "prazo": 1,
     "descricao": "Punção venosa no braço para exames de sangue em geral. Jejum conforme o exame."},
    {"nome": "Coleta de sangue capilar", "material": "Sangue capilar", "prazo": 1,
     "descricao": "Punção na ponta do dedo para testes rápidos, como a glicemia capilar."},
    {"nome": "Coleta de urina", "material": "Urina", "prazo": 1,
     "descricao": "Amostra de urina de jato médio, de preferência a primeira micção da manhã."},
    {"nome": "Coleta de fezes", "material": "Fezes", "prazo": 2,
     "descricao": "Amostra fresca coletada em frasco estéril fornecido pelo laboratório."},
    {"nome": "Coleta com swab", "material": "Swab", "prazo": 1,
     "descricao": "Coleta de secreção da garganta ou do nariz com haste flexível (swab)."},
]

# "paciente" e "tipo" são posições nas listas acima (0 = primeiro, 1 = segundo...)
# status aceitos: pendente, em_andamento, concluido
EXAMES = [
    {"paciente": 0, "tipo": 0, "status": "pendente", "solicitado": dia(0), "previsao": dia(-1),
     "obs": "[teste] Paciente em jejum desde as 22h."},
    {"paciente": 1, "tipo": 1, "status": "pendente", "solicitado": dia(0), "previsao": dia(0),
     "obs": "[teste] Coletar logo cedo."},
    {"paciente": 2, "tipo": 2, "status": "em_andamento", "solicitado": dia(2), "previsao": dia(1),
     "obs": "[teste] Material já coletado."},
    {"paciente": 3, "tipo": 3, "status": "concluido", "solicitado": dia(5), "previsao": dia(4),
     "obs": "[teste] Resultado liberado."},
    {"paciente": 0, "tipo": 4, "status": "em_andamento", "solicitado": dia(1), "previsao": None,
     "obs": "[teste] Aguardando entrega do frasco."},
]

COLETAS = [
    {"paciente": 0, "tipo": 0, "quando": momento(0, 8, 35)},
    {"paciente": 1, "tipo": 1, "quando": momento(0, 9, 10)},
    {"paciente": 2, "tipo": 0, "quando": momento(1, 10, 25)},
    {"paciente": 3, "tipo": 2, "quando": momento(3, 7, 50)},
    {"paciente": 4, "tipo": 3, "quando": momento(6, 11, 42)},
]


# ===============================================================
# FUNÇÕES DO PACIENTE (como o model não foi enviado, o script se adapta a ele)
# ===============================================================
def ajustar_valor(valor, coluna):
    """Converte datas para o tipo da coluna (Date, DateTime ou texto AAAA-MM-DD)."""
    if isinstance(valor, date):
        if isinstance(coluna.type, DateTime):
            return datetime.combine(valor, time.min)
        if not isinstance(coluna.type, Date):
            return valor.isoformat()
    return valor


def valor_padrao(coluna):
    """Valor genérico para colunas obrigatórias que o script não conhece."""
    if isinstance(coluna.type, DateTime):
        return datetime.now()
    if isinstance(coluna.type, Date):
        return date(1990, 1, 1)
    if isinstance(coluna.type, Integer):
        return 0
    return "teste"


def montar_paciente(dados):
    """Monta os valores usando só as colunas que existem em Paciente."""
    # Nomes alternativos comuns para a data de nascimento
    base = dict(dados)
    base["data_nascimento"] = dados["data"]
    base["nascimento"] = dados["data"]

    valores = {}
    for coluna in Paciente.__table__.columns:
        if coluna.primary_key:
            continue
        if coluna.name in base:
            valores[coluna.name] = ajustar_valor(base[coluna.name], coluna)
        elif not coluna.nullable and coluna.default is None and coluna.server_default is None:
            if coluna.foreign_keys:
                raise RuntimeError(
                    f"A coluna obrigatória '{coluna.name}' de Paciente é uma chave estrangeira; "
                    "preencha-a manualmente neste script."
                )
            valores[coluna.name] = valor_padrao(coluna)
            print(f"  aviso: coluna obrigatória '{coluna.name}' preenchida com valor genérico")
    return valores


# ===============================================================
# EXECUÇÃO
# ===============================================================
# Cria as tabelas que ainda não existem (não altera as que já existem)
Base.metadata.create_all(engine)

print("Colunas encontradas em Paciente:", ", ".join(c.name for c in Paciente.__table__.columns))

try:
    with Session() as db:

        # ---------- 1) Tipos de exame ----------
        print("\nTipos de exame:")
        ids_tipos_exame = []
        for d in TIPOS_EXAME:
            existente = db.query(TipoExame).filter(TipoExame.nome == d["nome"]).first()
            if existente:
                ids_tipos_exame.append(existente.id)
                print(f"  [já existia] {d['nome']}")
            else:
                novo = TipoExame(**d)
                db.add(novo)
                db.flush()
                ids_tipos_exame.append(novo.id)
                print(f"  [criado]     {d['nome']}")

        # ---------- 2) Tipos de coleta ----------
        print("\nTipos de coleta:")
        ids_tipos_coleta = []
        for d in TIPOS_COLETA:
            existente = db.query(TipoColeta).filter(TipoColeta.nome == d["nome"]).first()
            if existente:
                ids_tipos_coleta.append(existente.id)
                print(f"  [já existia] {d['nome']}")
            else:
                novo = TipoColeta(**d)
                db.add(novo)
                db.flush()
                ids_tipos_coleta.append(novo.id)
                print(f"  [criado]     {d['nome']}")

        # ---------- 3) Pacientes ----------
        print("\nPacientes:")
        ids_pacientes = []
        for d in PACIENTES:
            existente = db.query(Paciente).filter(Paciente.cpf == d["cpf"]).first()
            if existente:
                ids_pacientes.append(existente.id)
                print(f"  [já existia] {d['nome']}")
            else:
                # insert direto na tabela: não depende do __init__ do model
                resultado = db.execute(Paciente.__table__.insert().values(**montar_paciente(d)))
                ids_pacientes.append(resultado.inserted_primary_key[0])
                print(f"  [criado]     {d['nome']}  ({d['cpf']})")

        # ---------- 4) Exames solicitados ----------
        print("\nExames:")
        for d in EXAMES:
            pid = ids_pacientes[d["paciente"]]
            tid = ids_tipos_exame[d["tipo"]]
            nome_pac = PACIENTES[d["paciente"]]["nome"]
            nome_tipo = TIPOS_EXAME[d["tipo"]]["nome"]

            existente = db.query(Exames).filter(
                Exames.paciente_id == pid, Exames.tipo_exame_id == tid
            ).first()
            if existente:
                print(f"  [já existia] {nome_tipo} - {nome_pac}")
            else:
                db.add(Exames(
                    paciente_id=pid,
                    tipo_exame_id=tid,
                    status=d["status"],
                    data_solicitacao=d["solicitado"],
                    data_previsao_coleta=d["previsao"],
                    observacoes=d["obs"],
                ))
                print(f"  [criado]     {nome_tipo} - {nome_pac} ({d['status']})")

        # ---------- 5) Coletas ----------
        print("\nColetas:")
        for d in COLETAS:
            pid = ids_pacientes[d["paciente"]]
            tid = ids_tipos_coleta[d["tipo"]]
            nome_pac = PACIENTES[d["paciente"]]["nome"]
            nome_tipo = TIPOS_COLETA[d["tipo"]]["nome"]

            existente = db.query(Coleta).filter(
                Coleta.paciente_id == pid, Coleta.tipo_coleta_id == tid
            ).first()
            if existente:
                print(f"  [já existia] {nome_tipo} - {nome_pac}")
            else:
                coleta = Coleta(paciente_id=pid, tipo_coleta_id=tid)
                coleta.data_criacao = d["quando"]   # datas variadas para testar os filtros
                db.add(coleta)
                print(f"  [criado]     {nome_tipo} - {nome_pac} ({d['quando']:%d/%m/%Y %H:%M})")

        db.commit()

except SQLAlchemyError as erro:
    print("\nERRO ao gravar os dados de teste:")
    print(erro)
    print(
        "\nSe a mensagem fala em 'Unknown column' ou em coluna/tabela inexistente, alguma tabela\n"
        "no banco está desatualizada em relação ao model. Em ambiente de teste, apague a tabela\n"
        "(por exemplo: DROP TABLE exames;) e rode este script de novo."
    )
    raise SystemExit(1)

print("\nPronto! Dados de teste criados.")