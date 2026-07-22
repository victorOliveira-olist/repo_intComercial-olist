"""
Validação e consolidação do raw_archive - API Zenvia (voice-api)

Lê todos os chamadas_*.json de raw_archive/AAAA-MM/, deduplica por id,
valida schema, separa registros problemáticos e grava uma base limpa
em validated_archive/, pronta para o output_week.py agregar.
"""

import os
import json
import logging
from datetime import datetime
from collections import defaultdict

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ==============================================================================
# 1. CONFIGURAÇÃO
# ==============================================================================

# Use o MESMO PASTA_RAIZ configurado no ingestao.py e no gerar_dim_ramal.py
PASTA_RAIZ = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\valida_arquivo"

PASTA_RAW = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\raw_archives\raw_ingestao"
PASTA_VALIDADO = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\valida_arquivo\arquivos_validados"
PASTA_LOG = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\logs\log_valida"
CAMINHO_RELATORIO_PROBLEMAS = r"C:\Users\victor.henrique\Desktop\testes\zenvia_pipeline\logs\problemas_validado\relatorio_problemas.json"

LOG_FILE = os.path.join(PASTA_LOG, "validacao.log")

# Campos que TODO registro precisa ter, com o tipo esperado.
# Se faltar ou tiver tipo errado, o registro vai para "invalidos" em vez
# de entrar na base limpa - evita que o PowerBI quebre com dado inconsistente.
CAMPOS_OBRIGATORIOS = {
    "id": int,
    "email_sdr": (str, type(None)),
    "time": str,
    "data_inicio": (str, type(None)),
    "status": (str, type(None)),
    "duracao_segundos": (int, float),
    "duracao_falada_segundos": (int, float),
}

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
# 3. LEITURA DOS ARQUIVOS RAW
# ==============================================================================

def listar_arquivos_raw():
    """
    Fallback 1: se a pasta raw_archive não existir ainda, para com mensagem
    clara em vez de KeyError/FileNotFoundError genérico mais adiante.
    """
    if not os.path.isdir(PASTA_RAW):
        raise SystemExit(f"ERRO: pasta raw_archive não encontrada em '{PASTA_RAW}'. Rode a ingestão primeiro.")

    arquivos = []
    for pasta_mes in sorted(os.listdir(PASTA_RAW)):
        caminho_mes = os.path.join(PASTA_RAW, pasta_mes)
        if not os.path.isdir(caminho_mes):
            continue
        for nome_arquivo in sorted(os.listdir(caminho_mes)):
            if nome_arquivo.endswith(".json") and not nome_arquivo.endswith(".tmp"):
                arquivos.append(os.path.join(caminho_mes, nome_arquivo))

    logging.info("Encontrados %d arquivos raw para processar.", len(arquivos))
    return arquivos


def carregar_arquivo(caminho):
    """
    Fallback 2: um arquivo individual corrompido (JSON malformado, por
    exemplo por queda no meio da escrita antes do os.replace atômico
    existir, ou edição manual acidental) não derruba a validação inteira -
    só esse arquivo é pulado e reportado.
    """
    try:
        with open(caminho, "r", encoding="utf-8") as f:
            conteudo = json.load(f)
        if not isinstance(conteudo, list):
            logging.error("Arquivo %s não contém uma lista JSON. Pulando.", caminho)
            return []
        return conteudo
    except json.JSONDecodeError as e:
        logging.error("Arquivo %s com JSON inválido: %s. Pulando.", caminho, e)
        return []
    except OSError as e:
        logging.error("Falha ao ler %s: %s. Pulando.", caminho, e)
        return []


# ==============================================================================
# 4. VALIDAÇÃO DE SCHEMA
# ==============================================================================

def validar_registro(registro):
    """
    Retorna (True, None) se válido, ou (False, motivo) se inválido.
    Checa presença e tipo de cada campo obrigatório.
    """
    if not isinstance(registro, dict):
        return False, "registro não é um objeto JSON"

    for campo, tipo_esperado in CAMPOS_OBRIGATORIOS.items():
        if campo not in registro:
            return False, f"campo obrigatório ausente: {campo}"
        if not isinstance(registro[campo], tipo_esperado):
            return False, f"campo '{campo}' com tipo inválido: {type(registro[campo]).__name__}"

    return True, None


# ==============================================================================
# 5. CONSOLIDAÇÃO (dedup + separação de problemas)
# ==============================================================================

def consolidar(arquivos):
    """
    Fallback 3: deduplicação por id usando dict - se a mesma chamada
    aparecer em dois arquivos (reprocessamento manual, sobreposição de
    período), a última ocorrência lida vence e não gera linha duplicada
    nas métricas agregadas depois.
    """
    registros_por_id = {}  # dedup
    invalidos = []
    nao_mapeados = defaultdict(int)
    duplicados_count = 0

    for caminho in arquivos:
        registros = carregar_arquivo(caminho)
        for registro in registros:
            valido, motivo = validar_registro(registro)

            if not valido:
                invalidos.append({"registro": registro, "motivo": motivo, "arquivo": caminho})
                continue

            call_id = registro["id"]
            if call_id in registros_por_id:
                duplicados_count += 1

            registros_por_id[call_id] = registro

            if registro.get("time") == "NAO_MAPEADO":
                nao_mapeados[registro.get("email_sdr") or "SEM_EMAIL"] += 1

    logging.info(
        "Consolidação: %d válidos únicos | %d inválidos | %d duplicatas resolvidas | %d e-mails não mapeados",
        len(registros_por_id), len(invalidos), duplicados_count, len(nao_mapeados)
    )

    return list(registros_por_id.values()), invalidos, nao_mapeados, duplicados_count


# ==============================================================================
# 6. GRAVAÇÃO
# ==============================================================================

def agrupar_por_mes(registros_validos):
    """
    Fallback 4: se 'data_inicio' vier None ou em formato inesperado,
    o registro vai para um grupo 'SEM_DATA' em vez de quebrar o
    agrupamento - assim ele ainda aparece no relatório de problemas
    em vez de sumir silenciosamente.
    """
    por_mes = defaultdict(list)
    for registro in registros_validos:
        data_str = registro.get("data_inicio")
        try:
            ano_mes = datetime.fromisoformat(data_str).strftime("%Y-%m")
        except (TypeError, ValueError):
            ano_mes = "SEM_DATA"
        por_mes[ano_mes].append(registro)
    return por_mes


def gravar_validado(por_mes):
    """
    Fallback 5: escrita atômica (.tmp -> os.replace), mesmo padrão da
    ingestão, para nunca deixar um validated_archive pela metade se o
    processo cair no meio.
    """
    os.makedirs(PASTA_VALIDADO, exist_ok=True)
    for ano_mes, registros in por_mes.items():
        caminho_final = os.path.join(PASTA_VALIDADO, f"chamadas_validas_{ano_mes}.json")
        caminho_tmp = caminho_final + ".tmp"

        # Ordena por data para o arquivo ficar legível/diffável
        registros_ordenados = sorted(registros, key=lambda r: r.get("data_inicio") or "")

        with open(caminho_tmp, "w", encoding="utf-8") as f:
            json.dump(registros_ordenados, f, ensure_ascii=False, indent=2)

        os.replace(caminho_tmp, caminho_final)
        logging.info("Gravado %s (%d registros).", caminho_final, len(registros))


def gravar_relatorio_problemas(invalidos, nao_mapeados, duplicados_count):
    """
    Fallback 6: problemas ficam registrados em arquivo próprio, sempre
    sobrescrito a cada execução (reflete o estado atual, não acumula
    lixo histórico) - fica fácil de consultar sem abrir o log inteiro.
    """
    relatorio = {
        "gerado_em": datetime.now().isoformat(),
        "total_invalidos": len(invalidos),
        "total_duplicatas_resolvidas": duplicados_count,
        "emails_nao_mapeados": dict(sorted(nao_mapeados.items(), key=lambda x: -x[1])),
        "amostra_invalidos": invalidos[:20],  # amostra, não a lista inteira, pra não ficar gigante
    }

    os.makedirs(os.path.dirname(CAMINHO_RELATORIO_PROBLEMAS), exist_ok=True)
    with open(CAMINHO_RELATORIO_PROBLEMAS, "w", encoding="utf-8") as f:
        json.dump(relatorio, f, ensure_ascii=False, indent=2)

    logging.info("Relatório de problemas gravado em %s", CAMINHO_RELATORIO_PROBLEMAS)


# ==============================================================================
# 7. EXECUÇÃO
# ==============================================================================

def main():
    configurar_logging()
    logging.info("Iniciando validação do raw_archive.")

    arquivos = listar_arquivos_raw()
    if not arquivos:
        logging.warning("Nenhum arquivo encontrado em raw_archive. Nada a validar.")
        print("⚠️  Nenhum arquivo raw encontrado. Rode a ingestão primeiro.")
        return

    registros_validos, invalidos, nao_mapeados, duplicados_count = consolidar(arquivos)
    por_mes = agrupar_por_mes(registros_validos)

    gravar_validado(por_mes)
    gravar_relatorio_problemas(invalidos, nao_mapeados, duplicados_count)

    total_nao_mapeados_registros = sum(nao_mapeados.values())

    print("\n" + "=" * 50)
    print("RESUMO DA VALIDAÇÃO")
    print("=" * 50)
    print(f"Arquivos raw lidos:            {len(arquivos)}")
    print(f"Registros válidos únicos:      {len(registros_validos)}")
    print(f"Duplicatas resolvidas:         {duplicados_count}")
    print(f"Registros inválidos (schema):  {len(invalidos)}")
    print(f"Chamadas com time NAO_MAPEADO: {total_nao_mapeados_registros} ({len(nao_mapeados)} e-mails distintos)")
    if nao_mapeados:
        print("⚠️  E-mails não mapeados (top 10 por volume):")
        for email, qtd in sorted(nao_mapeados.items(), key=lambda x: -x[1])[:10]:
            print(f"   - {email}: {qtd} chamadas")
    print(f"\nMeses gravados: {', '.join(sorted(por_mes.keys()))}")
    print(f"Relatório completo de problemas: {CAMINHO_RELATORIO_PROBLEMAS}")
    print("=" * 50)


if __name__ == "__main__":
    main()