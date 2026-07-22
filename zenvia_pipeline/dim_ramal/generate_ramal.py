"""
Gera o dim_ramal.json a partir da estrutura ESTRUTURA_TIMES já existente
no script de ingestão de áudio.

Uso: ajuste ESTRUTURA_TIMES e GESTORES abaixo (copie do seu script atual)
e rode: python gerar_dim_ramal.py
"""

import json
import os

# Cole aqui a mesma estrutura que já existe no script de ingestão de áudio
ESTRUTURA_TIMES = {
    "Team_AmandaK": [
        'thomas.silva@olist.com', 'maria.monteiro@olist.com',
        'bianca.azevedo@olist.com', 'leysiane.mendes@olist.com', 'renatha.pereira@olist.com',
        'ellen.ramos@olist.com', 'anne.santos@olist.com', 'luiz.kamienski@olist.com',
        'luiza.lourenco@olist.com'
    ],
    "Team_Amandinha": [
        'hemelen.silva@olist.com', 'leonardo.gusso@olist.com',
        'julia.silva@olist.com', 'maria.lopes@olist.com',
        'thalita.silva@olist.com', 'jorge.sasso@olist.com',
        'valeria.souza@olist.com', 'diego.goras@olist.com',
        'gustavo.guedes@olist.com', 'jeniffer.fontes@olist.com'
    ],
    "Team_Isa": [
        'larissa.bonfim@olist.com', 'camila.lazarin@olist.com', 'sardhyla.souza@olist.com',
        'haniel.lisboa@olist.com', 'daniela.charga@olist.com', 'raysa.furquim@olist.com',
        'miguel.princival@olist.com', 'jenifer.oliveira@olist.com', 'geovana.silva@olist.com',
        'romulo.teixeira@olist.com', 'leonardo.ramos@olist.com', 'joao.carmo@olist.com'
    ]
}

# Nome do gestor de cada time (opcional, ajuste ou deixe em branco)
GESTORES = {
    "Team_AmandaK": "Amanda Karolina",
    "Team_Amandinha": "Amanda de Oliveira",
    "Team_Isa": "Isabella Chiara",
}

PASTA_RAIZ = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\dim_ramal"
CAMINHO_SAIDA = os.path.join(PASTA_RAIZ, "dim_ramal.json")
 
 
def email_para_nome(email):
    """Deriva um nome legível a partir do email: thomas.silva@... -> Thomas Silva"""
    parte_local = email.split("@")[0]
    partes = parte_local.split(".")
    return " ".join(p.capitalize() for p in partes)
 
 
def gerar():
    resultado = {}
    for time_nome, emails in ESTRUTURA_TIMES.items():
        resultado[time_nome] = {
            "gestor": GESTORES.get(time_nome, ""),
            "sdrs": [
                {
                    "email": email.strip().lower(),
                    "nome": email_para_nome(email),
                    "ativo": True
                }
                for email in emails
            ]
        }
 
    os.makedirs(os.path.dirname(CAMINHO_SAIDA), exist_ok=True)
 
    with open(CAMINHO_SAIDA, "w", encoding="utf-8") as f:
        json.dump(resultado, f, ensure_ascii=False, indent=2)
 
    total_sdrs = sum(len(v["sdrs"]) for v in resultado.values())
    print(f"{CAMINHO_SAIDA} gerado com {len(resultado)} times e {total_sdrs} SDRs.")
    print("Revise os campos 'nome' (foram derivados automaticamente do email) antes de usar em produção.")
 
 
if __name__ == "__main__":
    gerar()