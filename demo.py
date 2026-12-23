"""Original, fictional policies for a reproducible portfolio demonstration."""
DEMO=[
("Política de acesso e senhas","A Central Atlas é uma organização fictícia. A senha de acesso corporativo deve ter no mínimo 14 caracteres. O bloqueio por tentativas inválidas deve ser solicitado ao Service Desk. A autenticação multifator (MFA) é obrigatória para todos os acessos remotos. O time de Identidades aprova permissões de administradores."),
("Procedimento de backup","O backup incremental é executado diariamente às 23h. O backup completo ocorre aos domingos às 02h. Os arquivos de backup são retidos durante 30 dias. A equipe de Infraestrutura deve testar a restauração mensalmente em ambiente isolado. O RPO demonstrativo é de 24 horas."),
("Resposta a incidentes de segurança","Ao identificar phishing, preserve o e-mail original e comunique imediatamente a equipe de Segurança da Informação. Não clique nos links suspeitos. A equipe de segurança deve registrar a hora da identificação e avaliar a ocorrência. Um incidente crítico deve ser escalado ao coordenador em até 30 minutos."),
("Catálogo de atendimento e SLA","Chamados críticos têm prazo demonstrativo de atendimento de 2 horas. Chamados de prioridade alta têm prazo de 8 horas. Chamados normais têm prazo de 24 horas e chamados de baixa prioridade de 72 horas. O SLA é contado em horas corridas. A área Service Desk registra e monitora os chamados."),
("Manual de trabalho remoto","O trabalho remoto exige conexão VPN corporativa e autenticação multifator. Em caso de falha de VPN, encaminhe um chamado à equipe de Redes. O notebook fornecido deve bloquear a tela automaticamente após 5 minutos de inatividade. O uso de redes Wi-Fi públicas para dados internos é desaconselhado."),
("Governança e classificação de dados","Os documentos são classificados em público, interno, confidencial e restrito. Dados confidenciais não devem ser enviados a ferramentas públicas de inteligência artificial. O responsável pelo documento autoriza o compartilhamento externo. A revisão da classificação acontece semestralmente."),
("Fluxo de mudanças de software","Toda mudança em produção deve ter plano de rollback, evidências de teste e aprovação do responsável técnico. O deploy regular ocorre às quartas-feiras entre 20h e 22h. Mudanças emergenciais precisam de autorização do gestor de operações. A janela de manutenção deve ser comunicada previamente."),
("Integração de novos colaboradores","O RH abre a solicitação de admissão cinco dias úteis antes do início. A equipe de TI prepara notebook e conta de e-mail. O treinamento de segurança é obrigatório nos primeiros sete dias. Ao desligamento, o RH solicita revogação dos acessos no mesmo dia."),
("Gestão de ativos de TI","O inventário de equipamentos é revisado trimestralmente. Computadores são identificados por etiqueta patrimonial. A devolução de notebook exige conferência do carregador e registro de recebimento. A área de Suporte é responsável pelo inventário."),
("Continuidade de negócios","O plano de continuidade é revisado anualmente. O exercício de recuperação de desastre ocorre a cada seis meses. O RTO demonstrativo para sistemas essenciais é de quatro horas. O coordenador de operações convoca a equipe de continuidade.")
]
def seed(store):
    n=0
    for title,body in DEMO:
        try: store.add(title,body,"demo"); n+=1
        except ValueError as e:
            if "duplicado" not in str(e): raise
    return n
