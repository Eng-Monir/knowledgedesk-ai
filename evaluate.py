"""Synthetic retrieval evaluation: deliberately small; not a production benchmark."""
import json,tempfile,time
from pathlib import Path
from knowledge import Store,extractive
from demo import seed
CASES=[
("Qual o mínimo de caracteres da senha corporativa?","Política de acesso e senhas"),
("A autenticação multifator é obrigatória para acessos remotos?","Política de acesso e senhas"),
("Qual equipe aprova permissões de administradores?","Política de acesso e senhas"),
("Qual é o prazo de retenção dos backups?","Procedimento de backup"),
("Quando ocorre o backup completo?","Procedimento de backup"),
("Qual a frequência do teste de restauração?","Procedimento de backup"),
("O que fazer ao identificar phishing?","Resposta a incidentes de segurança"),
("Em quanto tempo escalar incidente crítico ao coordenador?","Resposta a incidentes de segurança"),
("Qual o SLA de chamados críticos?","Catálogo de atendimento e SLA"),
("Qual o prazo dos chamados de prioridade alta?","Catálogo de atendimento e SLA"),
("SLA contado em horas corridas?","Catálogo de atendimento e SLA"),
("Qual equipe recebe falha da VPN?","Manual de trabalho remoto"),
("Após quantos minutos de inatividade a tela bloqueia?","Manual de trabalho remoto"),
("Quais são as categorias de classificação de documentos?","Governança e classificação de dados"),
("Dados confidenciais podem ser enviados a ferramentas públicas de IA?","Governança e classificação de dados"),
("Quem autoriza o compartilhamento externo do documento?","Governança e classificação de dados"),
("Quais requisitos de mudança em produção incluem rollback?","Fluxo de mudanças de software"),
("Quando ocorre o deploy regular?","Fluxo de mudanças de software"),
("Quem autoriza mudanças emergenciais?","Fluxo de mudanças de software"),
("Quando RH abre solicitação de admissão?","Integração de novos colaboradores"),
("Qual prazo do treinamento de segurança de novos colaboradores?","Integração de novos colaboradores"),
("Qual a frequência de revisão do inventário de equipamentos?","Gestão de ativos de TI"),
("O que exige devolução de notebook?","Gestão de ativos de TI"),
("Quando revisar o plano de continuidade?","Continuidade de negócios"),
("Qual o RTO de sistemas essenciais?","Continuidade de negócios"),
("Qual o cardápio do restaurante amanhã?",None),
("Quem venceu a copa do mundo?",None),
("Qual a tarifa de estacionamento?",None),
("Qual é a capital da Noruega?",None),
("Como trocar uma lâmpada fluorescente?",None),
]
def evaluate():
    with tempfile.TemporaryDirectory() as tmp:
        store=Store(Path(tmp)/"eval.db");seed(store)
        rows=[]; t=time.perf_counter()
        for q,expected in CASES:
            r=store.search(q); rank=next((i for i,x in enumerate(r,1) if x["title"]==expected),None)
            rows.append({"question":q,"expected":expected,"retrieved":[x["title"] for x in r],"rank":rank,"abstained":extractive(q,r)["mode"]=="abstention"})
        elapsed=time.perf_counter()-t
    known=[r for r in rows if r["expected"]]; unknown=[r for r in rows if not r["expected"]]
    return {"dataset":"synthetic_v1","answerable":len(known),"out_of_scope":len(unknown),"hit_at_1":sum(r["rank"]==1 for r in known),"hit_at_4":sum(r["rank"] is not None for r in known),"mrr_at_4":round(sum(1/r["rank"] for r in known if r["rank"])/len(known),4),"out_of_scope_abstained":sum(r["abstained"] for r in unknown),"mean_retrieval_ms":round(elapsed*1000/len(rows),3),"cases":rows}
if __name__=="__main__":print(json.dumps(evaluate(),ensure_ascii=False,indent=2))
