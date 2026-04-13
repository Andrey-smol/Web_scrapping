import json
import os.path
import re
from datetime import datetime, timezone
from typing import Optional

from selenium.common import NoSuchElementException
from selenium.webdriver import Chrome, ChromeOptions
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from tqdm import tqdm

from config.config import Config_


def save_file_json(path, data):
    try:
        with open(path, 'w', encoding='utf-8', newline='') as file:
            json.dump(data, file, ensure_ascii=False, indent=2)
    except FileNotFoundError as e:
        print(f'FileNotFoundError: {e}')


def wait_element(driver, delay=5, by=By.CSS_SELECTOR, value=None):
    return WebDriverWait(driver, delay).until(EC.presence_of_element_located((by, value)))


def fetch_driver_page(url):
    # чтобы убрать показы загрузки страниц при работе нашего скрипта, работа без графической оболочки
    options = ChromeOptions()
    options.add_argument('--headless')
    driver = Chrome(options=options)
    try:
        driver.get(url)
        wait_element(driver, by=By.TAG_NAME, value='body')
        return driver
    except NoSuchElementException:
        driver.quit()
    return None


def get_number_pages(driver) -> int:
    try:
        div_pagination = driver.find_elements(By.CSS_SELECTOR, 'div.tm-pagination__page-group')
        return 1 if len(div_pagination) < 2 else int(div_pagination[1].find_element(By.CSS_SELECTOR, 'a').text.strip())
    except NoSuchElementException:
        return 0


def get_link_next_page(driver) -> Optional[str]:
    try:
        next_page = driver.find_element(By.CSS_SELECTOR, 'a#pagination-next-page').get_attribute('href')
        return next_page
    except NoSuchElementException:
        return None


def find_element_(driver, by, value):
    try:
        return wait_element(driver, value=value)
    except NoSuchElementException:
        return None


def viewing_nested_page(driver, pattern, options=None):
    p = None
    driver_read_more = None
    try:
        link_more = driver.get_attribute('href')
        driver_read_more = fetch_driver_page(link_more)
        text = wait_element(driver_read_more, value='div.article-formatted-body.article-formatted-body_version-2').text
        p = pattern.search(text)
    finally:
        if driver_read_more:
            driver_read_more.quit()
    return p


def get_datetime(s_time: str):
    if not isinstance(s_time, str):
        return s_time
    try:
        dt = datetime.strptime(s_time, '%Y-%m-%dT%H:%M:%S.%fZ').replace(tzinfo=timezone.utc)
        return dt.strftime('%d-%m-%Y__%H:%M:%S')
    except ValueError:
        return s_time


def main():
    ## Определяем список ключевых слов:
    words = Config_.get_search_words()
    escaped = [re.escape(k) for k in words]
    pattern = re.compile(r"\b(" + '|'.join(escaped) + r")\b", re.IGNORECASE)

    url = Config_.get_url()
    driver = fetch_driver_page(url)
    if driver is None:
        return

    articles: list[dict] = []
    number_pages = get_number_pages(driver)
    link_next_page = None
    if number_pages > 1:
        link_next_page = get_link_next_page(driver)
    i = 0
    np = Config_.get_number_pages()
    if number_pages > np:
        number_pages = np

    with tqdm(total=number_pages, desc=f"Page link {url} {i}/{number_pages}", colour="green", ncols=100, position=0, leave=True) as pbar:
        while i < number_pages:
            pbar_info_link = link_next_page
            if i > 0:
                if not link_next_page:
                    if driver:
                        driver.quit()
                    break
                driver = fetch_driver_page(link_next_page)
                if driver is None:
                    break
                link_next_page = get_link_next_page(driver)

            div_tag_articles = driver.find_elements(By.CSS_SELECTOR, 'div.article-snippet')
            if not div_tag_articles:
                i += 1
                continue
            number_articles_into_page = len(div_tag_articles)
            with tqdm(total=number_articles_into_page, desc=f"Articles 1/{number_articles_into_page}", colour="green", ncols=100, position=1,
                      leave=False) as pbar_articles:
                for j, article in enumerate(div_tag_articles, start=1):
                    p = pattern.search(article.text)
                    if not p:
                        div_tag = find_element_(article, By.CSS_SELECTOR, 'div.lead')
                        read_more = find_element_(div_tag, By.CSS_SELECTOR, 'a.readmore')
                        if read_more:
                            p = viewing_nested_page(read_more, pattern)
                    if p:
                        time_attr = None
                        time_element = find_element_(article, By.CSS_SELECTOR, 'time')
                        if time_element:
                            time_attr = time_element.get_attribute('datetime')
                        h2_tag = find_element_(article, By.CSS_SELECTOR, 'h2.tm-title_h2')
                        a_tag = find_element_(h2_tag, By.CSS_SELECTOR, 'a')
                        if time_attr and a_tag:
                            link = a_tag.get_attribute('href')
                            title_span = find_element_(a_tag, By.CSS_SELECTOR, 'span')
                            title = title_span.text.strip() if title_span else a_tag.text.strip()
                            date_time = get_datetime(time_attr)

                            articles.append({
                                'link': link,
                                'title': title,
                                'date': date_time
                            })
                    pbar_articles.set_description(f"Article into page {j}/{number_articles_into_page}")
                    pbar_articles.update(1)
            i += 1
            if driver:
                driver.quit()
            pbar.set_description(f"Page link {pbar_info_link} {i}/{number_pages}")
            pbar.update(1)

    # отфильтровать по дате
    articles.sort(key=lambda x: x['date'], reverse=True)
    print('-----------------------------------------------------------------------')
    for image in articles:
        print(f"{image.get('date')} - {image.get('title')} - {image.get('link')}")

    save_file_json(os.path.join('files', 'articles.json'), articles)


if __name__ == "__main__":
    main()
