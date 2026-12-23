# Validação técnica da versão 1.0

Validação de desenvolvimento: 21/12/2026. Validação local pelo autor no Windows: 22/12/2026.

- Suíte automatizada: 56 testes Python (unittest) aprovados em ambiente Linux/Python 3.12.
- Recuperação sintética: 24 de 25 perguntas respondíveis com documento correto no primeiro resultado e também entre os quatro primeiros; MRR@4 = 0,96. Cinco de cinco perguntas fora da base tiveram abstenção.
- Caso de falha preservado: "Qual a frequência do teste de restauração?" não recuperou a política esperada (documento usa a expressão "testar a restauração mensalmente"). A normalização lexical é limitada.
- Teste de API local: HTML/CSS/JS, importação, cadastro, exclusão, consulta, abstenção e fallback por indisponibilidade de IA.
- Verificação de sintaxe JavaScript: node --check aprovado no ambiente de desenvolvimento. Node.js não é necessário para executar a aplicação.
- PDF opcional: PDF textual de teste criado temporariamente, extraído com pypdf e indexado no ambiente de desenvolvimento; não há validação de todos os layouts de PDF.
- Perguntas sugeridas verificadas pelo motor de recuperação: backup (retenção de 30 dias), phishing e SLA crítico. Pergunta sobre capital da Noruega recusada.
- Windows: 56/56 testes aprovados em 61,219 segundos, conforme saída de terminal fornecida pelo autor.
- Interface no navegador Windows: carregamento da base demonstrativa, consulta, cadastro e importação de texto confirmados pelo autor.
- Ollama real (qwen2.5:0.5b): três respostas demonstrativas observadas, além de testes automatizados com protocolo simulado.

## Evidências de uso local

| Cenário fictício | Resultado observado | Limitação |
|---|---|---|
| Retenção de backups | 30 dias, fonte [2] | Caso pontual |
| Pergunta fora da base | Abstenção, nenhuma fonte | Não garante abstenção universal |
| Auxílio mensal de trabalho remoto | R$ 250,00, fonte [11] | Fonte [5] adicional não sustenta o valor |
| Orçamento individual de certificações | R$ 1.800,00/ano, fonte [12] | Arquivo importado com nome treinamento.txt.txt; o nome original é preservado |

A extensão duplicada não impediu a importação. Para uma apresentação mais limpa, recomenda-se nomear o arquivo treinamento.txt antes de importar. O código funcional permanece o mesmo da versão testada. As evidências acima são observações fornecidas pelo autor, não uma auditoria independente. Consulte a aba Actions do repositório para os resultados da matriz de CI.

As métricas são de um corpus artificial pequeno, desenvolvido em conjunto com as perguntas. Não medem qualidade em produção, impacto comercial ou acurácia de IA generativa.
