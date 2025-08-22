import pandas as pd
import requests
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm
import random
import os

# === CONFIGURAÇÕES ===
CSV_ENTRADA = r'C:\Users\victor.henrique\OneDrive\Enriquecimento\bases\baseMeli_tratada.csv'
CSV_SAIDA = r'C:\Users\victor.henrique\OneDrive\Enriquecimento\base_enriquecida\meliLinks_teste3'
COL_LINK = 'Link Lojista'
MAX_THREADS = 200  # Entre 100 e 300 geralmente é estável
TIMEOUT = 10  # segundos por request
DELAY_ENTRE_REQUESTS = (0.1, 0.3)  # segundos entre cada requisição (min, max)
CHECKPOINT_CADA_N = 5000  # salva resultado a cada N links
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36"

# === FUNÇÃO DE VERIFICAÇÃO ===
def verifica_link(url):
    try:
        headers = {'User-Agent': USER_AGENT}
        response = requests.get(url, headers=headers, timeout=TIMEOUT)
        time.sleep(random.uniform(*DELAY_ENTRE_REQUESTS))  # respeita intervalo aleatório
        return response.status_code
    except requests.exceptions.Timeout:
        return 'Timeout'
    except requests.exceptions.RequestException as e:
        return str(e)

# === CARREGAR BASE ===
df_raw = pd.read_csv(CSV_ENTRADA, low_memory=False)
df_links = df_raw[['Vendedor', COL_LINK]].copy()

# === PREPARA LISTA DE LINKS ===
links = df_links[COL_LINK].tolist()
status_list = []

# === MULTIPROCESSAMENTO COM CONTROLE ===
with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
    futuros = {executor.submit(verifica_link, link): idx for idx, link in enumerate(links)}

    for i, futuro in enumerate(tqdm(as_completed(futuros), total=len(links), desc="Verificando links")):
        idx = futuros[futuro]
        try:
            status = futuro.result()
        except Exception as e:
            status = str(e)

        status_list.append((idx, status))

        # Checkpoint automático
        if (i + 1) % CHECKPOINT_CADA_N == 0:
            # Atualiza DataFrame com resultados parciais
            for id_, s in status_list:
                df_links.at[id_, 'status_link'] = s
            df_links.to_csv(CSV_SAIDA, index=False)
            print(f"[Checkpoint salvo com {i + 1} links verificados]")
            status_list.clear()

# === FINALIZAÇÃO ===
# Salva qualquer dado restante
for id_, s in status_list:
    df_links.at[id_, 'status_link'] = s

df_links.to_csv(CSV_SAIDA, index=False)
print("✅ Finalizado e salvo:", CSV_SAIDA)
