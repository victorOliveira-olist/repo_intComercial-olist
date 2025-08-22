import pandas as pd
import requests
from concurrent.futures import ThreadPoolExecutor, as_completed
from tqdm import tqdm

# Carrega seus dados
df_raw = pd.read_csv(r'C:\Users\victor.henrique\OneDrive\Enriquecimento\bases\baseMeli_tratada.csv', low_memory=False)
df_links = df_raw[['Vendedor', 'Link Lojista']].copy()

# Função para verificar status do link
def verifica_link(url):
    try:
        response = requests.get(url, timeout=10)
        return response.status_code
    except Exception as e:
        return str(e)

# Lista de links
links = df_links['Link Lojista'].tolist()

# Armazena os resultados
resultados = []

# Quantidade de threads (ideal: 100–300)
MAX_THREADS = 200

with ThreadPoolExecutor(max_workers=MAX_THREADS) as executor:
    # Mapeia os links para execução paralela
    futuros = {executor.submit(verifica_link, link): link for link in links}

    for futuro in tqdm(as_completed(futuros), total=len(links), desc="Verificando links"):
        link = futuros[futuro]
        try:
            status = futuro.result()
        except Exception as e:
            status = str(e)
        resultados.append(status)

# Adiciona os status ao dataframe
df_links['status_link'] = resultados

# Salva em CSV
df_links.to_csv('resultado_links.csv', index=False)
