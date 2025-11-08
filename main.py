from bs4 import BeautifulSoup
import asyncio
import re
from httpx import AsyncClient
import csv

def extract_table_value(field_name: str, soup):
    for tr in soup.find_all("tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2 and tds[0].get_text(strip=True) == field_name:
            main_val = tds[1].get_text(strip=True)
            extra = tds[2].get_text(strip=True) if len(tds) > 2 and tds[2].get_text(strip=True) else ""
            return f"{main_val}, {extra}" if extra else main_val
    return None

def extract_links(soup):
    res = []
    for a in soup.find_all("a", href=True):
        if m := re.search(r"[?&]id=(\d+)", a["href"]):
            res.append((int(m.group(1)), a.get_text(strip=True)))
    return res


async def main():
    with open('Sanctions List Search.html', 'rb') as f:
        content = f.read()

    soup = BeautifulSoup(content, "html.parser")

    base = 'https://sanctionssearch.ofac.treas.gov/Details.aspx'

    client = AsyncClient(
        base_url=base
    )
    links = extract_links(soup)

    with open('banks.csv', 'a', newline="", encoding="utf-8") as f:
        fieldnames = ['Search name', 'URL', 'Entity name', 'Program name', 'SWIFT/BIC', 'Tax ID No.', 'Government Gazette Number', 'BIK (RU)']
        writer = csv.DictWriter(f, fieldnames=fieldnames, delimiter=',')
        if f.tell() == 0:
            writer.writeheader()
        for bank_id, search_name in links:
            addr = f'?id={bank_id}'
            bank_content = await client.get(addr)
            html = bank_content.text
            soup = BeautifulSoup(html, "html.parser")
            entity_name_tag = soup.find("span", id="ctl00_MainContent_lblNameOther")
            if entity_name_tag:
                entity_name = entity_name_tag.text
            program_name_tag = soup.find("span", id="ctl00_MainContent_lblProgramOther")
            if program_name_tag:
                program_name = program_name_tag.text

            swift = extract_table_value('SWIFT/BIC', soup)
            tax_id_no = extract_table_value('Tax ID No.', soup)
            gov_gazette_num = extract_table_value('Government Gazette Number', soup)
            bik_ru = extract_table_value('BIK (RU)', soup)

            url = base + addr
            bank_row = {
                'Search name': search_name,
                'URL': url,
                'Entity name': entity_name,
                'Program name': program_name,
                'SWIFT/BIC': swift,
                'Tax ID No.': tax_id_no,
                'Government Gazette Number': gov_gazette_num,
                'BIK (RU)': bik_ru
            }

            writer.writerow(bank_row)



if __name__ == '__main__':
    asyncio.run(main())