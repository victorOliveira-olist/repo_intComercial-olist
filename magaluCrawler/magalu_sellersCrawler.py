import csv
import time
import random
from fake_useragent import UserAgent
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ----------------------------------
# CONFIGURAÇÕES
# ----------------------------------

SEARCH_URL = "https://www.magazineluiza.com.br/busca/roupas+femininas/"
OUTPUT_CSV = r"C:\Users\victor.henrique\Desktop\testes\magaluCrawler\saida_magalu_detalhado.csv"

MIN_DELAY = 1.5
MAX_DELAY = 3.0
PAGE_LOAD_TIMEOUT = 40
ITEM_TIMEOUT = 30


# ----------------------------------
# DRIVER COM ANTI-BOT
# ----------------------------------

def iniciar_driver():
    ua = UserAgent()
    opts = Options()

    # Anti-detecção
    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--no-sandbox")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(f"--user-agent={ua.random}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=opts
    )

    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver


# ----------------------------------
# SALVAR CSV
# ----------------------------------

def salvar_csv(data):
    cabecalho = ["url_produto", "seller"]

    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(cabecalho)
        writer.writerows(data)


# ----------------------------------
# FUNÇÃO PRINCIPAL
# ----------------------------------

def iniciar_scraper():
    driver = iniciar_driver()
    wait = WebDriverWait(driver, ITEM_TIMEOUT)

    print("Abrindo página de busca...")
    driver.get(SEARCH_URL)
    time.sleep(5)

    # C
    produtos = wait.until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "a[data-testid='product-card-container']")
        )
    )

    print(f"Encontrados {len(produtos)} produtos!")

    product_urls = [p.get_attribute("href") for p in produtos]

    resultados = []

    # ----------------------------------
    # LOOP: Entra em cada produto
    # ----------------------------------

    for idx, url in enumerate(product_urls):
        print(f"\n[{idx+1}/{len(product_urls)}] Acessando produto: {url}")
        driver.get(url)

        # Delay anti-bot
        time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

        try:
            seller_el = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'div[data-testid="inview-container"] h3')
                )
            )
            seller = seller_el.text.strip()

        except:
            seller = "NÃO ENCONTRADO"

        print(" → Seller:", seller)

        resultados.append([url, seller])

        # Voltar para a página de busca
        driver.back()
        time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

    # ----------------------------------
    # Salvar CSV
    # ----------------------------------

    salvar_csv(resultados)
    driver.quit()

    print("\n✔ FINALIZADO!")
    print(f"Arquivo salvo em: {OUTPUT_CSV}")


# ----------------------------------
# EXECUTAR
# ----------------------------------

if __name__ == "__main__":
    iniciar_scraper()