import csv
import time
import random
from datetime import datetime
from fake_useragent import UserAgent
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# -----------------------------------------------------
# CONFIGURAÇÕES
# -----------------------------------------------------
SEARCH_URL = "https://www.magazineluiza.com.br/busca/roupas-femininas/"
CSV_FILE = r"C:\Users\victor.henrique\Desktop\testes\magaluCrawler\magalu_sellers_incremental.csv"

PAGE_LOAD_TIMEOUT = 40
ITEM_TIMEOUT = 20
MIN_DELAY = 1.3
MAX_DELAY = 3.2


# -----------------------------------------------------
# DRIVER ANTI-BOT
# -----------------------------------------------------
def iniciar_driver():
    ua = UserAgent()
    opts = Options()

    opts.add_argument("--disable-blink-features=AutomationControlled")
    opts.add_argument("--disable-dev-shm-usage")
    opts.add_argument("--no-sandbox")
    opts.add_argument("--start-maximized")
    opts.add_experimental_option("excludeSwitches", ["enable-automation"])
    opts.add_experimental_option("useAutomationExtension", False)
    opts.add_argument(f"--user-agent={ua.random}")

    driver = webdriver.Chrome(
        service=Service(ChromeDriverManager().install()),
        options=opts
    )
    driver.set_page_load_timeout(PAGE_LOAD_TIMEOUT)
    return driver


# -----------------------------------------------------
# GARANTIR CSV
# -----------------------------------------------------
def criar_csv_se_nao_existir():
    try:
        with open(CSV_FILE, "x", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["pagina", "url_produto", "seller", "timestamp"])
        print("📄 CSV criado.")
    except FileExistsError:
        print("📄 CSV já existe — adicionando dados (append).")


# -----------------------------------------------------
# SALVAR RESULTADOS DE UMA PÁGINA
# -----------------------------------------------------
def salvar_incremental(pagina, sellers):
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    with open(CSV_FILE, "a", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for seller, url in sellers:
            writer.writerow([pagina, url, seller, now])

    print(f"💾 Página {pagina} salva com {len(sellers)} sellers.")


# -----------------------------------------------------
# COLETAR LINKS DOS PRODUTOS
# -----------------------------------------------------
def coletar_links(driver, wait):
    produtos = wait.until(
        EC.presence_of_all_elements_located(
            (By.CSS_SELECTOR, "a[data-testid='product-card-container']")
        )
    )
    return [p.get_attribute("href") for p in produtos]


# -----------------------------------------------------
# EXTRAIR SELLER DENTRO DA PÁGINA DO PRODUTO
# -----------------------------------------------------
def extrair_seller(driver, wait, url):
    driver.get(url)
    time.sleep(random.uniform(MIN_DELAY, MAX_DELAY))

    try:
        seller_el = wait.until(
            EC.presence_of_element_located(
                (By.CSS_SELECTOR, 'div[data-testid="inview-container"] h3')
            )
        )
        return seller_el.text.strip()

    except:
        return "NÃO ENCONTRADO"


# -----------------------------------------------------
# IR PARA A PÁGINA X VIA <li>
# -----------------------------------------------------
def ir_para_pagina(driver, wait, numero):
    while True:
        try:
            paginacao = wait.until(
                EC.presence_of_element_located(
                    (By.CSS_SELECTOR, 'ul[data-testid="mod-pagination"]')
                )
            )

            botoes = paginacao.find_elements(By.TAG_NAME, "li")

            for li in botoes:
                try:
                    a = li.find_element(By.TAG_NAME, "a")
                except:
                    continue

                if a.get_attribute("title") == f"página {numero}":
                    driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", li)
                    time.sleep(0.3)
                    a.click()
                    return True

            return False

        except:
            time.sleep(1)
            continue


# -----------------------------------------------------
# ESPERAR ATÉ QUE A PÁGINA REALMENTE MUDE (SPA)
# -----------------------------------------------------
def esperar_mudanca_de_pagina(driver, wait, qtd_anterior):
    """
    Espera até que o DOM seja atualizado, validado pela mudança no número de produtos.
    Necessário pois o Magalu é SPA.
    """
    for _ in range(40):  # tenta por até 20 segundos
        time.sleep(0.5)
        novos = driver.find_elements(By.CSS_SELECTOR, "a[data-testid='product-card-container']")

        if len(novos) != qtd_anterior and len(novos) > 0:
            return True

    print("⚠ Aviso: Página parece não ter carregado corretamente (SPA atrasada).")
    return False


# -----------------------------------------------------
# SCRIPT PRINCIPAL
# -----------------------------------------------------
def executar():
    criar_csv_se_nao_existir()

    driver = iniciar_driver()
    wait = WebDriverWait(driver, ITEM_TIMEOUT)

    print("🔵 Acessando página de busca…")
    driver.get(SEARCH_URL)
    time.sleep(4)

    pagina = 1

    while True:
        print(f"\n📄 PÁGINA {pagina} — coletando produtos…")

        # Coletar links da página atual
        links = coletar_links(driver, wait)
        qtd_produtos = len(links)
        print(f"→ {qtd_produtos} produtos encontrados.")

        sellers_pagina = []

        # Percorrer produtos
        for url in links:
            seller = extrair_seller(driver, wait, url)
            sellers_pagina.append([seller, url])
            print(f"   ✓ {seller}  —  {url}")

        # Salvar resultados
        salvar_incremental(pagina, sellers_pagina)

        # Tentar avançar para a próxima página
        prox = pagina + 1
        print(f"\n⏭ Indo para página {prox}…")

        mudou = ir_para_pagina(driver, wait, prox)
        if not mudou:
            print("\n✔ Última página alcançada — encerrando.")
            break

        # Agora garantir que a página realmente mudou
        esperar_mudanca_de_pagina(driver, wait, qtd_produtos)

        pagina = prox

    # Fim
    driver.quit()
    print("\n🏁 Finalizado!")


# -----------------------------------------------------
# EXECUTAR
# -----------------------------------------------------
if __name__ == "__main__":
    executar()