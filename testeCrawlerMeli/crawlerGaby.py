from selenium import webdriver
from selenium.webdriver.common.keys import Keys
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
import csv
import time

url = "https://www.mercadolivre.com.br/"
searchFor = "roupa"
list = []
c = 1


options = webdriver.ChromeOptions()
options.headless = False  
driver = webdriver.Chrome(options=options)


driver.get(url)
print('Iniciei!')
driver.find_element(By.ID, 'cb1-edit').send_keys(searchFor)
driver.find_element(By.CLASS_NAME, 'nav-search-btn').click()
WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, 'ui-search')))

csv_file = open('webscrap.csv', 'w', newline='', encoding='utf-8')
csv_writer = csv.writer(csv_file)
csv_writer.writerow(['title', 'price', 'seller', 'link', 'searchFor'])

while True:
   
    soup = BeautifulSoup(driver.page_source, 'html.parser')
    links = [el['href'] for el in soup.select('.ui-search-item__group > a.ui-search-link')]

    data = []

    for link in links:
        print('Produto:', c)
        driver.get(link)
        WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CLASS_NAME, 'ui-pdp-title')))
        
        soup_product = BeautifulSoup(driver.page_source, 'html.parser')
        
        title = soup_product.find('h1', class_='ui-pdp-title').text.strip()
        price = soup_product.find('span', class_='andes-money-amount__fraction').text.strip()

        seller_element = soup_product.find('a', class_='ui-pdp-seller__link-trigger')
        seller = seller_element.text.strip() if seller_element else None

        obj = {
            'title': title,
            'price': price,
            'seller': seller,
            'link': link,
            'searchFor': searchFor
        }

        print(obj)

        data.append(obj)
        c += 1

    csv_writer.writerows([[item.get(key, '') for key in ['title', 'price', 'seller', 'link', 'searchFor']] for item in data])


    next_button = driver.find_element(By.CSS_SELECTOR, 'a.andes-pagination__link[title="Seguinte"]') 

    next_button.click()
    WebDriverWait(driver, 10).until(EC.presence_of_element_located((By.CSS_SELECTOR, '.ui-search-item__group > a.ui-search-link')))


csv_file.close()
driver.quit()