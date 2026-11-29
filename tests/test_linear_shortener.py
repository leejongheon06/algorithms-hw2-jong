import test_shortener
from src.shortener import Shortener


class LinearShortenerTests(test_shortener.ShortenerTests):
    def setUp(self):
        self.shortener = Shortener(method="linear")
