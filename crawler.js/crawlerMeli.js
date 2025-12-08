const pup = require('puppeteer');
const createCsvWriter = require('csv-writer').createObjectCsvWriter;

const url = "https://www.mercadolivre.com.br/";
const searchFor = "macbook m1";
const list = [];
let c = 1;

(async () => {
    const browser = await pup.launch({ headless: false });
    const page = await browser.newPage();
    console.log('Iniciei!');

    await page.goto(url);
    console.log('Fui para a URL!')

    await page.waitForSelector('#cb1-edit');

    await page.type('#cb1-edit', searchFor);

    await Promise.all([
        page.waitForNavigation(),
        page.click('.nav-search-btn')
    ]);

    const links = await page.$$eval('.ui-search-item__group > a.ui-search-link', els => els.map(el => el.href));

    const csvWriter = createCsvWriter({
        path: 'webscrap.csv',
        header: [
            { id: 'title', title: 'Title' },
            { id: 'price', title: 'Price' },
            { id: 'seller', title: 'Seller' },
            { id: 'link', title: 'Link' },
            { id: 'searchFor', title: 'Tag'}
        ]
    });

    const data = [];

    for (const link of links) {
        if(c===100) continue;
        console.log('Produto:', c);
        await page.goto(link);
        await page.waitForSelector('.ui-pdp-title');

        const title = await page.$eval('.ui-pdp-title', element => element.innerText);
        const price = await page.$eval('.andes-money-amount__fraction', element => element.innerText);

        const seller = await page.evaluate(() => {
            const el = document.querySelector('.ui-pdp-seller__link-trigger');
            return el ? el.innerText : null;
        });

        const obj = {
            title: title,
            price: price,
            seller: seller,
            link: link,
            searchFor: searchFor
        };

        console.log(obj);

        data.push(obj);
        c++;
    }

    await csvWriter.writeRecords(data);

    await page.waitForTimeout(10000);
    await browser.close();
})();