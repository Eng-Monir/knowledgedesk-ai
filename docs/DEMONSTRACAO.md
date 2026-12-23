# Roteiro de entrevista — KnowledgeDesk AI

1. Explique o problema: procedimentos fragmentados dificultam localizar a política correta.
2. Carregue os dez documentos fictícios. Mostre o total de documentos e trechos.
3. Pergunte "Qual é o prazo de retenção dos backups?" no modo extrativo. Abra o documento e confirme a retenção de 30 dias.
4. Pergunte "O que fazer ao identificar phishing?" e examine os trechos e IDs.
5. Repita a pergunta com IA generativa local, caso Ollama esteja disponível; a resposta pode demorar. Confira conteúdo e referências, não somente a existência do ID.
6. Pergunte "Qual é a capital da Noruega?" e mostre a abstenção.
7. Importe um TXT ou DOCX com uma política fictícia, teste recuperação e exclua-o se desejar.
8. Rode TESTAR.bat e AVALIAR.bat. Explique as métricas de recuperação e as limitações da amostra.
9. Mostre a arquitetura: ingestão, segmentação, SQLite, BM25, contexto e geração opcional.

## Explicação profissional

A aplicação usa recuperação aumentada por geração quando o modo generativo está selecionado. O motor BM25 calcula relevância lexical; a etapa de geração não treina um modelo. Os identificadores tornam a resposta inspecionável, mas não garantem que toda afirmação tenha evidência. A validação do modelo impede referências inexistentes e funciona com fallback explícito. O sistema pode funcionar totalmente sem Ollama por seleção extrativa de trechos.

## Evidências para coletar no Windows

- Tela inicial com a base demonstrativa carregada.
- Pergunta de backup com referência e texto.
- Pergunta fora da base com abstenção.
- Resposta real do Ollama, se disponível; anote tempo, modelo e eventuais erros.
- Resultado dos testes automatizados.
- Resultado da avaliação sintética. O relatório identifica a pergunta que não recuperou o documento esperado.

Não invente economia operacional, clientes, implantação real ou acurácia do LLM. O projeto é demonstrativo e as métricas são da amostra de recuperação.
