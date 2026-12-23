"""KnowledgeDesk AI: HTTP local, biblioteca de documentos e RAG."""
import json, os, threading, socket, sys, webbrowser
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from knowledge import Store, read_document, extractive
from demo import seed
from local_ai import generate
ROOT=Path(__file__).resolve().parent
STATIC={"/":("index.html","text/html"),"/app.js":("app.js","application/javascript"),"/app.css":("app.css","text/css")}
def make_server(store,port=8780):
    lock=threading.Lock()
    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            super().setup(); self.connection.settimeout(15)
        def respond(self,body,ctype,status=200):
            self.send_response(status); self.send_header("Content-Type",ctype+"; charset=utf-8"); self.send_header("Content-Length",str(len(body)))
            for k,v in {"Cache-Control":"no-store","X-Content-Type-Options":"nosniff","X-Frame-Options":"DENY","Referrer-Policy":"no-referrer","Content-Security-Policy":"default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"}.items(): self.send_header(k,v)
            self.end_headers()
            try:self.wfile.write(body)
            except (BrokenPipeError,ConnectionResetError):pass
        def result(self,data,status=200): self.respond(json.dumps(data,ensure_ascii=False).encode(),"application/json",status)
        def route(self,method):
            try:
                hosts={f"127.0.0.1:{self.server.server_port}",f"localhost:{self.server.server_port}"}
                if self.headers.get("Host") not in hosts: raise PermissionError("Host inválido.")
                if method!="GET" and (self.headers.get("Origin") not in (None,*["http://"+h for h in hosts]) or self.headers.get("Sec-Fetch-Site")=="cross-site"): raise PermissionError("Origem inválida.")
                path=urlsplit(self.path).path
                parts=path.strip("/").split("/")
                did=int(parts[2]) if len(parts)==3 and parts[:2]==["api","documents"] and parts[2].isdigit() else None
                if method=="GET":
                    if path in STATIC:
                        name,ctype=STATIC[path]; return self.respond((ROOT/"static"/name).read_bytes(),ctype)
                    if path=="/api/documents": return self.result(store.list())
                    if did is not None:return self.result(store.detail(did))
                if method=="DELETE" and did is not None:store.delete(did); return self.result({"deleted":did})
                if method=="POST":
                    if self.headers.get("Content-Type","").split(";")[0]!="application/json": raise ValueError("Use JSON.")
                    n=int(self.headers.get("Content-Length","0"))
                    if not 0<n<=1_500_000:raise ValueError("Tamanho de requisição inválido.")
                    p=json.loads(self.rfile.read(n))
                    if not isinstance(p,dict):raise ValueError("Objeto JSON esperado.")
                    if path=="/api/demo":return self.result({"created":seed(store)},201)
                    if path=="/api/documents":return self.result(store.add(p.get("title"),p.get("text")),201)
                    if path=="/api/import":return self.result(store.add(p.get("name"),read_document(p.get("name"),p.get("data"))),201)
                    if path=="/api/ask":
                        q=p.get("question")
                        mode=p.get("mode","extractive")
                        if mode not in ("extractive","generative"):raise ValueError("Modo inválido.")
                        results=store.search(q)
                        answer=extractive(q,results)
                        if mode=="generative" and results:
                            if not lock.acquire(False):return self.result({"error":"Uma geração já está em andamento."},409)
                            try:
                                answer=generate(q,results)
                            except (ValueError,RuntimeError) as e:answer["warning"]=str(e)
                            finally:lock.release()
                        return self.result({**answer,"sources":results})
                return self.result({"error":"Rota inexistente."},404)
            except PermissionError as e:return self.result({"error":str(e)},403)
            except KeyError:return self.result({"error":"Documento não encontrado."},404)
            except (ValueError,UnicodeError,OverflowError) as e:return self.result({"error":str(e)},400)
            except (socket.timeout,TimeoutError):return self.result({"error":"Tempo esgotado na leitura."},408)
            except Exception:return self.result({"error":"Erro interno."},500)
        def do_GET(self):self.route("GET")
        def do_POST(self):self.route("POST")
        def do_DELETE(self):self.route("DELETE")
    return ThreadingHTTPServer(("127.0.0.1",port),Handler)
if __name__=="__main__":
    db=Store(os.environ.get("KNOWLEDGEDESK_DB",str(ROOT/"data/knowledge.db")))
    server=make_server(db,int(os.environ.get("KNOWLEDGEDESK_PORT","8780")))
    print(f"KnowledgeDesk AI: http://127.0.0.1:{server.server_port}\nCtrl+C para encerrar.",flush=True)
    if "--open" in sys.argv: threading.Timer(0.6,lambda:webbrowser.open(f"http://127.0.0.1:{server.server_port}")).start()
    try:server.serve_forever()
    except KeyboardInterrupt:pass
    finally:server.server_close()
