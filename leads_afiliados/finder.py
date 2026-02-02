import pandas as pd
import requests
from bs4 import BeautifulSoup
import re
import time
from urllib.parse import urlparse

# --- CONFIGURAÇÃO ---
INPUT_FILE = r"C:\Users\victor.henrique\Desktop\testes\leads_afiliados\output_testes\leads_agencias_pme_validados3.csv"
OUTPUT_FILE = r"C:\Users\victor.henrique\Desktop\testes\leads_afiliados\output_testes\leads_agencias_pme_consolidados3.csv"

# Regex para telefones brasileiros
PHONE_REGEX = r'(?:\(?([1-9][0-9])\)?\s?)?(?:((?:9\d|[2-9])\d{3})[\-\.\s]?(\d{4}))'

# --- LISTA NEGRA (BLACKLIST) ---
# Domínios que serão ignorados imediatamente
DOMAIN_BLACKLIST = [
    'nuvemshop.com.br',
    'lojaintegrada.com.br',
    'vtex.com',
    'shopify.com',
    'woocommerce.com',
    'wordpress.org',
    'reclameaqui.com.br',
    'linkedin.com',
    'glassdoor.com.br',
    'infojobs.com.br',
    'facebook.com',
    'instagram.com',
    'youtube.com',
    'google.com',
    'mercadolivre.com.br',
    'shopee.com.br',
    'artvostok.com.br',
    'fortalmarketing.com.br',
    'codea.com.br',
    'trinetdigital.com.br',
    'agencia.upnext.com.br',
    'lojavirtualbm.com.br',
    'ideiavertical.com.br',
    'bmwebmarketing.com.br',
    'jclecommerce.com',
    'store.omie.com.br',
    'dombei.com.br',
    'droopi.com.br',
    'andrewebsite.com',
    'virtualiti.com.br',
    'pushecommerce.com.br',
    'agenciar8.com.br',
    'sete.digital',
    'softcommerce.com.br',
    'seriea.digital',
    'wake.tech',
    'ainah.com.br',
    'cloudtivemarketing.com.br',
    'nevengroup.com',
    'benova.ag',
    'intergate.net.br',
    'trezo.com.br',
    'b8one.com',
    'g4educacao.com',
    'shipay.com.br',
    'mercadoeconsumo.com.br',
    'qualitydigital.global',
    'plugar.me',
    'tunapagamentos.com.br',
    'ecommerce2u.com.br',
    'annconsultoria.com.br',
    'polivision.com.br',
    'contadorindependente.com.br',
    'onbidigital.com.br',
    'bmcconsultoria.com.br',
    'jirehconsultoria.com.br',
    'elitecommerce.com.br',
    'zionlab.com.br',
    'ecomlovers.com',
    'truethemes.net',
    'dooca.com.br',
    'blog.turbopartners.com.br',
    'conectaads.com.br',
    'himmelcorp.com.br',
    'upmarketplaces.com.br',
    'ecomconsult.com.br',
    'pg.universidademarketplaces.com.br',
    'gobots.ai',
    'ecomlabs.com.br',
    'litextension.com',
    'ecommercebrasil.com.br',
    'agenciaeplus.com.br',
    'nacao.digital',
    'wehsoft.com',
    'support.stripe.com',
    'mobilizei.com.br',
    'betalabs.com.br',
    'climba.com.br',
    'crpmango.com.br',
    'lojasvirtuaisesites.com.br',
    'geotab.com',
    'emasistemas.com.br',
    'infovelox.com.br',
    'business.booking.com',
    'memedigital.com.br',
    'triwi.com.br',
    'boria.com.br',
    'pilulacriativa.marketing',
    'indexago.com.br',
    'formiga.digital',
    'totalmedcare.com.br',
    'hoogli.com.br',
    'tribecadigital.com.br',
    'gearseo.com.br',
    'focodigitalpme.com.br',
    'certificadodigital.prodesp.sp.gov.br',
    'labgrowth.com.br',
    'ohub.com.br',
    'criacaodesiteexpert.com.br',
    'ater.com.br',
    'fticonsulting.com',
    'nogalcontabilidade.com.br',
    'contabilidadeemsantoamaro.com.br',
    'integrationconsulting.com',
    'fabio-silva.com',
    'ecfconsultoria.com.br',
    'aceleravix.com.br',
    'elefef.com.br',
    'performaup.com.br',
    'ecommerceexplosivo.com.br',
    'consultoriaf5.com',
    'b2bmais.com',
    'agsaopaulo.com.br',
    'assessoriamarketplaces.com.br',
    'monvatti.com.br',
    'komit.com.br',
]

def extract_contacts(url):
    """
    Entra no site e busca telefones e whatsapps, respeitando a Blacklist.
    """
    
    # 1. VERIFICAÇÃO DE BLACKLIST
    try:
        domain = urlparse(url).netloc.lower()
        # Se o domínio tiver qualquer trecho da blacklist
        for blocked in DOMAIN_BLACKLIST:
            if blocked in domain:
                return {'Status': 'SKIPPED_BLACKLIST'}
    except:
        return {'Status': 'ERROR_URL'}

    contacts = {
        'Status': 'OK',
        'Telefones': set(),
        'WhatsApp': set(),
        'Emails': set()
    }
    
    # 2. CONEXÃO
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'}
        response = requests.get(url, timeout=15, headers=headers)
        
        if response.status_code != 200:
            return {'Status': f'ERROR_{response.status_code}'}

        soup = BeautifulSoup(response.text, 'html.parser')

        # 3. EXTRAÇÃO VIA LINKS (HREF)
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Telefones (tel:)
            if href.startswith('tel:'):
                clean_phone = href.replace('tel:', '').strip()
                contacts['Telefones'].add(clean_phone)
            
            # WhatsApp (api ou wa.me)
            if 'whatsapp.com' in href or 'wa.me' in href:
                # Tenta limpar o link para salvar algo mais curto se possível
                contacts['WhatsApp'].add(href)
            
            # Emails (mailto:)
            if href.startswith('mailto:'):
                contacts['Emails'].add(href.replace('mailto:', '').split('?')[0])

        # 4. EXTRAÇÃO VIA TEXTO (REGEX)
        text_content = soup.get_text()
        matches = re.findall(PHONE_REGEX, text_content)
        
        for match in matches:
            ddd, parte1, parte2 = match
            if ddd and parte1 and parte2:
                # Evita capturar anos (2020-2025) como telefone
                if not (parte1.startswith('202') and len(parte1) == 4):
                    formatted = f"({ddd}) {parte1}-{parte2}"
                    contacts['Telefones'].add(formatted)

    except Exception as e:
        return {'Status': 'ERROR_CONNECTION'}

    return contacts

# --- EXECUÇÃO ---
print("--- INICIANDO MINERAÇÃO DE CONTATOS ---")
try:
    df = pd.read_csv(INPUT_FILE)
except FileNotFoundError:
    print(f"❌ Arquivo '{INPUT_FILE}' não encontrado.")
    exit()

# Prepara colunas
df['Status_Scan'] = ""
df['Telefones'] = ""
df['WhatsApp'] = ""
df['Emails'] = ""

total_sites = len(df)
print(f"Alvos carregados: {total_sites}")

for index, row in df.iterrows():
    url = row['Link']
    
    # Feedback visual simples
    print(f"[{index+1}/{total_sites}] ", end="")
    
    data = extract_contacts(url)
    
    # Salva o status (para você saber quem foi bloqueado ou deu erro)
    status = data.get('Status', 'UNKNOWN')
    df.at[index, 'Status_Scan'] = status
    
    if status == 'OK':
        phones = ", ".join(data['Telefones'])
        whats = ", ".join(data['WhatsApp'])
        emails = ", ".join(data['Emails'])
        
        df.at[index, 'Telefones'] = phones
        df.at[index, 'WhatsApp'] = whats
        df.at[index, 'Emails'] = emails
        
        if phones or whats:
            print(f"✅ Contatos extraídos: {url}")
        else:
            print(f"⚠️ Sem contatos visíveis: {url}")
            
    elif status == 'SKIPPED_BLACKLIST':
        print(f"🚫 Blacklist (Ignorado): {url}")
        
    else:
        print(f"❌ Erro de conexão: {url}")

# --- SALVAMENTO ---
df.to_csv(OUTPUT_FILE, index=False)
print("\n" + "="*40)
print(f"Processo finalizado!")
print(f"Arquivo salvo em: {OUTPUT_FILE}")
print("="*40)