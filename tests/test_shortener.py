import unittest

from src.shortener import Shortener


class ShortenerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = Shortener()

    def test_first_code_is_zero_and_codes_are_sequential(self):
        first = self.shortener.shorten("https://example.com/first")
        second = self.shortener.shorten("https://example.com/second")

        self.assertEqual(first, "0")
        self.assertEqual(second, "1")

    def test_duplicate_url_reuses_code(self):
        url = "https://example.com/path?query=value#section"

        first_code = self.shortener.shorten(url)
        duplicate_code = self.shortener.shorten(url)

        self.assertEqual(duplicate_code, first_code)

    def test_different_urls_get_different_codes(self):
        first = self.shortener.shorten("https://example.com/one")
        second = self.shortener.shorten("https://example.com/two")

        self.assertNotEqual(first, second)

    def test_expand_preserves_the_original_url(self):
        url = "https://example.com/a%2Fb?x=1#fragment"
        code = self.shortener.shorten(url)

        self.assertEqual(self.shortener.expand(code), url)

    def test_codes_grow_to_multiple_base62_digits(self):
        codes = [
            self.shortener.shorten(f"https://example.com/{index}")
            for index in range(63)
        ]

        self.assertEqual(codes[0], "0")
        self.assertEqual(codes[61], "Z")
        self.assertEqual(codes[62], "10")

    def test_accepts_http_and_https_urls(self):
        for url in ("http://example.com", "https://example.com"):
            with self.subTest(url=url):
                code = self.shortener.shorten(url)
                self.assertEqual(self.shortener.expand(code), url)

    def test_rejects_invalid_urls_without_consuming_codes(self):
        invalid_urls = (
            "",
            "/relative/path",
            "ftp://example.com/file",
            "https:///missing-host",
            "https://exa mple.com",
            " https://example.com",
            "https://example.com ",
            123,
        )
        for url in invalid_urls:
            with self.subTest(url=url):
                with self.assertRaises(ValueError):
                    self.shortener.shorten(url)

        self.assertEqual(
            self.shortener.shorten("https://example.com/first"),
            "0",
        )

    def test_rejects_url_longer_than_2048_characters(self):
        prefix = "https://example.com/"
        url = prefix + "a" * (2049 - len(prefix))

        with self.assertRaises(ValueError):
            self.shortener.shorten(url)

    def test_accepts_url_of_exactly_2048_characters(self):
        prefix = "https://example.com/"
        url = prefix + "a" * (2048 - len(prefix))

        code = self.shortener.shorten(url)

        self.assertEqual(len(url), 2048)
        self.assertEqual(self.shortener.expand(code), url)

    def test_invalid_urls_do_not_consume_a_later_code(self):
        first = self.shortener.shorten("https://example.com/first")
        with self.assertRaises(ValueError):
            self.shortener.shorten("not a URL")
        second = self.shortener.shorten("https://example.com/second")

        self.assertEqual(first, "0")
        self.assertEqual(second, "1")

    def test_unknown_invalid_and_leading_zero_codes_raise_key_error(self):
        self.shortener.shorten("https://example.com")

        for code in ("unknown", "!", "00"):
            with self.subTest(code=code):
                with self.assertRaises(KeyError):
                    self.shortener.expand(code)

    def test_duplicate_url_does_not_consume_code(self):
        url = "https://example.com/first"

        self.assertEqual(self.shortener.shorten(url), "0")
        self.assertEqual(self.shortener.shorten(url), "0")
        self.assertEqual(
            self.shortener.shorten("https://example.com/second"),
            "1",
        )
        self.assertEqual(self.shortener.expand("0"), url)

if __name__ == "__main__":
    unittest.main()
