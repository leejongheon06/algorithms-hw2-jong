"""Standard-library HTTP server for the in-memory URL shortener."""

import argparse
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qsl, urlsplit

from src.linear_probing import LinearProbingHashTable
from src.shortener import Shortener


MAX_FORM_BYTES = 16_384


class _ShortenerHTTPServer(ThreadingHTTPServer):
    def __init__(
        self,
        host: str,
        port: int,
        handler: type[BaseHTTPRequestHandler],
        shortener: Shortener,
    ):
        self.shortener = shortener
        super().__init__((host, port), handler)


def create_server(
    host: str = "0.0.0.0",
    port: int = 8000,
    shortener: Shortener | None = None,
    method: str = "chaining",
) -> ThreadingHTTPServer:
    active_shortener = (
        shortener if shortener is not None else Shortener(method=method)
    )

    class ShortenerHandler(BaseHTTPRequestHandler):
        def _send_page(self, status: int, title: str, content: str) -> None:
            page = (
                "<!doctype html><html lang=\"ko\"><head>"
                '<meta charset="utf-8"><meta name="viewport" '
                'content="width=device-width, initial-scale=1">'
                f"<title>{escape(title)}</title>"
                "<style>"
                "body{font-family:system-ui,sans-serif;max-width:900px;"
                "margin:2rem auto;padding:0 1rem;color:#222}"
                "input[type=url]{box-sizing:border-box;width:min(100%,42rem);"
                "padding:.7rem;font-size:1rem}"
                "button{padding:.7rem 1rem;font-size:1rem}"
                "section.bucket{border:1px solid #bbb;border-radius:.4rem;"
                "margin:1rem 0;padding:.75rem}"
                ".node-chain{display:flex;align-items:flex-start;flex-wrap:wrap;"
                "gap:.5rem}.node{border:1px solid #aaa;border-radius:.4rem;"
                "padding:.75rem;max-width:100%;overflow-wrap:anywhere}"
                ".arrow{font-size:1.3rem;padding:.5rem 0}"
                "pre{white-space:pre-wrap;overflow-wrap:anywhere}"
                "a{overflow-wrap:anywhere}"
                "</style></head><body>"
                '<nav><a href="/">URL 단축기</a> · '
                '<a href="/table">해시 테이블</a></nav>'
                f"<main><h1>{escape(title)}</h1>{content}</main>"
                "</body></html>"
            )
            encoded = page.encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(encoded)

        def _request_path(self) -> str:
            return urlsplit(self.path).path

        def _external_base_url(self) -> str:
            forwarded_host = self.headers.get("X-Forwarded-Host")
            host_header = self.headers.get("Host")
            host = forwarded_host or host_header or self.server.server_name
            host = host.split(",", 1)[0].strip()

            forwarded_proto = self.headers.get("X-Forwarded-Proto")
            scheme = forwarded_proto or "http"
            scheme = scheme.split(",", 1)[0].strip().lower()
            if scheme not in ("http", "https"):
                raise ValueError("지원하지 않는 외부 접속 프로토콜입니다.")
            if not host or any(character.isspace() for character in host):
                raise ValueError("외부 접속 호스트가 올바르지 않습니다.")

            try:
                parsed_host = urlsplit(f"{scheme}://{host}")
                parsed_host.port
            except ValueError as error:
                raise ValueError("외부 접속 호스트가 올바르지 않습니다.") from error
            if (
                not parsed_host.hostname
                or parsed_host.username is not None
                or parsed_host.password is not None
                or parsed_host.path
                or parsed_host.query
                or parsed_host.fragment
            ):
                raise ValueError("외부 접속 호스트가 올바르지 않습니다.")
            return f"{scheme}://{host}"

        def _home_content(self, message: str = "") -> str:
            return (
                f"{message}"
                '<form method="post" action="/">'
                '<label for="url">줄일 URL</label><br>'
                '<input type="url" id="url" name="url" required '
                'maxlength="2048" placeholder="https://example.com/"> '
                '<button type="submit">줄이기</button></form>'
            )

        def do_GET(self) -> None:
            path = self._request_path()
            if path == "/":
                self._send_page(200, "URL 단축기", self._home_content())
                return
            if path == "/table":
                try:
                    base_url = self._external_base_url()
                except ValueError as error:
                    self._send_page(
                        400,
                        "잘못된 요청",
                        f"<p>오류: {escape(str(error))}</p>",
                    )
                    return
                self._send_page(200, "해시 테이블", self._table_content(base_url))
                return
            if path.startswith("/") and "/" not in path[1:]:
                code = path[1:]
                if not code:
                    self._send_page(404, "페이지 없음", "<p>페이지를 찾을 수 없습니다.</p>")
                    return
                try:
                    destination = active_shortener.expand(code)
                except KeyError:
                    self._send_page(
                        404,
                        "짧은 링크 없음",
                        "<p>요청한 짧은 링크를 찾을 수 없습니다.</p>",
                    )
                    return
                self.send_response(302)
                self.send_header("Location", destination)
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self._send_page(404, "페이지 없음", "<p>페이지를 찾을 수 없습니다.</p>")

        def do_POST(self) -> None:
            if self._request_path() != "/":
                self._send_page(404, "페이지 없음", "<p>페이지를 찾을 수 없습니다.</p>")
                return

            content_type = self.headers.get_content_type()
            if content_type != "application/x-www-form-urlencoded":
                self._send_page(
                    415,
                    "지원하지 않는 형식",
                    "<p>폼 형식으로 URL을 제출해 주세요.</p>",
                )
                return
            try:
                content_length = int(self.headers.get("Content-Length", ""))
            except ValueError:
                self._send_page(
                    400,
                    "잘못된 요청",
                    "<p>요청 본문 길이가 올바르지 않습니다.</p>",
                )
                return
            if content_length < 0:
                self._send_page(
                    400,
                    "잘못된 요청",
                    "<p>요청 본문 길이가 올바르지 않습니다.</p>",
                )
                return
            if content_length > MAX_FORM_BYTES:
                self._send_page(
                    413,
                    "요청이 너무 큼",
                    "<p>제출한 폼의 크기가 너무 큽니다.</p>",
                )
                return

            body = self.rfile.read(content_length)
            try:
                form_fields = parse_qsl(
                    body.decode("utf-8"),
                    keep_blank_values=True,
                )
            except UnicodeDecodeError:
                self._send_page(
                    400,
                    "잘못된 요청",
                    "<p>폼 데이터는 UTF-8이어야 합니다.</p>",
                )
                return
            url = None
            for name, value in form_fields:
                if name == "url":
                    url = value
                    break
            if url is None:
                self._send_page(
                    400,
                    "잘못된 요청",
                    "<p>줄일 URL을 입력해 주세요.</p>",
                )
                return
            try:
                base_url = self._external_base_url()
                code = active_shortener.shorten(url)
            except ValueError as error:
                self._send_page(
                    400,
                    "입력 오류",
                    self._home_content(
                        f'<p role="alert">오류: {escape(str(error))}</p>'
                    ),
                )
                return

            short_url = f"{base_url}/{code}"
            content = (
                '<p>짧은 링크가 준비되었습니다.</p>'
                f'<p><a href="{escape(short_url, quote=True)}">'
                f"{escape(short_url)}</a></p>"
                f'<p>원래 URL: <a href="{escape(url, quote=True)}">'
                f"{escape(url)}</a></p>"
                '<p><a href="/">다른 URL 줄이기</a></p>'
            )
            self._send_page(200, "짧은 링크", content)

        def _table_content(self, base_url: str) -> str:
            table = active_shortener.url_to_code
            if isinstance(table, LinearProbingHashTable):
                return self._linear_table_content(table, base_url)

            sections = [
                f"<p>용량: {table.capacity} · 전체 항목: {len(table)}</p>",
                "<p>각 버킷은 연결 리스트이며, 여러 노드가 있는 버킷은 "
                "해시 충돌이 발생한 체인입니다.</p>",
            ]
            for bucket_index, head in enumerate(table.buckets):
                chain_length = 0
                node = head
                while node is not None:
                    chain_length += 1
                    node = node.next

                collision_note = (
                    " · collision chain"
                    if chain_length > 1
                    else ""
                )
                sections.append(
                    f'<section class="bucket"><h2>Bucket {bucket_index} · '
                    f"chain length: {chain_length}{collision_note}</h2>"
                )
                if head is None:
                    sections.append('<div class="node-chain">NULL</div></section>')
                    continue

                sections.append('<div class="node-chain">')
                node = head
                node_number = 1
                while node is not None:
                    code = node.value
                    if not isinstance(code, str):
                        raise TypeError("stored short code must be a string")
                    url = node.key
                    short_url = f"{base_url}/{code}"
                    sections.append(
                        f'<article class="node"><h3>Node {node_number}</h3><dl>'
                        f"<dt>URL key</dt><dd>{escape(url)}</dd>"
                        f"<dt>Short code</dt><dd>{escape(code)}</dd>"
                        f'<dt>Short link</dt><dd><a href="'
                        f'{escape(short_url, quote=True)}">'
                        f"{escape(short_url)}</a></dd>"
                        f"<dt>Final bucket</dt><dd>{table.hash_key(url)}</dd>"
                        "</dl><details><summary>Horner hash calculation</summary>"
                        f"<p>h = (h * 31 + ord(character)) % {table.capacity}</p>"
                        "<ol>"
                    )
                    for character, previous, current in table.hash_steps(url):
                        formula = (
                            f"({previous} * 31 + ord({character!r})) "
                            f"% {table.capacity} = {current}"
                        )
                        sections.append(f"<li><code>{escape(formula)}</code></li>")
                    sections.append("</ol></details></article>")
                    node = node.next
                    if node is not None:
                        sections.append(
                            '<span class="arrow" aria-label="next node">→</span>'
                        )
                    node_number += 1
                sections.append(
                    '<span class="arrow" aria-hidden="true">→</span>NULL'
                    "</div></section>"
                )
            return "".join(sections)

        def _linear_table_content(
            self,
            table: LinearProbingHashTable,
            base_url: str,
        ) -> str:
            sections = [
                f"<p>방식: 선형 탐지 · 용량: {table.capacity} · "
                f"전체 항목: {len(table)}</p>",
                "<p>충돌하면 다음 칸을 확인하고, 마지막 칸 다음에는 0번 칸을 "
                "확인합니다. 모든 칸과 각 저장 키를 찾을 때의 탐색 순서를 표시합니다.</p>",
            ]
            for slot_index, entry in enumerate(table.slots):
                if entry is None:
                    sections.append(
                        f'<section class="bucket"><h2>Slot {slot_index} · '
                        "slot: empty</h2><p>NULL</p></section>"
                    )
                    continue
                code = entry.value
                if not isinstance(code, str):
                    raise TypeError("stored short code must be a string")
                url = entry.key
                initial_index = table.hash_key(url)
                probe_sequence = table.probe_sequence(url)
                if not probe_sequence or probe_sequence[-1] != slot_index:
                    raise RuntimeError("stored key has an invalid probe sequence")
                short_url = f"{base_url}/{code}"
                sections.append(
                    f'<section class="bucket"><h2>Slot {slot_index} · '
                    "slot: occupied</h2>"
                    f'<article class="node"><dl>'
                    f"<dt>URL key</dt><dd>{escape(url)}</dd>"
                    f"<dt>Short code</dt><dd>{escape(code)}</dd>"
                    f'<dt>Short link</dt><dd><a href="'
                    f'{escape(short_url, quote=True)}">'
                    f"{escape(short_url)}</a></dd>"
                    f"<dt>Initial hash index</dt><dd>{initial_index}</dd>"
                    "<dt>Probe sequence</dt><dd>"
                    f"{' → '.join(str(index) for index in probe_sequence)}</dd>"
                    f"<dt>Probes inspected</dt><dd>{len(probe_sequence)}</dd>"
                    f"<dt>Final slot</dt><dd>{slot_index}</dd>"
                    "</dl><details><summary>Horner hash calculation</summary>"
                    f"<p>h = (h * 31 + ord(character)) % {table.capacity}</p>"
                    "<ol>"
                )
                for character, previous, current in table.hash_steps(url):
                    formula = (
                        f"({previous} * 31 + ord({character!r})) "
                        f"% {table.capacity} = {current}"
                    )
                    sections.append(f"<li><code>{escape(formula)}</code></li>")
                sections.append("</ol></details></article></section>")
            return "".join(sections)

    return _ShortenerHTTPServer(host, port, ShortenerHandler, active_shortener)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the URL shortener web server.")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--method",
        choices=("chaining", "linear"),
        default="chaining",
    )
    arguments = parser.parse_args()

    server = create_server(
        host=arguments.host,
        port=arguments.port,
        method=arguments.method,
    )
    print(f"URL shortener listening on http://{arguments.host}:{arguments.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
