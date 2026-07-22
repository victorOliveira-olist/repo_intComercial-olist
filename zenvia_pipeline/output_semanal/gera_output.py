"""
Agregação semanal por SDR - a partir do validated_archive

Lê todos os chamadas_validas_AAAA-MM.json, filtra apenas SDRs presentes
e ativos no dim_ramal.json (escopo do time de pré-vendas hoje - o resto
segue existindo no dado bruto/validado para quando o projeto expandir
a nível empresa), agrega métricas por pessoa/semana e grava um CSV
pronto para o PowerBI.
"""

import os
import json
import csv
import logging
from datetime import datetime
from collections import defaultdict

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==============================================================================
# 1. CONFIGURAÇÃO - ajuste para a mesma estrutura dos scripts anteriores
# ==============================================================================

PASTA_VALIDADO = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\valida_arquivo\arquivos_validados"
CAMINHO_DIM_RAMAL = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\dim_ramal\dim_ramal.json"
PASTA_SAIDA = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\output_semanal\output_semanais"
PASTA_LOG = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\logs\log_output_week"

LOG_FILE = os.path.join(PASTA_LOG, "output_week.log")

# ==============================================================================
# 2. SETUP
# ==============================================================================
 
def configurar_logging():
    os.makedirs(PASTA_LOG, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.FileHandler(LOG_FILE, encoding="utf-8"),
            logging.StreamHandler()
        ]
    )
 
 
# ==============================================================================
# 3. CARREGAMENTO
# ==============================================================================
 
def carregar_dim_ramal():
    """
    Fallback 1: mesma validação de existência/JSON válido usada na ingestão -
    sem isso não há como filtrar o escopo de pré-vendas.
    """
    if not os.path.exists(CAMINHO_DIM_RAMAL):
        raise SystemExit(f"ERRO: dim_ramal.json não encontrado em '{CAMINHO_DIM_RAMAL}'.")
 
    with open(CAMINHO_DIM_RAMAL, "r", encoding="utf-8") as f:
        dados = json.load(f)
 
    emails_ativos = set()
    for info in dados.values():
        for sdr in info.get("sdrs", []):
            if sdr.get("ativo", True):
                emails_ativos.add(sdr["email"].strip().lower())
 
    logging.info("dim_ramal.json: %d e-mails ativos no escopo de pré-vendas.", len(emails_ativos))
    return emails_ativos
 
 
def carregar_registros_validados():
    """
    Fallback 2: se a pasta ainda não existir ou estiver vazia, aborta com
    mensagem clara em vez de gerar um output_week vazio silenciosamente.
    """
    if not os.path.isdir(PASTA_VALIDADO):
        raise SystemExit(f"ERRO: pasta de validados não encontrada em '{PASTA_VALIDADO}'.")
 
    registros = []
    arquivos = sorted(f for f in os.listdir(PASTA_VALIDADO) if f.endswith(".json"))
 
    if not arquivos:
        raise SystemExit(f"ERRO: nenhum arquivo .json encontrado em '{PASTA_VALIDADO}'. Rode a validação primeiro.")
 
    for nome_arquivo in arquivos:
        caminho = os.path.join(PASTA_VALIDADO, nome_arquivo)
        try:
            with open(caminho, "r", encoding="utf-8") as f:
                registros.extend(json.load(f))
        except json.JSONDecodeError as e:
            logging.error("Arquivo %s com JSON inválido: %s. Pulando.", caminho, e)
 
    logging.info("Carregados %d registros de %d arquivos validados.", len(registros), len(arquivos))
    return registros
 
 
# ==============================================================================
# 4. FILTRO DE ESCOPO + AGREGAÇÃO SEMANAL
# ==============================================================================
 
def dia_e_semana(data_iso):
    """
    Retorna (dia 'AAAA-MM-DD', semana 'AAAA-Www') a partir de um data_inicio ISO.
    Fallback 3: data ausente/malformada não quebra a agregação - o registro
    é contado à parte em 'sem_data', nunca lançando exceção no meio do loop.
    """
    dt = datetime.fromisoformat(data_iso)
    ano, semana, _ = dt.isocalendar()
    return dt.strftime("%Y-%m-%d"), f"{ano}-W{semana:02d}"
 
 
def agregar(registros, emails_ativos):
    """
    Fallback 4: filtro de escopo é explícito e contado - toda chamada fora
    do dim_ramal ativo é somada em 'fora_de_escopo', não simplesmente
    ignorada sem rastro. Isso mantém visibilidade do volume da empresa
    inteira para quando o projeto expandir.
 
    Granularidade: agrega por pessoa + DIA. A semana ISO é calculada junto
    e carregada como coluna no resultado, para permitir agrupar por semana
    no PowerBI sem perder o detalhe diário na base.
    """
    agregados = defaultdict(lambda: {
        "total_chamadas": 0,
        "atendidas": 0,
        "duracao_falada_total": 0,
        "duracao_total": 0,
    })
 
    stats = {"fora_de_escopo": 0, "sem_data": 0, "considerados": 0}
 
    for r in registros:
        email = (r.get("email_sdr") or "").strip().lower()
 
        if email not in emails_ativos:
            stats["fora_de_escopo"] += 1
            continue
 
        data_iso = r.get("data_inicio")
        try:
            dia, semana = dia_e_semana(data_iso)
        except (TypeError, ValueError):
            stats["sem_data"] += 1
            logging.warning("Registro id=%s com data inválida: %s", r.get("id"), data_iso)
            continue
 
        chave = (email, r.get("nome_sdr", email), r.get("time", "DESCONHECIDO"), dia, semana)
        agregados[chave]["total_chamadas"] += 1
        if r.get("status") == "atendida":
            agregados[chave]["atendidas"] += 1
        agregados[chave]["duracao_falada_total"] += r.get("duracao_falada_segundos", 0) or 0
        agregados[chave]["duracao_total"] += r.get("duracao_segundos", 0) or 0
        stats["considerados"] += 1
 
    logging.info(
        "Agregação: %d chamadas consideradas | %d fora de escopo | %d sem data válida",
        stats["considerados"], stats["fora_de_escopo"], stats["sem_data"]
    )
    return agregados, stats
 
 
# ==============================================================================
# 5. GRAVAÇÃO (CSV para o PowerBI)
# ==============================================================================
 
def gravar_csv(agregados):
    """
    Fallback 5: escrita atômica (.tmp -> os.replace), mesmo padrão dos
    scripts anteriores - o PowerBI nunca vai ler um CSV pela metade.
 
    Fallback 6: divisão por zero protegida - se total_chamadas for 0 em
    algum agrupamento (não deveria acontecer, mas defensivo), taxa vira 0
    em vez de derrubar o script com ZeroDivisionError.
    """
    os.makedirs(PASTA_SAIDA, exist_ok=True)
    caminho_final = os.path.join(PASTA_SAIDA, "metricas_semanais_sdr.csv")
    caminho_tmp = caminho_final + ".tmp"
 
    linhas = []
    for (email, nome, time_nome, dia, semana), dados in agregados.items():
        total = dados["total_chamadas"]
        atendidas = dados["atendidas"]
        taxa_atendimento = round(atendidas / total, 4) if total > 0 else 0
        tempo_medio_falado = round(dados["duracao_falada_total"] / total, 1) if total > 0 else 0
 
        linhas.append({
            "dia": dia,
            "semana": semana,
            "time": time_nome,
            "nome_sdr": nome,
            "email_sdr": email,
            "total_chamadas": total,
            "atendidas": atendidas,
            "taxa_atendimento": taxa_atendimento,
            "tempo_medio_falado_segundos": tempo_medio_falado,
            "duracao_falada_total_segundos": dados["duracao_falada_total"],
            "duracao_total_segundos": dados["duracao_total"],
        })
 
    linhas.sort(key=lambda x: (x["dia"], x["time"], x["nome_sdr"]))
 
    with open(caminho_tmp, "w", newline="", encoding="utf-8-sig") as f:
        campos = ["dia", "semana", "time", "nome_sdr", "email_sdr", "total_chamadas", "atendidas",
                  "taxa_atendimento", "tempo_medio_falado_segundos",
                  "duracao_falada_total_segundos", "duracao_total_segundos"]
        writer = csv.DictWriter(f, fieldnames=campos, delimiter=";")
        writer.writeheader()
        writer.writerows(linhas)
 
    os.replace(caminho_tmp, caminho_final)
    logging.info("Gravado %s (%d linhas).", caminho_final, len(linhas))
    return caminho_final, len(linhas)
 
 
# ==============================================================================
# 6. EXECUÇÃO
# ==============================================================================
 
def main():
    configurar_logging()
    logging.info("Iniciando agregação semanal por SDR.")
 
    emails_ativos = carregar_dim_ramal()
    registros = carregar_registros_validados()
    agregados, stats = agregar(registros, emails_ativos)
 
    if not agregados:
        print("⚠️  Nenhum registro dentro do escopo (dim_ramal ativo) foi encontrado. Nada gravado.")
        return
 
    caminho_final, total_linhas = gravar_csv(agregados)
 
    dias = sorted(set(k[3] for k in agregados.keys()))
    semanas = sorted(set(k[4] for k in agregados.keys()))
    times = sorted(set(k[2] for k in agregados.keys()))
 
    print("\n" + "=" * 50)
    print("RESUMO DA AGREGAÇÃO DIÁRIA")
    print("=" * 50)
    print(f"Chamadas consideradas (dentro do escopo): {stats['considerados']}")
    print(f"Chamadas fora de escopo (fora do dim_ramal ativo): {stats['fora_de_escopo']}")
    print(f"Chamadas com data inválida: {stats['sem_data']}")
    print(f"Linhas geradas (pessoa x dia): {total_linhas}")
    print(f"Dias cobertos: {dias[0]} a {dias[-1]} ({len(dias)} dias)")
    print(f"Semanas cobertas: {', '.join(semanas)}")
    print(f"Times no escopo: {', '.join(times)}")
    print(f"\nArquivo gerado: {caminho_final}")
    print("=" * 50)
 
 
if __name__ == "__main__":
    main()