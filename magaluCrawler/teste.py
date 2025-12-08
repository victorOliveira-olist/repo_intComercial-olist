import csv
import time
import random
import urllib.parse
from slugify import slugify
from fake_useragent import UserAgent
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

# ----------------------------------
# CONFIGURAÇÃO
# ----------------------------------
SEARCH_URL = "https://www.magazineluiza.com.br/busca/roupas+femininas/"  # altere conforme necessário
OUTPUT_CSV = r"C:\Users\victor.henrique\Desktop\testes\magaluCrawler\saida_magalu_detalhado.csv"

# tempos (em segundos)
MIN_DELAY = 1.5
MAX_DELAY = 3.2
WAIT_TIMEOUT = 12  # timeout para esperar elementos

# ----------------------------------
# INICIAR DRIVER
# ----------------------------------


def iniciar_driver():
    ua = UserAgent()
    chrome_options = Options()

    chrome_options.add_argument("--disable-blink-features=AutomationControlled")
    chrome_options.add_argument("--no-sandbox")
    chrome_options.add_argument("--disable-dev-shm-usage")
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option("useAutomationExtension", False)
    chrome_options.add_argument(f"--user-agent={ua.random}")

    service = Service(r"C:\chromedriver142\chromedriver.exe")

    driver = webdriver.Chrome(service=service, options=chrome_options)
    return driver

driver = iniciar_driver()
driver.get("https://www.magazineluiza.com.br/busca/roupas+femininas/")
time.sleep(8)

els = driver.find_elements(By.CSS_SELECTOR, "a[data-testid='product-card-link']")
print("Quantidade de links encontrados:", len(els))
