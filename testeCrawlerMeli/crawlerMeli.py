from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
import csv
import time

def run_mercadolivre_crawler(search_query="macbook m1", output_csv="tecladosMeli.csv"):
    url = "https://www.mercadolivre.com.br/"
    
    # Configurar o serviço do Chrome driver (automático com webdriver_manager)
    service = Service(ChromeDriverManager().install())

    #chrome_driver_path = r"C:\Users\victor.henrique\Desktop\testes\testeCrawlerMeli\chromedriver.exe"
    #service = Service(chrome_driver_path)
    
    # Opções do Chrome
    options = webdriver.ChromeOptions()
    options.headless = False  # Defina como True para rodar em modo headless (sem interface gráfica)
    options.add_argument("--start-maximized") # Abrir maximizado
    options.add_argument("--disable-blink-features=AutomationControlled") # Evitar detecção de bot
    options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/138.0.0.0 Safari/537.36")
    
    driver = None # Inicializa driver como None

    try:
        driver = webdriver.Chrome(service=service, options=options)
        print('Iniciei o navegador!')

        driver.get(url)
        print('Fui para a URL!')

        # Esperar pelo campo de busca
        search_box = WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.ID, 'cb1-edit'))
        )

        search_box.send_keys(search_query)
        search_box.send_keys(Keys.RETURN) # Pressiona Enter para submeter a busca

        print(f'Buscando por: "{search_query}"')

        # Esperar os resultados da busca carregarem
        WebDriverWait(driver, 10).until(
            EC.presence_of_element_located((By.CSS_SELECTOR, '.ui-search-item__group > a.ui-search-link'))
        )
        
        # Coletar links dos produtos
        links = driver.find_elements(By.CSS_SELECTOR, '.ui-search-item__group > a.ui-search-link')
        product_urls = [link.get_attribute('href') for link in links[:100]] # Limitar a 100 links

        data = []
        c = 1 # Contador de produtos

        # Configurar CSV writer
        csv_columns = ['title', 'price', 'seller', 'link', 'searchFor']
        
        with open(output_csv, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=csv_columns)
            writer.writeheader() # Escreve o cabeçalho

            for product_url in product_urls:
                if c > 100: # Garantia extra, embora o slice já limite
                    break
                print(f'Produto: {c} - {product_url}')
                
                driver.get(product_url)
                
                # Esperar o título do produto carregar
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.CSS_SELECTOR, '.ui-pdp-title'))
                )

                title_element = driver.find_element(By.CSS_SELECTOR, '.ui-pdp-title')
                title = title_element.text if title_element else None

                price_whole_element = driver.find_element(By.CSS_SELECTOR, '.andes-money-amount__fraction')
                price_cents_element = driver.find_elements(By.CSS_SELECTOR, '.andes-money-amount__cents') # Pode não existir
                
                price = price_whole_element.text if price_whole_element else None
                if price_cents_element:
                    price += f',{price_cents_element[0].text}' # Pega o primeiro elemento se existir

                # O seletor do vendedor pode ser mais robusto
                seller_element = driver.find_elements(By.CSS_SELECTOR, '.ui-pdp-seller__link-trigger')
                seller = seller_element[0].text if seller_element else 'N/A'

                item_data = {
                    'title': title,
                    'price': price,
                    'seller': seller,
                    'link': product_url,
                    'searchFor': search_query
                }
                
                print(item_data)
                writer.writerow(item_data) # Escreve a linha no CSV
                
                c += 1
                time.sleep(1) # Pequeno delay entre as páginas para ser educado

        print(f"Dados salvos em {output_csv}")

    except Exception as e:
        print(f"Ocorreu um erro: {e}")
    finally:
        if driver:
            driver.quit() # Garante que o navegador seja fechado
            print('Navegador fechado.')

# Exemplo de uso:
if __name__ == "__main__":
    termo_busca = input("Qual produto você deseja buscar no Mercado Livre? (Pressione Enter para 'macbook m1') ")
    if not termo_busca:
        termo_busca = "macbook m1" # Valor padrão

    output_file_name = f"resultados_{termo_busca.replace(' ', '_').lower()}.csv"
    
    run_mercadolivre_crawler(search_query=termo_busca, output_csv=output_file_name)