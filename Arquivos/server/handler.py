"""Handler HTTP do servidor com roteamento, SSE e proteção anti-traversal."""
import http.server
import json
import mimetypes
import queue
import urllib.parse
from typing import Any

from correios.cards import estado_vazio_html
from correios.icons import ICON_SPRITE

from .config import ServerConfig
from .logger import ServerLogQueue, logger
from .security import host_permitido, ip_na_rede_local, origem_confiavel, resolve_public_path
from .service import UpdateManager


class RastreioRequestHandler(http.server.SimpleHTTPRequestHandler):
    """Handler HTTP customizado para o painel de rastreio e frete."""

    # Referências globais/padrão injetáveis pelo servidor
    server_config: ServerConfig = ServerConfig()
    log_queue: ServerLogQueue = ServerLogQueue()
    update_manager: UpdateManager | None = None

    # Cabeçalhos de segurança de toda resposta. Script e estilo só do próprio site: nenhuma página tem
    # <script>/<style> inline, on...= nem style= (os testes de test_paginas_csp.py seguram isso).
    CABECALHOS_DE_SEGURANCA = (
        ("X-Content-Type-Options", "nosniff"),
        ("X-Frame-Options", "DENY"),
        ("Referrer-Policy", "same-origin"),
        (
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self'; "
            "img-src 'self' data:; connect-src 'self'; font-src 'self'; frame-ancestors 'none'; "
            "object-src 'none'; base-uri 'self'; form-action 'self'",
        ),
    )

    def end_headers(self) -> None:
        """Não envia CORS: o painel é same-origin, nenhum outro site pode ler respostas.

        Manda os cabeçalhos de segurança em toda resposta (impede que outro site embuta o painel num frame).
        """
        for nome, valor in self.CABECALHOS_DE_SEGURANCA:
            self.send_header(nome, valor)
        super().end_headers()

    def _recusar_ip_externo(self) -> bool:
        """Responde 403 e devolve True se o cliente não estiver na rede local."""
        endereco = self.client_address[0] if self.client_address else ""
        if ip_na_rede_local(endereco):
            return False
        self._send_json_response({"sucesso": False, "erro": "Acesso negado"}, status=403)
        return True

    def _recusar_host_estranho(self) -> bool:
        """Responde 403 e devolve True se o Host não for este servidor (anti DNS rebinding).

        Exige exatamente um cabeçalho Host, válido: ausente ou duplicado é recusado.
        """
        valores = self._valores_host()
        if len(valores) == 1 and host_permitido(valores[0], self.server_config.port, self.server_config.host):
            return False
        self._send_json_response({"sucesso": False, "erro": "Host não permitido"}, status=403)
        return True

    def _valores_host(self) -> list[str]:
        """Todos os valores do cabeçalho Host (o http.server devolve um Message com get_all)."""
        if hasattr(self.headers, "get_all"):
            return self.headers.get_all("Host", [])
        valor = self.headers.get("Host")
        return [] if valor is None else [valor]

    def do_OPTIONS(self) -> None:
        """Responde requisições OPTIONS sem liberar CORS."""
        if self._recusar_ip_externo() or self._recusar_host_estranho():
            return
        self.send_response(200)
        self.end_headers()

    def do_HEAD(self) -> None:
        """HEAD não é usado pelo painel; sem isso o SimpleHTTPRequestHandler serviria arquivos da pasta."""
        if self._recusar_ip_externo() or self._recusar_host_estranho():
            return
        self.send_response(405)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def do_GET(self) -> None:
        """Roteia requisições GET."""
        if self._recusar_ip_externo() or self._recusar_host_estranho():
            return
        clean_path = self.path.split("?")[0].strip()

        # Rota 1: Streaming de logs via Server-Sent Events (SSE)
        if clean_path == "/logs":
            self._handle_sse_logs()
            return

        # Rota 2: Consulta do timer de próxima atualização
        if clean_path == "/proxima-atualizacao":
            self._handle_proxima_atualizacao()
            return

        # Rota 3: Status geral da API interna
        if clean_path == "/api/status":
            self._handle_api_status()
            return

        # Rota 4: Página principal do painel (/ ou /relatorio_rastreio.html)
        html_file = self.server_config.html_file
        if clean_path in ("/", f"/{html_file}"):
            self._serve_main_html()
            return

        # Rota 5: Arquivos estáticos e relatórios auxiliares (validando segurança)
        self._serve_static_file(clean_path)

    def do_POST(self) -> None:
        """Roteia requisições POST, só da rede local e só de origem própria (anti-CSRF)."""
        if self._recusar_ip_externo() or self._recusar_host_estranho():
            return
        if not origem_confiavel(
            host=self.headers.get("Host", ""),
            origin=self.headers.get("Origin"),
            referer=self.headers.get("Referer"),
        ):
            self._send_json_response({"sucesso": False, "erro": "Origem não permitida"}, status=403)
            return
        clean_path = self.path.split("?")[0].strip()

        if clean_path == "/atualizar":
            self._handle_atualizar()
            return

        if clean_path == "/regerar":
            self._handle_regerar()
            return

        self._send_json_response({"sucesso": False, "erro": "Rota não encontrada"}, status=404)

    # ---------------------------------------------------------
    # Handlers Internos de Rotas
    # ---------------------------------------------------------

    def _handle_sse_logs(self) -> None:
        """Gerencia o streaming SSE de logs."""
        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream; charset=utf-8")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("Connection", "keep-alive")
        self.end_headers()

        # Cada conexão tem a sua fila: todas as abertas recebem todas as linhas de log
        minha_fila = self.log_queue.inscrever()
        try:
            while True:
                try:
                    message = minha_fila.get(timeout=1.0)
                    line = f"data: {message}\n\n".encode()
                    self.wfile.write(line)
                    self.wfile.flush()
                except queue.Empty:
                    # Envia heartbeat keep-alive
                    self.wfile.write(b": keep-alive\n\n")
                    self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass
        except Exception as exc:
            logger.debug(f"Conexão SSE encerrada: {exc}")
        finally:
            self.log_queue.cancelar(minha_fila)

    def _handle_proxima_atualizacao(self) -> None:
        """Retorna JSON com remaining e next_time."""
        if self.update_manager:
            data = self.update_manager.get_proxima_atualizacao_info()
        else:
            data = {"remaining": 0, "next_time": "--:--"}
        self._send_json_response(data, status=200)

    def _handle_api_status(self) -> None:
        """Retorna status geral da API."""
        if self.update_manager:
            data = self.update_manager.get_status_info()
        else:
            data = {"sucesso": True, "status": "pronto"}
        self._send_json_response(data, status=200)

    def _handle_atualizar(self) -> None:
        """Dispara atualização se fora do cooldown."""
        if not self.update_manager:
            self._send_json_response({"status": "error", "erro": "UpdateManager inativo"}, status=500)
            return

        rem = self.update_manager.remaining_cooldown()
        if rem > 0:
            self._send_json_response({"remaining": rem}, status=429)
            return

        sucesso = self.update_manager.trigger_update(motivo="SOLICITAÇÃO VIA WEB")
        if sucesso:
            self._send_json_response({"status": "started"}, status=200)
        else:
            rem = self.update_manager.remaining_cooldown()
            self._send_json_response({"remaining": rem, "erro": "Atualização já em andamento"}, status=429)

    def _handle_regerar(self) -> None:
        """Regera o relatório a partir do cache em disco, sem consultar as APIs."""
        if not self.update_manager:
            self._send_json_response({"sucesso": False, "erro": "UpdateManager inativo"}, status=500)
            return

        sucesso, mensagem, restante = self.update_manager.regenerate()
        if restante > 0:
            self._send_json_response({"sucesso": False, "remaining": restante, "erro": mensagem}, status=429)
        elif sucesso:
            self._send_json_response({"sucesso": True, "mensagem": mensagem}, status=200)
        else:
            self._send_json_response({"sucesso": False, "erro": mensagem}, status=409)

    def _serve_main_html(self) -> None:
        """Serve o arquivo HTML principal do painel."""
        caminho_html = self.server_config.base_dir / self.server_config.html_file
        if caminho_html.is_file():
            self._serve_file(caminho_html, content_type="text/html; charset=utf-8")
        else:
            html_msg = (
                "<!DOCTYPE html><html><head><meta charset='utf-8'><title>Painel</title></head>"
                "<body><h2>Painel de Rastreio</h2>"
                f"<p>O arquivo <code>{self.server_config.html_file}</code> ainda não foi gerado.</p>"
                "<p>Clique em Atualizar ou execute a rotina de rastreamento.</p></body></html>"
            )
            self._send_bytes_response(html_msg.encode("utf-8"), content_type="text/html; charset=utf-8", status=200)

    def _serve_static_file(self, requested_url_path: str) -> None:
        """Serve arquivo estático validado contra Path Traversal e arquivos confidenciais."""
        safe_file = resolve_public_path(
            base_dir=self.server_config.base_dir,
            requested_url_path=requested_url_path,
            allowed_extensions=self.server_config.allowed_extensions,
        )

        if not safe_file:
            # Fora da lista de permissão: 404. Tentativa explícita de traversal: 403.
            if ".." in urllib.parse.unquote(requested_url_path):
                self._send_json_response({"sucesso": False, "erro": "Acesso negado"}, status=403)
            elif urllib.parse.urlsplit(requested_url_path).path.startswith("/api/"):
                self._send_json_response({"sucesso": False, "erro": "Arquivo não encontrado"}, status=404)
            else:
                self._send_not_found_page()
            return

        # Determina mimetype
        mime, _ = mimetypes.guess_type(str(safe_file))
        if safe_file.suffix.lower() == ".woff2":
            mime = "font/woff2"  # o registro do Windows nem sempre conhece woff2
        if not mime:
            mime = "application/octet-stream"
        if mime.startswith("text/") or mime in ("application/javascript", "application/json"):
            content_type = f"{mime}; charset=utf-8"
        else:
            content_type = mime

        self._serve_file(safe_file, content_type=content_type)

    # Mesmo CSS e mesmo app.js (tema) das outras páginas, sem nada inline; o estado vazio é o padrão do painel
    PAGINA_NAO_ENCONTRADA = (
        '<!DOCTYPE html><html lang="pt-br"><head><meta charset="UTF-8">'
        '<meta name="viewport" content="width=device-width, initial-scale=1.0">'
        "<title>Página não encontrada</title>"
        '<link rel="stylesheet" href="/web/css/main.css">'
        '<link rel="stylesheet" href="/web/css/components.css"></head>'
        f"<body>{ICON_SPRITE}"
        '<main class="container">'
        + estado_vazio_html(
            "Página não encontrada",
            "O endereço não existe neste painel.",
            acao_href="/relatorio_rastreio.html",  # absoluto: o 404 pode vir de um caminho com subpastas
            acao_rotulo="Voltar ao Painel",
        )
        + '</main><script src="/web/js/app.js"></script></body></html>'
    )

    def _send_not_found_page(self) -> None:
        """404 de página (não de API): HTML simples com link para o Painel, estilo só pelos CSS de web/."""
        self._send_bytes_response(
            self.PAGINA_NAO_ENCONTRADA.encode("utf-8"), content_type="text/html; charset=utf-8", status=404
        )

    def _serve_file(self, file_path, content_type: str = "text/html; charset=utf-8") -> None:
        """Lê e envia arquivo com status 200."""
        try:
            with open(file_path, "rb") as f:
                content = f.read()
            # no-cache: o painel é local e os assets mudam; o navegador sempre revalida
            self._send_bytes_response(content, content_type=content_type, status=200, no_cache=True)
        except Exception as exc:
            logger.error(f"Erro ao ler arquivo {file_path}: {exc}")
            self._send_json_response({"sucesso": False, "erro": "Erro ao carregar arquivo"}, status=500)

    def _send_bytes_response(
        self, content: bytes, content_type: str, status: int = 200, no_cache: bool = False
    ) -> None:
        """Envia resposta binária com código HTTP e cabeçalhos."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(content)))
        if no_cache:
            self.send_header("Cache-Control", "no-cache")
        self.end_headers()
        try:
            self.wfile.write(content)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass

    def _send_json_response(self, data: Any, status: int = 200) -> None:
        """Envia resposta JSON codificada em UTF-8."""
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self._send_bytes_response(body, content_type="application/json; charset=utf-8", status=status)

    def log_message(self, format: str, *args: Any) -> None:
        """Substitui o log padrão de requisições pelo logger configurado."""
        # Evita poluição de SSE heartbeats e debugs excessivos no console
        path = getattr(self, "path", "")
        if path.startswith("/logs") or path.startswith("/proxima-atualizacao"):
            return
        addr = self.client_address[0] if hasattr(self, "client_address") and self.client_address else "127.0.0.1"
        logger.debug(f"{addr} - {format % args}")
