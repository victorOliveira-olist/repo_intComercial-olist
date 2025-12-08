import time
import random
import csv
from concurrent.futures import ThreadPoolExecutor, as_completed

from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from fake_useragent import UserAgent


# ----------------------------------------------------------------------
# CONFIGS
# ----------------------------------------------------------------------

MAX_LINKS = 150
THREADS = 10
DELAY_MIN = 5    # Delay mínimo entre requisições de produto
DELAY_MAX = 10    # Delay máximo entre requisições de produto
CSV_FILE = r"C:\Users\victor.henrique\Desktop\testes\shopeeCrawler\links_shopee.csv"


# ----------------------------------------------------------------------
# DRIVER
# ----------------------------------------------------------------------

def start_driver():
    ua = UserAgent()

    options = Options()
    options.add_argument(f"user-agent={ua.random}")
    options.add_argument("--disable-blink-features=AutomationControlled")
    options.add_argument("--disable-infobars")
    options.add_argument("--start-maximized")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")

    driver = webdriver.Chrome(options=options)
    return driver


# ----------------------------------------------------------------------
# FUNÇÕES AUXILIARES
# ----------------------------------------------------------------------

def scroll_page(driver, max_scrolls=25):
    last_height = driver.execute_script("return document.body.scrollHeight")

    for _ in range(max_scrolls):
        driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
        time.sleep(random.uniform(1.5, 3.5))

        new_height = driver.execute_script("return document.body.scrollHeight")
        if new_height == last_height:
            break

        last_height = new_height


def normalize_url(url):
    if url.startswith("/"):
        return "https://shopee.com.br" + url
    return url


# ----------------------------------------------------------------------
# SCRAPER DA PÁGINA PRINCIPAL
# ----------------------------------------------------------------------

def scrape_shopee_listing(url, limit_links=100):
    driver = start_driver()

    driver.get(url)
    time.sleep(random.uniform(2, 4))

    scroll_page(driver, max_scrolls=40)

    elements = driver.find_elements(By.CSS_SELECTOR, "a.contents")
    links = [normalize_url(el.get_attribute("href")) for el in elements[:limit_links]]

    driver.quit()
    return links


# ----------------------------------------------------------------------
# PROCESSA CADA PRODUTO (PARALELIZADO)
# ----------------------------------------------------------------------

def process_product(url):
    """
    Aqui você pode extrair detalhes do produto futuramente.
    Por enquanto, apenas simula visita + delay.
    """
    time.sleep(random.uniform(DELAY_MIN, DELAY_MAX))  # Anti-bot delay
    return url  # retorno final por enquanto


def process_products_in_parallel(urls):
    results = []

    with ThreadPoolExecutor(max_workers=THREADS) as executor:
        futures = {executor.submit(process_product, url): url for url in urls}

        for future in as_completed(futures):
            url = futures[future]
            try:
                result = future.result()
                results.append(result)
            except Exception as e:
                print(f"Erro processando {url}: {e}")

    return results


# ----------------------------------------------------------------------
# SALVAR CSV
# ----------------------------------------------------------------------

def save_csv(urls, filename):
    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["url"])
        for url in urls:
            writer.writerow([url])


# ----------------------------------------------------------------------
# EXECUÇÃO FINAL
# ----------------------------------------------------------------------

if __name__ == "__main__":
    search_url = "https://shopee.com.br/search?keyword=vestido"

    print("🔍 Coletando links da listagem...")
    raw_links = scrape_shopee_listing(search_url, limit_links=MAX_LINKS)

    print(f"➡️ {len(raw_links)} links coletados.")

    print("⚙️ Processando produtos com paralelismo...")
    processed_links = process_products_in_parallel(raw_links)

    print("💾 Salvando CSV...")
    save_csv(processed_links, CSV_FILE)

    print(f"✅ Finalizado! CSV salvo como: {CSV_FILE}")