# KnowledgeDesk AI 1.0

**Assistente de conhecimento corporativo com recuperação aumentada por geração (RAG).** Projeto demonstrativo do portfólio de Monir Sayjari, 2026.

KnowledgeDesk AI centraliza manuais, procedimentos e políticas, recupera trechos relevantes para uma pergunta e, opcionalmente, usa um modelo de linguagem local para sintetizar a resposta. O usuário pode conferir os trechos e IDs das fontes. O modo padrão não depende de IA generativa: ele seleciona e exibe trechos textuais.

## Início rápido — Windows

1. Extraia o ZIP e abra a pasta KnowledgeDesk_AI.
2. Clique duas vezes em **INICIAR.bat**. Mantenha o terminal aberto.
3. Abra http://127.0.0.1:8780 se o navegador não abrir.
4. Clique em **Carregar base demonstrativa**. Dez documentos fictícios serão indexados.
5. Teste uma das perguntas sugeridas no modo Busca e evidências.
6. Com Ollama aberto e o modelo Qwen 2.5 0.5B já instalado, selecione IA generativa local e faça a mesma pergunta.
7. Confira as referências, volte ao modo extrativo e teste uma pergunta fora da base.
8. Execute **TESTAR.bat** e **AVALIAR.bat** depois de fechar a aplicação, se desejar.

Alternativa: `python server.py` em um terminal dentro da pasta, depois abra o endereço no navegador. Linux/macOS: `python3 server.py`.

Requisitos: Python 3.11 ou 3.12, navegador moderno. Para o modo extrativo e os testes, **não é necessário instalar nenhuma biblioteca adicional**. Não há cobrança de API, Replit, Node.js, Docker, banco externo nem serviço de nuvem. O modo generativo exige Ollama e um modelo local previamente instalado; não baixa modelos automaticamente.

## Funcionalidades

- Cadastro de texto e importação de TXT, MD, CSV e DOCX, além de PDF textual opcional.
- Segmentação do conteúdo em trechos de até 520 caracteres com sobreposição de até 75 caracteres e posição no texto.
- Persistência em SQLite, deduplicação SHA-256, exclusão em cascata e consulta a documentos.
- Recuperação lexical BM25 com normalização de acentos, lista de palavras comuns e normalização de termos limitada.
- Busca de até quatro trechos e modo extrativo com referência ao ID do trecho.
- Geração opcional por Ollama, com até dois trechos recuperados e saída JSON estruturada.
- Validação de IDs de fontes retornados pelo modelo; fallback explícito à busca extrativa se a geração falhar.
- Interface responsiva, busca na biblioteca, indicadores, base fictícia e fontes visíveis.
- Avaliação sintética reproduzível e testes automatizados de API, persistência, recuperação, formato e validação básica.

## Arquitetura

```mermaid
flowchart LR
    D[Documentos] --> I[Ingestão e segmentação]
    I --> DB[(SQLite)]
    Q[Pergunta] --> R[Recuperação BM25]
    DB --> R
    R --> E[Resposta extrativa]
    R --> L[Ollama local opcional]
    L --> V[Validação de IDs]
    V --> O[Resposta e fontes]
    E --> O
```

| Arquivo | Responsabilidade |
|---|---|
| knowledge.py | Leitura de documentos, armazenamento, recuperação BM25 e resposta extrativa |
| local_ai.py | Integração HTTP local, esquema JSON, validação e tratamento de falhas |
| server.py | API HTTP, controles de Host e origem, interface web |
| demo.py | Políticas fictícias de TI, segurança e operações |
| evaluate.py | Avaliação de recuperação com rótulos conhecidos |
| tests/ | Testes automatizados |
| static/ | HTML, CSS e JavaScript sem CDN ou pacote externo |
| .github/workflows/ci.yml | Matriz de CI Linux/Windows e Python 3.11/3.12 |

## Arquivos e limites

TXT, MD e CSV devem estar em UTF-8. DOCX é extraído do XML de texto (não interpreta imagens, diagramas ou formatação complexa). PDF é opcional: para habilitá-lo, instale `pypdf` com `python -m pip install pypdf`; não é necessário para os demais recursos. PDF protegido, acima de 30 páginas ou sem texto extraível não é aceito. Não há OCR. Não importe PDFs ou DOCX de origem desconhecida; o parser não é isolado em sandbox.

Limites: 1 MB por arquivo, 80 mil caracteres por documento, 100 documentos na base, 500 caracteres por pergunta. O banco é criado em data/ e ignorado pelo Git. Nenhum documento real é enviado a APIs externas pela aplicação. Configure e use apenas modelos locais, não modelos de nuvem. Não inclua dados confidenciais.

## IA generativa local

A aplicação chama exclusivamente HTTP de loopback do Ollama (`127.0.0.1:11434/api/generate`), sem proxy ou redirecionamentos, com esquema de saída JSON, contexto de 2048 tokens, até 160 tokens de saída, temperatura 0 e timeout de 300 segundos. O modelo é solicitado com keep_alive=0 para liberar memória após a geração. A primeira execução pode demorar mais.

O modelo padrão é `qwen2.5:0.5b`. Caso já tenha Ollama mas ainda não tenha o modelo, o comando opcional é `ollama pull qwen2.5:0.5b`. Em CMD, para trocar o modelo: `set KNOWLEDGEDESK_MODEL=nome-do-modelo-local` e depois `python server.py`.

O modelo recebe apenas a pergunta e os dois trechos mais bem ranqueados. A instrução trata textos recuperados como dados, não comandos. A validação confirma que as referências existem no contexto; **não garante veracidade, suficiência da evidência nem proteção completa contra prompt injection**. A resposta deve ser conferida por uma pessoa. A aplicação não executa ferramentas ou ações sugeridas pelo modelo. Modo extrativo não é uma síntese gerada por IA.

## Avaliação e testes

```cmd
python -m unittest discover -s tests -v
python evaluate.py
```

O corpus demonstrativo tem 10 políticas originais fictícias. A avaliação manualmente rotulada contém 25 perguntas respondíveis e cinco fora da base. O relatório em docs/avaliacao_sintetica.json inclui todos os resultados, inclusive falhas. Hit@1 e Hit@4 medem a presença do documento esperado nas primeiras posições; MRR@4 mede a posição recíproca média. Esses números avaliam recuperação lexical, não a precisão factual das respostas geradas, nem desempenho com dados reais. Corpus, perguntas e normalização foram desenvolvidos juntos: não são uma avaliação externa independente.

A suíte passou **56/56 testes** em Linux/Python 3.12 e no Windows do autor (61,219 segundos). A integração Ollama, além dos testes com protocolo simulado, foi exercitada no navegador do autor com o modelo local Qwen 2.5 0.5B: retenção de backups, auxílio remoto e orçamento de certificações. Uma pergunta sem evidência recebeu abstenção. Uma resposta citou também uma fonte secundária que não sustentava o valor informado; a validação de IDs não garante relevância semântica. Veja [o relatório de validação](docs/VALIDACAO.md) e [os resultados reproduzíveis](docs/avaliacao_sintetica.json). A matriz GitHub Actions executa a suíte e a avaliação em Linux e Windows nas versões Python 3.11 e 3.12; consulte a aba Actions para os resultados.

## Segurança e limitações

Servidor exclusivamente local sem autenticação multiusuário, cifragem de banco ou isolamento de uploads. Não publique o aplicativo na internet com documentos internos. Há validação de entrada, limite de payload, consultas SQL parametrizadas, CSP e restrição de origem/Host, mas não substituem auditoria de produção. BM25 é busca lexical (não embeddings nem banco vetorial); sinônimos, flexões, ambiguidades e perguntas fora do domínio podem causar falhas. A regra de abstenção é heurística, não detector infalível. A IA gerada também pode citar trechos pouco relevantes.

Evoluções possíveis: recuperação híbrida lexical + vetorial, re-ranking, avaliações independentes de grounding, OCR, autenticação e autorização por documento, proteção de PII, controle de acesso e implantação segura. Nenhuma dessas evoluções é alegada como implementada.

## Licença e autoria

Projeto demonstrativo independente de portfólio de Monir Sayjari. Os documentos de demonstração são fictícios e não descrevem políticas de uma empresa real.
