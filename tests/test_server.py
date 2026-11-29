import http.client
import threading
import unittest
from urllib.parse import urlencode

from src.server import create_server
from src.shortener import Shortener


class ServerTests(unittest.TestCase):
    def setUp(self):
        self.shortener = Shortener()
        self.server = create_server(
            host="127.0.0.1",
            port=0,
            shortener=self.shortener,
        )
        self.server_thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.server_thread.start()
        self.port = self.server.server_address[1]
        self.base_url = f"http://127.0.0.1:{self.port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.server_thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read().decode("utf-8")
        connection.close()
        return result

    @staticmethod
    def header(headers, name):
        return next(value for key, value in headers if key.lower() == name.lower())

    def test_home_displays_url_form(self):
        status, _, body = self.request("GET", "/")

        self.assertEqual(status, 200)
        self.assertIn('<form', body)
        self.assertIn('name="url"', body)
        self.assertIn("줄이기", body)

    def test_post_displays_short_link_and_short_code_redirects(self):
        original_url = "https://example.com/articles/one?tag=algo"
        form = urlencode({"url": original_url})
        status, _, body = self.request(
            "POST",
            "/",
            body=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 200)
        self.assertIn(f'href="{self.base_url}/0"', body)
        self.assertIn(f"{self.base_url}/0", body)

        status, headers, _ = self.request("GET", "/0")

        self.assertEqual(status, 302)
        self.assertEqual(self.header(headers, "Location"), original_url)

    def test_invalid_submission_shows_error(self):
        form = urlencode({"url": "not a URL"})
        status, _, body = self.request(
            "POST",
            "/",
            body=form,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )

        self.assertEqual(status, 400)
        self.assertIn("URL", body)
        self.assertIn("오류", body)

    def test_unknown_short_code_returns_not_found(self):
        status, _, body = self.request("GET", "/missing")

        self.assertEqual(status, 404)
        self.assertIn("찾을 수", body)

    def test_forwarded_host_and_proto_are_used_in_short_link(self):
        form = urlencode({"url": "https://example.com/"})
        status, _, body = self.request(
            "POST",
            "/",
            body=form,
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Forwarded-Host": "short.example.test",
                "X-Forwarded-Proto": "https",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn('href="https://short.example.test/0"', body)

    def test_table_shows_every_bucket_and_empty_chains(self):
        status, _, body = self.request("GET", "/table")

        self.assertEqual(status, 200)
        for bucket_index in range(8):
            with self.subTest(bucket=bucket_index):
                self.assertIn(f"Bucket {bucket_index}", body)
        self.assertIn("chain length: 0", body)
        self.assertIn("NULL", body)

    def test_table_expands_horner_steps_and_shows_collision_chain(self):
        table = self.shortener.url_to_code
        candidates = [
            f"https://collision.example/{index}"
            for index in range(100)
        ]
        first_url = candidates[0]
        first_bucket = table.hash_key(first_url)
        colliding_url = next(
            url
            for url in candidates[1:]
            if table.hash_key(url) == first_bucket
        )
        self.shortener.shorten(first_url)
        self.shortener.shorten(colliding_url)

        status, _, body = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn(f"Bucket {first_bucket}", body)
        self.assertIn("chain length: 2", body)
        self.assertIn("collision chain", body)
        self.assertIn(first_url, body)
        self.assertIn(colliding_url, body)
        self.assertIn("→", body)
        self.assertIn("NULL", body)
        self.assertIn("<details>", body)
        self.assertIn("Short code", body)
        self.assertIn("Short link", body)
        self.assertIn("ord(&#x27;h&#x27;)", body)
        self.assertIn(f"% {table.capacity}", body)

    def test_html_escapes_urls_in_table_nodes(self):
        url = "https://example.com/<tag>"
        self.shortener.shorten(url)

        status, _, body = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn("&lt;tag&gt;", body)
        self.assertNotIn("<tag>", body)


if __name__ == "__main__":
    unittest.main()
