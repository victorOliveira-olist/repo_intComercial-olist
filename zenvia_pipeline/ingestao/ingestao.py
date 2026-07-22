"""
Ingestão de métricas de chamadas - API Zenvia (voice-api)

Consome /chamada/relatorio, cruza com dim_ramal.json (email -> time/nome/ativo)
e grava um raw_archive particionado por dia, pronto para o próximo passo
do pipeline (valida_archive_output.py).

Não baixa áudio - foco é métrica estruturada (duração, status, tempo de espera etc).
"""

import requests
import os
import json
import time
import logging
from datetime import datetime, timedelta
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Carrega variáveis do arquivo .env (se existir) para dentro de os.environ.
# Se python-dotenv não estiver instalado, segue sem quebrar - nesse caso
# a variável ZENVIA_TOKEN precisa vir de outra forma (ex: variável do SO).
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==============================================================================
# 1. CONFIGURAÇÃO
# ==============================================================================

# Fallback 1: token nunca hardcoded - vem de variável de ambiente.
# Se não existir, o script para imediatamente com uma mensagem clara,
# em vez de rodar e falhar com erro 401 confuso lá na frente.
TOKEN_ZENVIA = os.environ.get("ZENVIA_TOKEN")

PASTA_RAW = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\raw_archives\raw_ingestao"
PASTA_LOG = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\logs\log_ingestao"
CAMINHO_DIM_RAMAL = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\dim_ramal\dim_ramal.json"

TIMEOUT_API = (10, 30)  # (connect, read) em segundos
LIMITE_POR_PAGINA = 200

LOG_FILE = os.path.join(PASTA_LOG, "ingestao_metricas.log")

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
            logging.StreamHandler()  # também mostra no terminal
        ]
    )


def criar_sessao():
    """
    Fallback 2: sessão HTTP com retry automático.
    Erros transitórios (rate limit, instabilidade momentânea do servidor)
    não devem derrubar o pipeline inteiro - a sessão tenta de novo sozinha
    com espera crescente antes de desistir.
    """
    session = requests.Session()
    retry = Retry(
        total=4,
        backoff_factor=1.5,  # espera: 0s, 1.5s, 3s, 6s, 12s
        status_forcelist=(429, 500, 502, 503, 504),
        allowed_methods=("GET", "HEAD"),
        raise_on_status=False,
    )
    adapter = HTTPAdapter(max_retries=retry)
    session.mount("https://", adapter)
    session.mount("http://", adapter)
    return session


# ==============================================================================
# 3. DIM_RAMAL
# ==============================================================================

def carregar_dim_ramal(caminho=CAMINHO_DIM_RAMAL):
    """
    Fallback 3: se o arquivo não existir ou tiver JSON inválido, o script
    para ANTES de gastar chamadas de API - não faz sentido consumir a Zenvia
    para depois descobrir que não dá pra mapear ninguém a um time.
    """
    if not os.path.exists(caminho):
        logging.critical("dim_ramal.json não encontrado em '%s'. Abortando.", caminho)
        raise SystemExit(f"ERRO: {caminho} não encontrado. Rode gerar_dim_ramal.py ou crie o arquivo manualmente.")

    try:
        with open(caminho, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except json.JSONDecodeError as e:
        logging.critical("dim_ramal.json com JSON inválido: %s", e)
        raise SystemExit(f"ERRO: dim_ramal.json malformado - {e}. Valide em jsonlint.com antes de rodar novamente.")

    email_para_info = {}
    for time_nome, info in dados.items():
        for sdr in info.get("sdrs", []):
            email = (sdr.get("email") or "").strip().lower()
            if not email:
                continue
            email_para_info[email] = {
                "time": time_nome,
                "nome": sdr.get("nome", ""),
                "ativo": sdr.get("ativo", True)
            }

    logging.info("dim_ramal.json carregado: %d times, %d SDRs mapeados.",
                 len(dados), len(email_para_info))
    return email_para_info


# ==============================================================================
# 4. EXTRAÇÃO DE CAMPOS DA CHAMADA
# ==============================================================================

def extrair_email_sdr(chamada):
    """
    Fallback 4: leitura defensiva do email, tolerando qualquer nível
    None/ausente na estrutura aninhada (origem -> ramal -> login).
    Evita KeyError/AttributeError no meio do processamento de uma página.
    """
    origem = chamada.get("origem") or {}
    ramal = origem.get("ramal") or {}
    login = ramal.get("login")
    return (login or "").strip().lower() or None


def montar_registro(chamada, dim_ramal, stats):
    """
    Monta uma linha estruturada da chamada, já enriquecida com time/nome.
    Nunca descarta uma chamada por falta de mapeamento - marca como
    'não mapeado' para o problema aparecer no dashboard em vez de sumir.

    IMPORTANTE: o schema real da API aninha os dados de resultado da ligação
    dentro de 'destino' (status, duração, preço) - não na raiz da chamada
    nem em 'origem'. 'origem' só carrega os dados de quem fez a ligação
    (o ramal/SDR). Confirmado via diagnostico_api.py em 2026-07-14.
    """
    call_id = chamada.get("id")

    # Fallback 5: chamada sem ID é inutilizável (não dá pra deduplicar
    # nem rastrear) - descarta só essa linha e loga, não trava o restante.
    if call_id is None:
        stats["sem_id"] += 1
        logging.warning("Chamada sem 'id' no payload: %s", chamada)
        return None

    email_sdr = extrair_email_sdr(chamada)
    info_sdr = dim_ramal.get(email_sdr) if email_sdr else None

    if info_sdr is None:
        stats["nao_mapeados"].add(email_sdr or "SEM_EMAIL")
        time_nome = "NAO_MAPEADO"
        nome_sdr = email_sdr or "desconhecido"
    else:
        time_nome = info_sdr["time"]
        nome_sdr = info_sdr["nome"]
        if not info_sdr["ativo"]:
            stats["inativos"] += 1

    # Fallback 11: 'destino' ausente/nulo não deve quebrar o script -
    # nesse caso a chamada é registrada com valores zerados/None em vez
    # de lançar exceção, e fica marcada para investigação manual.
    destino = chamada.get("destino") or {}
    if not destino:
        stats["sem_destino"] += 1
        logging.warning("Chamada id=%s sem bloco 'destino'.", call_id)

    return {
        "id": call_id,
        "email_sdr": email_sdr,
        "nome_sdr": nome_sdr,
        "time": time_nome,
        "data_inicio": chamada.get("data_criacao"),
        "status": destino.get("status"),
        "status_geral": chamada.get("status_geral"),
        "atendida": destino.get("status") == "atendida",
        "duracao_segundos": destino.get("duracao_segundos", 0),
        "duracao_falada_segundos": destino.get("duracao_falada_segundos", 0),
        "duracao_cobrada_segundos": destino.get("duracao_cobrada_segundos", 0),
        "preco": destino.get("preco", 0),
        "numero_destino": destino.get("numero"),
        "motivo_desconexao": destino.get("motivo_desconexao"),
    }


# ==============================================================================
# 5. CONSUMO DA API (paginado, com fallback de erro por página)
# ==============================================================================

def buscar_pagina(session, headers, params):
    """
    Fallback 6: qualquer falha de rede, status != 200 ou JSON inválido
    é isolada aqui e retorna None - quem chama decide se para o dia
    inteiro ou só pula a página. Nenhuma exceção sobe crua.
    """
    try:
        response = session.get(
            "https://voice-api.zenvia.com/chamada/relatorio",
            headers=headers, params=params, timeout=TIMEOUT_API
        )
    except requests.exceptions.RequestException as e:
        logging.error("Falha de rede na API (pos=%s): %s", params.get("posicao"), e)
        return None

    if response.status_code != 200:
        logging.error("API retornou status %s (pos=%s): %s",
                       response.status_code, params.get("posicao"), response.text[:300])
        return None

    try:
        return response.json()
    except ValueError as e:
        logging.error("JSON inválido da API (pos=%s): %s", params.get("posicao"), e)
        return None


def processar_dia(session, headers, dim_ramal, data_str, stats):
    """
    Processa um único dia (data_str no formato YYYY-MM-DD), paginando
    até esgotar os registros.
    """
    ini_iso = f"{data_str}T00:00:00"
    fim_iso = f"{data_str}T23:59:59"
    posicao = 0
    registros_dia = []

    # Fallback 7: limite de tentativas de páginas vazias/com erro seguidas -
    # evita loop infinito se a API começar a devolver erro de forma persistente
    # sem nunca disparar uma exceção clara.
    falhas_consecutivas = 0
    MAX_FALHAS_CONSECUTIVAS = 3

    while True:
        params = {
            "data_inicio": ini_iso,
            "data_fim": fim_iso,
            "limite": LIMITE_POR_PAGINA,
            "posicao": posicao
        }

        resultado = buscar_pagina(session, headers, params)

        if resultado is None:
            falhas_consecutivas += 1
            stats["paginas_com_erro"] += 1
            if falhas_consecutivas >= MAX_FALHAS_CONSECUTIVAS:
                logging.error("Abortando dia %s: %d falhas consecutivas de página.",
                               data_str, falhas_consecutivas)
                break
            time.sleep(2 * falhas_consecutivas)  # backoff simples antes de tentar de novo
            continue

        falhas_consecutivas = 0
        lista_chamadas = (resultado.get("dados") or {}).get("relatorio") or []

        if not lista_chamadas:
            break

        for chamada in lista_chamadas:
            registro = montar_registro(chamada, dim_ramal, stats)
            if registro:
                registros_dia.append(registro)
                stats["processados"] += 1

        if len(lista_chamadas) < LIMITE_POR_PAGINA:
            break

        posicao += LIMITE_POR_PAGINA
        time.sleep(0.3)  # respeita rate limit da API

    return registros_dia


# ==============================================================================
# 6. GRAVAÇÃO (raw_archive particionado por dia, idempotente)
# ==============================================================================

def gravar_raw_archive(registros_dia, data_str):
    """
    Fallback 8: um arquivo por dia, agrupado numa subpasta por mês
    (raw_archive/AAAA-MM/chamadas_AAAA-MM-DD.json). Isso facilita navegar
    o histórico, arquivar/compactar meses fechados, e mantém cada pasta
    com um volume gerenciável de arquivos em vez de tudo solto numa raiz.

    Fallback 9: escreve em arquivo temporário e só troca pelo definitivo no
    final (os.replace é atômico) - evita arquivo corrompido/pela metade se
    o processo cair no meio da escrita.
    """
    ano_mes = data_str[:7]  # "2026-07-13" -> "2026-07"
    pasta_mes = os.path.join(PASTA_RAW, ano_mes)
    os.makedirs(pasta_mes, exist_ok=True)

    caminho_final = os.path.join(pasta_mes, f"chamadas_{data_str}.json")
    caminho_tmp = caminho_final + ".tmp"

    with open(caminho_tmp, "w", encoding="utf-8") as f:
        json.dump(registros_dia, f, ensure_ascii=False, indent=2)

    os.replace(caminho_tmp, caminho_final)
    logging.info("Gravado %s (%d registros).", caminho_final, len(registros_dia))


# ==============================================================================
# 7. EXECUÇÃO
# ==============================================================================

def gerar_dias(data_inicio, data_fim):
    dia = data_inicio
    while dia <= data_fim:
        yield dia.strftime("%Y-%m-%d")
        dia += timedelta(days=1)


def main(data_inicio_str, data_fim_str):
    configurar_logging()

    # Fallback 1 (continuação): valida token antes de qualquer outra coisa
    if not TOKEN_ZENVIA:
        logging.critical("Variável de ambiente ZENVIA_TOKEN não definida. Abortando.")
        raise SystemExit("ERRO: defina a variável de ambiente ZENVIA_TOKEN antes de rodar.")

    dim_ramal = carregar_dim_ramal()
    session = criar_sessao()
    headers = {"Access-Token": TOKEN_ZENVIA, "Content-Type": "application/json"}

    data_inicio = datetime.strptime(data_inicio_str, "%Y-%m-%d")
    data_fim = datetime.strptime(data_fim_str, "%Y-%m-%d")

    stats = {
        "processados": 0,
        "sem_id": 0,
        "sem_destino": 0,
        "inativos": 0,
        "paginas_com_erro": 0,
        "nao_mapeados": set(),
    }

    logging.info("Iniciando ingestão de %s a %s", data_inicio_str, data_fim_str)

    for data_str in gerar_dias(data_inicio, data_fim):
        logging.info("Processando dia %s", data_str)
        registros_dia = processar_dia(session, headers, dim_ramal, data_str, stats)
        gravar_raw_archive(registros_dia, data_str)

    # Fallback 10: resumo final sempre impresso, mesmo que tudo tenha dado
    # certo - é o jeito da pessoa perceber problemas sem precisar abrir o log.
    print("\n" + "=" * 50)
    print("RESUMO DA INGESTÃO")
    print("=" * 50)
    print(f"Chamadas processadas:     {stats['processados']}")
    print(f"Chamadas sem ID (desc.):  {stats['sem_id']}")
    print(f"Chamadas sem 'destino':   {stats['sem_destino']}")
    print(f"SDRs inativos (mantidos): {stats['inativos']}")
    print(f"Páginas com erro:         {stats['paginas_com_erro']}")
    if stats["nao_mapeados"]:
        print(f"⚠️  E-mails não mapeados em dim_ramal.json ({len(stats['nao_mapeados'])}):")
        for email in sorted(stats["nao_mapeados"]):
            print(f"   - {email}")
    print("=" * 50)

    logging.info("Ingestão finalizada. Resumo: processados=%d sem_id=%d nao_mapeados=%d paginas_com_erro=%d",
                 stats["processados"], stats["sem_id"], len(stats["nao_mapeados"]), stats["paginas_com_erro"])


if __name__ == "__main__":
    # Ajuste o período conforme necessário, ou receba via argparse/env depois.
    DATA_INICIO = "2026-01-01"
    DATA_FIM = "2026-07-13"
    main(DATA_INICIO, DATA_FIM)