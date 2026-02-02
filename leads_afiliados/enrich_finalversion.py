import pandas as pd
from urllib.parse import urlparse
import re

# --- CONFIGURAÇÃO ---
# Arquivo de entrada: O arquivo que saiu do script de mineração de contatos
INPUT_FILE = r"C:\Users\victor.henrique\Desktop\testes\leads_afiliados\output_testes\leads_agencias_pme_consolidados3.csv" 

# Arquivo de saída: A lista final limpa para o time comercial
OUTPUT_FILE = r"C:\Users\victor.henrique\Desktop\testes\leads_afiliados\output_testes\leads_agencias_pme_prospeccao3.csv"

# --- BLACKLIST EXPANDIDA (Filtro de Segurança) ---
BLACKLIST_TERMS = [
    'nuvemshop', 'lojaintegrada', 'vtex', 'shopify', 'woocommerce', 'wordpress',
    'magento', 'tray', 'bling', 'tiny', 'rdstation', 'rockcontent', 'hostgator',
    'locaweb', 'hostinger', 'godaddy', 'registro.br', 'reclameaqui', 'linkedin',
    'facebook', 'instagram', 'youtube', 'glassdoor', 'infojobs', 'catho',
    'uol', 'terra', 'globo', 'exame', 'sebrae', 'medium', 'wix', 'google',
    'mercadolivre', 'shopee', 'amazon', 'wikipedia',    'nuvemshop.com.br',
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
    'sebrae.com.br',
    'sebrae'
]

def extract_root_url(url):
    """
    Limpa a URL deixando apenas a raiz.
    Ex: https://agencia.com.br/contato -> https://agencia.com.br
    """
    try:
        if not isinstance(url, str): return ""
        # Adiciona protocolo se faltar para o urlparse não falhar
        if not url.startswith('http'): url = 'http://' + url
            
        parsed = urlparse(url)
        # Reconstrói: Esquema + Dominio
        return f"{parsed.scheme}://{parsed.netloc}"
    except:
        return url

def get_clean_domain_text(url):
    """Extrai texto do domínio para checar blacklist"""
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if domain.startswith('www.'): domain = domain[4:]
        return domain
    except:
        return ""

def is_blacklisted(url):
    """Verifica se o domínio raiz contém termos proibidos"""
    domain = get_clean_domain_text(url)
    if not domain: return True
    for term in BLACKLIST_TERMS:
        if term in domain: return True
    return False

def normalize_phone_for_dedup(phone_str):
    """Remove caracteres não numéricos para comparação"""
    if not isinstance(phone_str, str): return ""
    return re.sub(r'\D', '', phone_str)

# --- EXECUÇÃO DO PROCESSO ---
print("--- INICIANDO REFINAMENTO FINAL DOS LEADS ---")

try:
    df = pd.read_csv(INPUT_FILE)
    print(f"📂 Arquivo carregado: {len(df)} linhas iniciais.")
except FileNotFoundError:
    print(f"❌ Erro: Arquivo '{INPUT_FILE}' não encontrado. Verifique o nome.")
    exit()

# 1. FILTRAR STATUS (Se a coluna existir)
# Mantemos apenas quem teve Status OK ou quem não foi escaneado ainda (para garantir)
if 'Status_Scan' in df.columns:
    df = df[df['Status_Scan'] == 'OK']
    print(f"📉 Após filtrar erros de conexão: {len(df)} linhas.")

# 2. TRANSFORMAR LINKS EM ROOT URL (Ação Principal)
# Isso garante que 'site.com/contato' vire 'site.com' ANTES de remover duplicatas
print("🔄 Normalizando URLs para a raiz...")
df['Link'] = df['Link'].apply(extract_root_url)

# 3. APLICAR BLACKLIST NA URL RAIZ
# Removemos blogs, ferramentas e redes sociais que passaram pelo filtro anterior
indices_to_drop = []
for index, row in df.iterrows():
    if is_blacklisted(row['Link']):
        indices_to_drop.append(index)

df = df.drop(indices_to_drop)
print(f"🛡️ Após Blacklist rigorosa: {len(df)} linhas.")

# 4. REMOVER DUPLICATAS DE URL
# Como agora tudo é Root URL, isso remove múltiplas páginas do mesmo site
df = df.drop_duplicates(subset=['Link'])
print(f"🔗 Após remover URLs duplicadas: {len(df)} linhas.")

# 5. REMOVER DUPLICATAS DE TELEFONE (Lógica Cruzada)
# Se a Agência A e Agência B têm o mesmo telefone, removemos a segunda.
seen_phones = set()
indices_phone_dup = []

print("📞 Verificando telefones duplicados...")
for index, row in df.iterrows():
    phone_raw = str(row['Telefones'])
    
    # Pula vazios
    if phone_raw == 'nan' or not phone_raw.strip():
        continue
        
    phones_in_row = phone_raw.split(',')
    is_duplicate = False
    
    for phone in phones_in_row:
        clean_p = normalize_phone_for_dedup(phone)
        # Só valida se tiver tamanho mínimo de telefone (evita DDDs soltos)
        if len(clean_p) > 8: 
            if clean_p in seen_phones:
                is_duplicate = True
                break
            else:
                seen_phones.add(clean_p)
    
    if is_duplicate:
        indices_phone_dup.append(index)

df = df.drop(indices_phone_dup)
print(f"📞 Após remover telefones repetidos: {len(df)} linhas.")

# 6. ORGANIZAR COLUNAS FINAIS
# Mantém a estrutura que você pediu (baseada no dicionário)
# Colocamos os contatos no início para facilitar a vida do SDR
cols_priority = [
    'Titulo', 
    'Link', 
    'WhatsApp',   # Coluna essencial do seu dicionário
    'Telefones',  # Coluna essencial do seu dicionário
    'Emails',     # Coluna essencial do seu dicionário
    'Status_Scan',# Mantém o status para rastreabilidade
    'Snippet'     # Descrição do google
]

# Seleciona apenas as colunas que realmente existem no DataFrame
final_columns = [c for c in cols_priority if c in df.columns]
df_final = df[final_columns]

# --- SALVAR ---
df_final.to_csv(OUTPUT_FILE, index=False)

print("\n" + "="*40)
print(f"✅ PROCESSO CONCLUÍDO!")
print(f"📂 Arquivo Gerado: {OUTPUT_FILE}")
print(f"📊 Total de Agências Únicas: {len(df_final)}")
print("="*40)