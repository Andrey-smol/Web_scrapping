import os
import re
from datetime import datetime, timezone
from typing import Optional
import bs4
import requests
from fake_headers import Headers
from selenium.common import NoSuchElementException

from main import save_file_json


def get_number_pages(driver) -> int:
    try:
        div_pagination = driver.select('div.tm-pagination__page-group')
        return 1 if len(div_pagination) < 2 else int(div_pagination[len(div_pagination) - 1].select_one('a').text.strip())
    except NoSuchElementException:
        return 0

def get_link_next_page(driver) -> Optional[str]:
    try:
        next_page = driver.select_one('a#pagination-next-page')['href']
        return 'https://habr.com' + next_page if next_page else None
    except NoSuchElementException:
        return None

def find_element_(driver, value):
    try:
        return driver.select_one(value)
    except NoSuchElementException:
        return None

def get_datetime(s_time: str):
    try:
        dt = datetime.strptime(s_time, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc)
        return dt.strftime('%d-%m-%Y__%H:%M:%S')
    except ValueError:
        return s_time


def main_bs4():

    headers = Headers(browser='chrome', os='win').generate()
    url = 'https://habr.com/ru/articles'
    pattern = re.compile(r"\b(дизайн|фото|web|python)\b", re.IGNORECASE)

    articles: list[dict] = []
    response = requests.get(url, headers=headers)
    soup = bs4.BeautifulSoup(response.text, features='lxml')

    number_pages = get_number_pages(soup)
    link_next_page = None
    if number_pages > 1:
        link_next_page = get_link_next_page(soup)
    print(f'{number_pages=}')
    i = 0

    while i < number_pages:
        if i > 0:
            if not link_next_page:
                break
            response = requests.get(link_next_page, headers=headers)
            soup = bs4.BeautifulSoup(response.text, features='lxml')
            link_next_page = get_link_next_page(soup)
            print(f'{link_next_page=}')

        div_tag_articles = soup.select('div.article-snippet')
        if not div_tag_articles:
            i += 1
            continue

        for article in div_tag_articles:
            p = pattern.search(article.text)
            if p:
                time_attr = None
                time_element = find_element_(article, 'time')
                if time_element:
                    time_attr = time_element['datetime']
                h2_tag = find_element_(article, 'h2.tm-title_h2')
                a_tag = find_element_(h2_tag, 'a')
                if time_attr and a_tag:
                    link = url + a_tag['href']
                    title_span = find_element_(a_tag, 'span')
                    title = title_span.text.strip() if title_span else a_tag.text.strip()
                    date_time = get_datetime(time_attr)

                    articles.append({
                        'link': link,
                        'title': title,
                        'date': date_time
                    })
        i += 1
        soup = None

    # отфильтровать по дате
    articles.sort(key= lambda x: x['date'], reverse=True)
    for image in articles:
        print(f"{image.get('date')} - {image.get('title')} - {image.get('link')}")

    save_file_json(os.path.join('files', 'articles.json'), articles)

if __name__ == "__main__":
    main_bs4()