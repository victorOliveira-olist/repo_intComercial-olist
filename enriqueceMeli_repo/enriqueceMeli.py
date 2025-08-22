import pandas as pd
import random
import time
from tqdm import tqdm
from fake_useragent import UserAgent
from concurrent.futures import ThreadPoolExecutor, as_completed
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.common.exceptions import WebDriverException, TimeoutException, NoSuchElementException

# Configurações
ARQUIVO_CSV = r"C:\Users\victor.henrique\OneDrive\Enriquecimento\result_beforeEnrich\resultadoMeliCrawler_filtrado.csv"
COLUNA_LINK = "Link Lojista"
MAX_THREADS = 5
TIMEOUT = 10
CHECKPOINT_PORCENTAGEM = 0.5
DELAY_MIN = 0.5
DELAY_MAX = 1.5
LOTE_TAMANHO = 200
PAUSA_ENTRE_LOTES = 40
RESULTADO_FINAL = r"C:\Users\victor.henrique\OneDrive\Enriquecimento\result_beforeEnrich\resultado_enriquecer_meliCrawler.csv"

ua = UserAgent()

# Configura e cria um novo driver Selenium para cada thread
def criar_driver():
    options = Options()
    options.add_argument("--headless")  # remove se quiser visualizar
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument(f"user-agent={ua.random}")
    options.add_argument("--window-size=1920,1080")
    options.add_argument("--disable-blink-features=AutomationControlled")
    return webdriver.Chrome(options=options)

# Função principal de classificação usando Selenium
def classificar_loja(url):
    driver = None
    try:
        # Inicializa WebDriver
        driver = criar_driver()
        time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))  # anti-bot delay

        inicio = time.time()
        driver.set_page_load_timeout(TIMEOUT)
        driver.get(url)
        duracao = time.time() - inicio

        # Delay adaptativo extra
        atraso_adaptativo = min(DELAY_MAX, max(DELAY_MIN, duracao * random.uniform(1.2, 1.5)))
        time.sleep(atraso_adaptativo)

        # Verificação via XPath
        try:
            driver.find_element(By.ID, 'ZN_efi6I3nkl8bGcTA')
            return 'Link Funcionando', 200
        except NoSuchElementException:
            return 'Link Sem Anúncios', 200

    except TimeoutException:
        return 'Loja Inacessível', 408
    except WebDriverException as e:
        return 'Erro na Verificação', 'WebDriverException'
    except Exception:
        return 'Erro na Verificação', 'ErroDesconhecido'
    finally:
        if driver:
            driver.quit()

# Processo de lotes com paralelismo
def processar_em_lotes(links, max_threads=MAX_THREADS):
    resultados = [None] * len(links)
    total = len(links)
    progresso = tqdm(total=total, desc="Classificando")
    checkpoint_index = int(total * CHECKPOINT_PORCENTAGEM)
    count_total = 0
    checkpoint_count = 0
    MAX_CHECKPOINTS = 10

    for lote_num, inicio in enumerate(range(0, total, LOTE_TAMANHO), start=1):
        fim = min(inicio + LOTE_TAMANHO, total)
        lote_links = links[inicio:fim]

        with ThreadPoolExecutor(max_workers=max_threads) as executor:
            future_to_index = {executor.submit(classificar_loja, url): i for i, url in enumerate(lote_links)}
            for future in as_completed(future_to_index):
                i_lote = future_to_index[future]
                i_global = inicio + i_lote
                try:
                    resultado = future.result()
                    if not isinstance(resultado, tuple) or len(resultado) != 2:
                        resultado = ('Erro na Verificação', 'ResultadoInválido')
                except Exception:
                    resultado = ('Erro na Verificação', 'ErroDesconhecido')

                resultados[i_global] = resultado
                count_total += 1
                progresso.update(1)

                if count_total == checkpoint_index and checkpoint_count < MAX_CHECKPOINTS:
                    checkpoint_df = pd.DataFrame({
                        COLUNA_LINK: links,
                        'classificacao': [r[0] if isinstance(r, tuple) else 'Erro na Verificação' for r in resultados],
                        'status_code': [r[1] if isinstance(r, tuple) else 'Indefinido' for r in resultados]
                    })
                    checkpoint_df.to_csv(RESULTADO_FINAL, index=False)
                    checkpoint_count += 1
                    print("\n[Checkpoint 50%] Progresso salvo.")

        if checkpoint_count < MAX_CHECKPOINTS:
            checkpoint_df = pd.DataFrame({
                COLUNA_LINK: links,
                'classificacao': [r[0] if isinstance(r, tuple) else 'Erro na Verificação' for r in resultados],
                'status_code': [r[1] if isinstance(r, tuple) else 'Indefinido' for r in resultados]
            })
            checkpoint_df.to_csv(RESULTADO_FINAL, index=False)
            checkpoint_count += 1
            print(f"[Checkpoint Lote {lote_num}] Progresso salvo.")

        if fim < total:
            print(f"Pausa de {PAUSA_ENTRE_LOTES} segundos antes do próximo lote...")
            time.sleep(PAUSA_ENTRE_LOTES)

    progresso.close()
    return resultados

# Leitura do CSV
df = pd.read_csv(ARQUIVO_CSV)

# Classificação por lotes
print(f"Iniciando classificação de {len(df)} links em lotes de {LOTE_TAMANHO}...")
resultados = processar_em_lotes(df[COLUNA_LINK].tolist())

# Aplicação ao DataFrame
df['classificacao'] = [r[0] for r in resultados]
df['status_code'] = [r[1] for r in resultados]

# Salvando resultado final
df.to_csv(RESULTADO_FINAL, index=False)