import http.client
import threading
import unittest
from urllib.parse import urlencode

from src.server import create_server


class LinearServerTests(unittest.TestCase):
    def setUp(self):
        self.server = create_server(host="127.0.0.1", port=0, method="linear")
        self.thread = threading.Thread(
            target=self.server.serve_forever,
            daemon=True,
        )
        self.thread.start()
        self.port = self.server.server_address[1]

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join()

    def request(self, method, path, body=None, headers=None):
        connection = http.client.HTTPConnection("127.0.0.1", self.port)
        connection.request(method, path, body=body, headers=headers or {})
        response = connection.getresponse()
        result = response.status, response.getheaders(), response.read().decode("utf-8")
        connection.close()
        return result

    def test_linear_method_serves_form_and_redirect(self):
        self.assertEqual(self.request("GET", "/")[0], 200)
        body = urlencode({"url": "https://example.com/linear"})
        status, _, page = self.request(
            "POST",
            "/",
            body=body,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
        )
        self.assertEqual(status, 200)
        self.assertIn("/0", page)

        status, headers, _ = self.request("GET", "/0")
        self.assertEqual(status, 302)
        self.assertIn(
            ("Location", "https://example.com/linear"),
            headers,
        )

    def test_table_shows_every_slot_probe_path_and_horner_steps(self):
        shortener = self.server.shortener
        table = shortener.url_to_code
        candidates = [
            f"https://linear.example/{index}"
            for index in range(100)
        ]
        first_url = candidates[0]
        initial_index = table.hash_key(first_url)
        colliding_url = next(
            url for url in candidates[1:] if table.hash_key(url) == initial_index
        )
        shortener.shorten(first_url)
        shortener.shorten(colliding_url)

        status, _, page = self.request("GET", "/table")

        self.assertEqual(status, 200)
        self.assertIn(f"Slot {initial_index}", page)
        self.assertIn("slot: occupied", page)
        self.assertIn("Initial hash index", page)
        self.assertIn("Probe sequence", page)
        self.assertIn("Probes inspected", page)
        self.assertIn("Final slot", page)
        self.assertIn("<dt>Probes inspected</dt><dd>1</dd>", page)
        self.assertIn("<dt>Probes inspected</dt><dd>2</dd>", page)
        self.assertIn("Horner hash calculation", page)
        self.assertIn("ord(&#x27;h&#x27;)", page)
        self.assertIn(first_url, page)
        self.assertIn(colliding_url, page)

    def test_forwarded_host_and_proto_work_with_linear_method(self):
        status, _, page = self.request(
            "POST",
            "/",
            body=urlencode({"url": "https://example.com/"}),
            headers={
                "Content-Type": "application/x-www-form-urlencoded",
                "X-Forwarded-Host": "linear.example.test",
                "X-Forwarded-Proto": "https",
            },
        )

        self.assertEqual(status, 200)
        self.assertIn('href="https://linear.example.test/0"', page)


if __name__ == "__main__":
    unittest.main()
