"""Persistent document store and lightweight, lexical RAG retrieval."""
import base64, binascii, hashlib, io, math, re, sqlite3, unicodedata, zipfile
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from xml.etree import ElementTree as ET

MAX_FILE=1_000_000
MAX_TEXT=80_000
MAX_DOCS=100
STOP=set("a o as os da do das dos de em um uma uns umas e ou que qual quais como por para pelo pela no na nos nas ao aos se com sobre me meu minha voce eu ele ela eles elas quando onde quanto quais seria sao ser esta este isso foi tem posso pode devo fazer preciso gostaria saber diga explique informa informar".split())
ALIASES={"backups":"backup","retencao":"reter","retidos":"reter","retido":"reter","criticos":"critico","criticas":"critico","critica":"critico","incidentes":"incidente","acessos":"acesso","documentos":"documento","chamados":"chamado","senhas":"senha","mudancas":"mudanca","equipamentos":"equipamento","colaboradores":"colaborador","classificados":"classificacao","classificar":"classificacao"}
def tokens(text):
    s=unicodedata.normalize("NFKD",text.lower())
    s="".join(c for c in s if not unicodedata.combining(c))
    return [ALIASES.get(w,w) for w in re.findall(r"[a-z0-9]+",s) if w not in STOP and len(w)>1]

def split_text(text, limit=520, overlap=75):
    # Sentence/paragraph-aware, bounded chunks and stable character offsets.
    text=text.replace("\r\n","\n").replace("\r","\n")
    out=[]; pos=0
    while pos<len(text):
        end=min(len(text),pos+limit)
        if end<len(text):
            candidates=[text.rfind(s,pos+limit//2,end) for s in ("\n",". ","; "," ")]
            boundary=max(candidates)
            if boundary>pos: end=boundary+1
        snippet=text[pos:end].strip()
        if snippet: out.append((pos,end,snippet))
        if end==len(text): break
        pos=max(pos+1,end-overlap)
    return out

def read_document(name, encoded):
    if not isinstance(name,str) or not isinstance(encoded,str): raise ValueError("Arquivo inválido.")
    if len(encoded)>((MAX_FILE+2)//3)*4: raise ValueError("Arquivo acima de 1 MB.")
    try: raw=base64.b64decode(encoded,validate=True)
    except (ValueError,binascii.Error): raise ValueError("Codificação inválida.") from None
    if not raw or len(raw)>MAX_FILE: raise ValueError("Arquivo vazio ou acima de 1 MB.")
    suffix=Path(name).suffix.lower()
    if suffix in (".txt",".md",".csv"):
        try: txt=raw.decode("utf-8-sig")
        except UnicodeError: raise ValueError("Salve o arquivo como UTF-8.") from None
    elif suffix==".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(raw)) as z:
                info=z.getinfo("word/document.xml")
                if info.file_size>2_000_000: raise ValueError("DOCX expandido acima do limite.")
                xml=z.read(info)
                if b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper(): raise ValueError("XML não permitido.")
                tree=ET.fromstring(xml)
                ns={"w":"http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
                txt="\n".join("".join(t.text or "" for t in p.findall(".//w:t",ns)) for p in tree.findall(".//w:p",ns))
        except (zipfile.BadZipFile,KeyError,ET.ParseError,RuntimeError,NotImplementedError): raise ValueError("DOCX inválido.") from None
    elif suffix==".pdf":
        try: from pypdf import PdfReader
        except ImportError: raise ValueError("PDF opcional: instale pypdf ou converta o documento em TXT UTF-8.") from None
        try:
            reader=PdfReader(io.BytesIO(raw),strict=False)
            if reader.is_encrypted or len(reader.pages)>30: raise ValueError("PDF protegido ou acima de 30 páginas.")
            pages=[]
            for i,page in enumerate(reader.pages,1):
                t=page.extract_text() or ""
                if t.strip(): pages.append(f"Página {i}\n"+t)
                if sum(map(len,pages))>MAX_TEXT: raise ValueError("Texto acima de 80 mil caracteres.")
            txt="\n\n".join(pages)
        except ValueError: raise
        except Exception: raise ValueError("Não foi possível extrair o PDF.") from None
    else: raise ValueError("Use TXT, MD, CSV, DOCX ou PDF textual (opcional).")
    return txt

class Store:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript("""CREATE TABLE IF NOT EXISTS documents(id INTEGER PRIMARY KEY AUTOINCREMENT,title TEXT NOT NULL,body TEXT NOT NULL,digest TEXT UNIQUE NOT NULL,origin TEXT NOT NULL,created TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY AUTOINCREMENT,doc_id INTEGER NOT NULL REFERENCES documents(id) ON DELETE CASCADE,ordinal INTEGER NOT NULL,start INTEGER NOT NULL,end INTEGER NOT NULL,text TEXT NOT NULL);
            CREATE INDEX IF NOT EXISTS chunks_doc ON chunks(doc_id);""")
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=10)
        c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON")
        try:
            with c: yield c
        finally: c.close()
    def add(self,title,body,origin="local"):
        if not isinstance(title,str) or not 2<=len(title.strip())<=120: raise ValueError("Título deve ter 2 a 120 caracteres.")
        if not isinstance(body,str): raise ValueError("Texto inválido.")
        body=body.replace("\r\n","\n").replace("\r","\n").strip()
        if not 20<=len(body)<=MAX_TEXT or "\x00" in body: raise ValueError("Texto deve ter 20 a 80 mil caracteres, sem bytes nulos.")
        title=title.strip()
        digest=hashlib.sha256(body.encode()).hexdigest()
        chunks=split_text(body)
        with self.connect() as c:
            c.execute("BEGIN IMMEDIATE")
            if c.execute("SELECT 1 FROM documents WHERE digest=?",(digest,)).fetchone(): raise ValueError("Documento com conteúdo duplicado.")
            if c.execute("SELECT COUNT(*) FROM documents").fetchone()[0]>=MAX_DOCS: raise ValueError("Limite de 100 documentos.")
            did=c.execute("INSERT INTO documents(title,body,digest,origin) VALUES (?,?,?,?)",(title,body,digest,origin)).lastrowid
            c.executemany("INSERT INTO chunks(doc_id,ordinal,start,end,text) VALUES (?,?,?,?,?)",[(did,i,s,e,t) for i,(s,e,t) in enumerate(chunks,1)])
        return {"id":did,"title":title,"chunks":len(chunks)}
    def list(self):
        with self.connect() as c:
            return [dict(r) for r in c.execute("SELECT d.id,d.title,d.origin,d.created,length(d.body) AS chars,COUNT(ch.id) AS chunks FROM documents d LEFT JOIN chunks ch ON ch.doc_id=d.id GROUP BY d.id ORDER BY d.id DESC")]
    def delete(self,did):
        with self.connect() as c:
            if not c.execute("DELETE FROM documents WHERE id=?",(did,)).rowcount: raise KeyError(did)
    def detail(self,did):
        with self.connect() as c:
            r=c.execute("SELECT id,title,body,origin FROM documents WHERE id=?",(did,)).fetchone()
            if not r: raise KeyError(did)
            return dict(r)
    def search(self,question,k=4):
        if not isinstance(question,str) or not 3<=len(question.strip())<=500: raise ValueError("Pergunta de 3 a 500 caracteres.")
        query=set(tokens(question))
        if not query: return []
        with self.connect() as c:
            rows=[dict(r) for r in c.execute("SELECT ch.id,ch.doc_id,ch.ordinal,ch.start,ch.end,ch.text,d.title FROM chunks ch JOIN documents d ON d.id=ch.doc_id")]
        if not rows: return []
        tf=[Counter(tokens(r["title"]+" "+r["text"])) for r in rows]
        avg=sum(sum(t.values()) for t in tf)/len(tf) or 1
        df={q:sum(q in t for t in tf) for q in query}
        results=[]
        for r,t in zip(rows,tf):
            matches=query.intersection(t)
            # A cap on weak single-token collisions prevents some unsupported answers.
            if len(matches)<min(2,len(query)) or len(matches)/len(query)<0.25: continue
            score=sum(math.log(1+(len(rows)-df[q]+.5)/(df[q]+.5))*t[q]*2.2/(t[q]+1.2*(.25+.75*sum(t.values())/avg)) for q in matches)
            if score>0:
                r.update(score=round(score,4),matched=sorted(matches)); results.append(r)
        return sorted(results,key=lambda x:(-x["score"],x["id"]))[:k]

def extractive(question,sources):
    if not sources: return {"mode":"abstention","answer":"Não encontrei evidências suficientes na base para esta pergunta. Adicione um documento relevante ou reformule.","citations":[]}
    q=set(tokens(question)); options=[]
    for r in sources:
        sentences=re.split(r"(?<=[.!?])\s+|\n+",r["text"])
        ranked=sorted((s.strip() for s in sentences if len(s.strip())>=15),key=lambda s:-len(q.intersection(tokens(s))))
        if ranked and q.intersection(tokens(ranked[0])):
            options.append((r,ranked[0]))
    if not options: return {"mode":"abstention","answer":"Os trechos recuperados não bastam para uma resposta direta.","citations":[]}
    seen=set(); lines=[]; ids=[]
    for r,s in options:
        if s in seen: continue
        seen.add(s); lines.append(f'[{r["id"]}] {s}'); ids.append(r["id"])
        if len(lines)==3: break
    return {"mode":"extractive","answer":"Trechos relevantes da base:\n"+"\n".join(lines),"citations":ids}
