import pandas as pd
import requests
from tqdm import tqdm

path = r'C:\Users\victor.henrique\OneDrive\Enriquecimento\bases\Base Meli - 24_07  - Export Leads Meli.csv'
df_raw = pd.read_csv(path, low_memory=False)
df_links = df_raw[['Vendedor', 'Link Lojista']].copy()

# Define a função fora do loop
def verifica_link(url):
    try:
        response = requests.get(url, timeout=10)
        return response.status_code
    except Exception as e:
        return str(e)

# Aplica a função com barra de progresso
tqdm.pandas(desc="Verificando links")
df_links['status_link'] = df_links['Link Lojista'].progress_apply(verifica_link)

df_links.to_csv(r'C:\Users\victor.henrique\OneDrive\Enriquecimento\base_enriquecida\links_validados.csv')