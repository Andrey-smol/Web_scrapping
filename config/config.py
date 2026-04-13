


class Config_:
    __URL = 'https://habr.com/ru/articles/'
    __NUMBER_PAGES_VIEWING = 5
    __KEYWORDS = ['дизайн', 'фото', 'web', 'python']


    @classmethod
    def get_number_pages(cls) -> int:
        return cls.__NUMBER_PAGES_VIEWING

    @classmethod
    def get_search_words(cls) -> list:
        return cls.__KEYWORDS

    @classmethod
    def get_url(cls):
        return cls.__URL