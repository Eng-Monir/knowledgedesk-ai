import base64, io, json, tempfile, threading, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request,urlopen
from knowledge import Store,tokens,split_text,read_document,extractive
from demo import seed
from local_ai import generate
from server import make_server
from evaluate import evaluate

def encoded(raw):return base64.b64encode(raw).decode()
class StorageTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/"db.sqlite")
    def tearDown(self):self.tmp.cleanup()
    def test_empty(self):self.assertEqual(self.db.list(),[])
    def test_roundtrip(self):
        d=self.db.add("Manual","Informação de segurança e backup local.")
        self.assertEqual(self.db.detail(d["id"])["body"],"Informação de segurança e backup local.")
        self.assertEqual(Store(self.db.path).list()[0]["id"],d["id"])
    def test_duplicate(self):
        self.db.add("Manual","Informação de segurança e backup local.")
        with self.assertRaises(ValueError):self.db.add("Outro","Informação de segurança e backup local.")
    def test_delete_cascade(self):
        d=self.db.add("Manual","Informação de segurança e backup local.");self.db.delete(d["id"])
        self.assertEqual(self.db.search("segurança backup"),[])
        with self.db.connect() as c:self.assertEqual(c.execute("SELECT count(*) FROM chunks").fetchone()[0],0)
    def test_unknown(self):
        with self.assertRaises(KeyError):self.db.detail(999)
        with self.assertRaises(KeyError):self.db.delete(999)
    def test_invalid_title(self):
        with self.assertRaises(ValueError):self.db.add("x","Informação de segurança e backup local.")
    def test_invalid_body(self):
        for body in (None,"x","a"*80001,"a"*20+"\0"):
            with self.assertRaises(ValueError):self.db.add("Manual",body)
    def test_seed_idempotent(self):
        self.assertEqual(seed(self.db),10);self.assertEqual(seed(self.db),0);self.assertEqual(len(self.db.list()),10)
    def test_origin(self):
        seed(self.db);self.assertTrue(all(d["origin"]=="demo" for d in self.db.list()))
    def test_query_validation(self):
        for q in (None,"x","a"*501):
            with self.assertRaises(ValueError):self.db.search(q)
    def test_retrieval(self):
        seed(self.db);r=self.db.search("Quando ocorre o backup completo?")
        self.assertEqual(r[0]["title"],"Procedimento de backup")
    def test_accent(self):
        seed(self.db);self.assertTrue(self.db.search("autenticacao multifator"))
    def test_out_of_scope(self):
        seed(self.db);self.assertEqual(self.db.search("capital da Noruega"),[])
    def test_stopwords(self):self.assertEqual(self.db.search("o que é"),[])
    def test_k(self):
        seed(self.db);self.assertLessEqual(len(self.db.search("acesso segurança",k=1)),1)
    def test_source_offsets(self):
        d=self.db.add("Longo","Documento de segurança. "*100)
        r=self.db.search("documento segurança",k=6); body=self.db.detail(d["id"])["body"]
        self.assertTrue(all(body[s["start"]:s["end"]].strip()==s["text"] for s in r))
    def test_sql_literal(self):
        d=self.db.add("'); DROP TABLE documents; --","Documento de segurança e procedimentos.")
        self.assertEqual(len(self.db.list()),1);self.assertIn("DROP",self.db.detail(d["id"])["title"])
    def test_extractive_citations(self):
        seed(self.db);s=self.db.search("backup completo");r=extractive("backup completo",s)
        self.assertEqual(r["mode"],"extractive");self.assertTrue(set(r["citations"])<=set(x["id"] for x in s))
    def test_abstention(self):self.assertEqual(extractive("futebol",[])["citations"],[])
    def test_doc_limit(self):
        for i in range(100):self.db.add("Manual "+str(i),"Documento de teste número "+str(i))
        with self.assertRaises(ValueError):self.db.add("Excesso","Este documento ultrapassa o limite.")
class ImportTests(unittest.TestCase):
    def test_utf8(self):self.assertEqual(read_document("a.txt",encoded("ação".encode())),"ação")
    def test_bom(self):self.assertEqual(read_document("a.md",encoded("texto".encode("utf-8-sig"))),"texto")
    def test_csv(self):self.assertEqual(read_document("a.csv",encoded(b"foo;bar")),"foo;bar")
    def test_invalid_base64(self):
        with self.assertRaises(ValueError):read_document("a.txt","!!!!")
    def test_bad_utf8(self):
        with self.assertRaises(ValueError):read_document("a.txt",encoded(b"\xff"))
    def test_invalid_type(self):
        with self.assertRaises(ValueError):read_document("a.exe",encoded(b"abc"))
    def test_empty_file(self):
        with self.assertRaises(ValueError):read_document("a.txt","")
    def test_size(self):
        with self.assertRaises(ValueError):read_document("a.txt",encoded(b"a"*1000001))
    def test_bad_docx(self):
        with self.assertRaises(ValueError):read_document("a.docx",encoded(b"not zip"))
    def docx(self,xml):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w",zipfile.ZIP_DEFLATED) as z:z.writestr("word/document.xml",xml)
        return encoded(b.getvalue())
    def test_docx(self):
        raw='<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"><w:body><w:p><w:r><w:t>Manual de teste</w:t></w:r></w:p></w:body></w:document>'
        self.assertEqual(read_document("a.docx",self.docx(raw)),"Manual de teste")
    def test_docx_entity(self):
        with self.assertRaises(ValueError):read_document("a.docx",self.docx('<!DOCTYPE foo [<!ENTITY x "abc">]><foo>&x;</foo>'))
    def test_docx_size(self):
        with self.assertRaises(ValueError):read_document("a.docx",self.docx("a"*2000001))
    def test_chunk_bound(self):
        s="palavra "*500; chunks=split_text(s)
        self.assertTrue(all(0<len(c[2])<=520 for c in chunks)); self.assertEqual(chunks[-1][1],len(s))
    def test_tokens(self):self.assertEqual(tokens("Os BACKUPS retidos!"),["backup","reter"])
class FakeOpener:
    def __init__(self,obj):self.obj=obj;self.request=None
    def open(self,req,timeout):self.request=req;return io.BytesIO(json.dumps(self.obj).encode())
class AITests(unittest.TestCase):
    sources=[{"id":1,"text":"O backup é diário."},{"id":2,"text":"O SLA é 2 horas."},{"id":3,"text":"Outro documento."}]
    def test_valid(self):
        f=FakeOpener({"response":json.dumps({"answer":"Backup diário.","citations":[1]})})
        r=generate("Qual backup?",self.sources,opener=f)
        self.assertEqual(r["mode"],"generative-local");self.assertEqual(r["citations"],[1])
        self.assertEqual(f.request.full_url,"http://127.0.0.1:11434/api/generate")
        data=json.loads(f.request.data);self.assertEqual(data["format"]["properties"]["citations"]["items"]["enum"],[1,2])
        self.assertEqual(data["keep_alive"],0)
    def test_unknown_citation(self):
        for cid in (3,999,True,"1"):
            with self.assertRaises(RuntimeError):generate("Backup?",self.sources,opener=FakeOpener({"response":json.dumps({"answer":"Backup.","citations":[cid]})}))
    def test_invalid_json(self):
        with self.assertRaises(RuntimeError):generate("Backup?",self.sources,opener=FakeOpener({"response":"invalid"}))
    def test_truncated(self):
        with self.assertRaises(RuntimeError):generate("Backup?",self.sources,opener=FakeOpener({"done_reason":"length","response":"{}"}))
    def test_cloud(self):
        with self.assertRaises(ValueError):generate("Backup?",self.sources,model="some-cloud")
    def test_no_sources(self):
        with self.assertRaises(ValueError):generate("Backup?",[])
    def test_no_citations(self):
        with self.assertRaises(RuntimeError):generate("Backup?",self.sources,opener=FakeOpener({"response":json.dumps({"answer":"Backup.","citations":[]})}))
class HTTPTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Store(Path(self.tmp.name)/"http.db");self.server=make_server(self.db,0)
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True);self.thread.start()
        self.base=f"http://127.0.0.1:{self.server.server_port}"
    def tearDown(self):
        self.server.shutdown();self.server.server_close();self.thread.join();self.tmp.cleanup()
    def request(self,path,method="GET",data=None,headers=None):
        h=headers or {}; body=None
        if data is not None:h={**h,"Content-Type":"application/json"};body=json.dumps(data).encode()
        with urlopen(Request(self.base+path,data=body,method=method,headers=h),timeout=5) as r:return r.status,r.read(),r.headers
    def obj(self,*args,**kw):return json.loads(self.request(*args,**kw)[1])
    def test_static(self):
        for p in ("/","/app.css","/app.js"): self.assertEqual(self.request(p)[0],200)
    def test_content_security(self):self.assertIn("frame-ancestors 'none'",self.request("/")[2]["Content-Security-Policy"])
    def test_demo(self):self.assertEqual(self.obj("/api/demo","POST",{})["created"],10)
    def test_add_delete(self):
        d=self.obj("/api/documents","POST",{"title":"Manual","text":"Documento para teste da aplicação."})
        self.assertEqual(self.obj("/api/documents/"+str(d["id"]))["title"],"Manual")
        self.obj("/api/documents/"+str(d["id"]),"DELETE");self.assertEqual(self.obj("/api/documents"),[])
    def test_import(self):
        d=self.obj("/api/import","POST",{"name":"manual.txt","data":encoded(b"Documento de teste com informacao.")})
        self.assertEqual(d["title"],"manual.txt")
    def test_ask(self):
        seed(self.db);r=self.obj("/api/ask","POST",{"question":"backup completo"})
        self.assertEqual(r["mode"],"extractive");self.assertTrue(r["sources"])
    def test_abstain(self):
        r=self.obj("/api/ask","POST",{"question":"futebol espanhol","mode":"generative"});self.assertEqual(r["mode"],"abstention")
    def test_fallback(self):
        seed(self.db)
        with patch("server.generate",side_effect=RuntimeError("Ollama offline")):
            r=self.obj("/api/ask","POST",{"question":"backup completo","mode":"generative"})
        self.assertEqual(r["mode"],"extractive");self.assertIn("warning",r)
    def test_generation(self):
        seed(self.db)
        with patch("server.generate",return_value={"mode":"generative-local","answer":"Teste","citations":[1]}):
            self.assertEqual(self.obj("/api/ask","POST",{"question":"backup completo","mode":"generative"})["mode"],"generative-local")
    def test_cross_origin(self):
        with self.assertRaises(HTTPError) as e:self.request("/api/demo","POST",{},{"Origin":"https://example.org"})
        self.assertEqual(e.exception.code,403)
    def test_bad_host(self):
        with self.assertRaises(HTTPError) as e:self.request("/api/documents",headers={"Host":"evil.test"})
        self.assertEqual(e.exception.code,403)
    def test_bad_payload(self):
        with self.assertRaises(HTTPError) as e:self.request("/api/ask","POST",[])
        self.assertEqual(e.exception.code,400)
    def test_bad_route(self):
        with self.assertRaises(HTTPError) as e:self.request("/knowledge.py")
        self.assertEqual(e.exception.code,404)
    def test_missing(self):
        with self.assertRaises(HTTPError) as e:self.request("/api/documents/999")
        self.assertEqual(e.exception.code,404)
class BenchmarkTests(unittest.TestCase):
    def test_evaluation(self):
        r=evaluate();self.assertEqual(r["answerable"],25);self.assertEqual(r["out_of_scope"],5);self.assertGreaterEqual(r["hit_at_4"],20);self.assertEqual(r["out_of_scope_abstained"],5)
if __name__=="__main__":unittest.main()
