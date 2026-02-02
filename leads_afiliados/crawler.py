import requests
import pandas as pd
import time

# --- CONFIGURAÇÃO ---
API_KEY = '' # chave do projeto 
SEARCH_ENGINE_ID = ''

# Queries Estratégicas para Agências PME e Consultores Técnicos
queries = [
    # Parceiros de Plataforma (Alta Aderência)
    "agência parceira nuvemshop especialista",
    "consultor certificado nuvemshop",
    "agência parceira tray implementação",
    "especialista vtex pequenas empresas",

    # Perfil Técnico (Alta Retenção)
    "consultoria implantação bling",
    "assessoria mercado livre platinum",
    "fazemos implantação de ERP",
    "serviço de implantação de Ecommerce",
    "Consultoria em ERP",
    "Parceiro do seu Ecommerce",
    "consultoria para PMEs",
    
    # Termos de "Serviço" (Mão na Massa)
    "migração de plataforma e-commerce",
    "setup de loja virtual pme",
    "gestão de marketplace para pequenas empresas",
    "consultoria de marketplaces",
    "Consultoria para Ecommerce",
]

def google_search(query, api_key, cse_id, num_pages=1):
    results = []
    
    # Adicionamos filtros negativos na query para limpar o lixo
    # -vagas: Tira sites de emprego
    # -reclameaqui: Tira reclamações
    full_query = f"{query} -vagas -emprego -reclameaqui"
    
    for page in range(num_pages):
        start_index = (page * 50) + 1
        url = f"https://www.googleapis.com/customsearch/v1?key={api_key}&cx={cse_id}&q={full_query}&start={start_index}"
        
        try:
            response = requests.get(url)
            data = response.json()
            
            # --- DEBUG: Ver o que está acontecendo ---
            if response.status_code != 200:
                print(f"ERRO API ({response.status_code}): {data}")
                break
            # -----------------------------------------

            if 'items' in data:
                for item in data['items']:
                    results.append({
                        'Categoria_Busca': query,
                        'Titulo': item.get('title'),
                        'Link': item.get('link'),
                        'Snippet': item.get('snippet')
                    })
            else:
                # Se for 200 mas não tiver items, pode ser que a busca não achou nada mesmo
                # ou a paginação excedeu o limite (limitado a 100 resultados pela API free)
                if "searchInformation" in data and data["searchInformation"].get("totalResults") == "0":
                     print(f"Nenhum resultado encontrado para: '{query}'")
                break
                
            time.sleep(1.5) 

        except Exception as e:
            print(f"Erro de execução: {e}")
            
    return results

# --- EXECUÇÃO ---
print(f"Iniciando busca por {len(queries)} termos estratégicos...")
all_leads = []

for query in queries:
    print(f"--> Buscando: {query}")
    leads = google_search(query, API_KEY, SEARCH_ENGINE_ID, num_pages=2) # 20 leads por termo
    all_leads.extend(leads)

# --- SALVANDO ---
if all_leads:
    df = pd.DataFrame(all_leads)
    df = df.drop_duplicates(subset=['Link'])
    
    # Caminho seguro (Raw String)
    filename = r"C:\Users\victor.henrique\Desktop\testes\leads_afiliados\output_testes\leads_agencias_pme_validados3.csv"
    
    # Encoding utf-8-sig para abrir com acentos corretos no Excel
    df.to_csv(filename, index=False, encoding='utf-8-sig')
    
    print(f"\n=============================================")
    print(f"SUCESSO! {len(df)} Agências/Consultores únicos encontrados.")
    print(f"Arquivo salvo em: {filename}")
    print(f"=============================================")
else:
    print("Nenhum resultado. Verifique as chaves.")