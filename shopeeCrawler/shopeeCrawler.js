const puppeteer = require("puppeteer");
const fs = require("fs");
const createCsvWriter = require("csv-writer").createArrayCsvWriter;

// -----------------------------------------------------------------------------
// CONFIGURAÇÕES
// -----------------------------------------------------------------------------
const SEARCH_URL = "https://shopee.com.br/search?keyword=vestido";
const MAX_LINKS = 150;

const DELAY_MIN = 2000;
const DELAY_MAX = 4000;
const CSV_FILE = "C:/Users/victor.henrique/Desktop/testes/shopeeCrawler/links_shopee.csv";

const CHROME_PATH = "C:/Program Files/Google/Chrome/Application/chrome.exe";
//const USER_DATA = "C:/Users/victor.henrique/AppData/Local/Google/Chrome/User Data";
//const PROFILE = "Default"; // ou Profile 1, etc.


// -----------------------------------------------------------------------------
// FUNÇÃO: DELAY
// -----------------------------------------------------------------------------
function delay(ms) {
    return new Promise(res => setTimeout(res, ms));
}

function randomDelay(min, max) {
    return delay(Math.random() * (max - min) + min);
}


// -----------------------------------------------------------------------------
// INICIAR NAVEGADOR
// -----------------------------------------------------------------------------
async function startBrowser() {
    return await puppeteer.launch({
        headless: true, // PRECISA SER FALSE para carregar o perfil real
        executablePath: CHROME_PATH,
        args: [
            //`--user-data-dir=${USER_DATA}`,
            //`--profile-directory=${PROFILE}`,
            "--start-maximized",
            "--no-sandbox"
        ],
        defaultViewport: null
    });
}


// -----------------------------------------------------------------------------
// SCROLL INFINITO
// -----------------------------------------------------------------------------
async function autoScroll(page, maxScrolls = 30) {
    for (let i = 0; i < maxScrolls; i++) {
        await page.evaluate(() => {
            window.scrollBy(0, window.innerHeight);
        });
        await randomDelay(1200, 2500);
    }
}


// -----------------------------------------------------------------------------
// CAPTURAR LINKS DA LISTAGEM
// -----------------------------------------------------------------------------
async function scrapeListingLinks(page, limit = 100) {
    await page.goto(SEARCH_URL, { waitUntil: "networkidle2" });
    await randomDelay(2300, 4000);

    await autoScroll(page, 40);

    const links = await page.evaluate(() => {
        const anchors = Array.from(document.querySelectorAll("a.contents"));
        return anchors.map(a => {
            const href = a.getAttribute("href");
            return href.startsWith("/") 
                ? "https://shopee.com.br" + href 
                : href;
        });
    });

    return links.slice(0, limit);
}


// -----------------------------------------------------------------------------
// PROCESSAR CADA PRODUTO (PARALELO)
// -----------------------------------------------------------------------------
async function processProduct(url) {
    await randomDelay(DELAY_MIN, DELAY_MAX);
    return url; // aqui você pode extrair detalhes futuramente
}


// -----------------------------------------------------------------------------
// SALVAR CSV
// -----------------------------------------------------------------------------
async function saveCSV(urls) {
    const csv = createCsvWriter({
        header: ["url"],
        path: CSV_FILE
    });

    const rows = urls.map(u => [u]);
    await csv.writeRecords(rows);

    console.log(`\n💾 CSV salvo em: ${CSV_FILE}`);
}


// -----------------------------------------------------------------------------
// EXECUÇÃO PRINCIPAL
// -----------------------------------------------------------------------------
(async () => {
    const browser = await startBrowser();
    const page = await browser.newPage();

    console.log("🔍 Coletando links da listagem...");
    const links = await scrapeListingLinks(page, MAX_LINKS);
    console.log(`➡️ ${links.length} links coletados.\n`);

    console.log("⚙️ Processando produtos em paralelo...");
    const processed = await Promise.allSettled(
        links.map(url => processProduct(url))
    );

    const finalLinks = processed
        .filter(r => r.status === "fulfilled")
        .map(r => r.value);

    await saveCSV(finalLinks);

    await browser.close();
    console.log("✅ Finalizado!");
})();
