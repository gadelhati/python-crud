# Roadmap

## in development
- [ ] Não existe histórico append-only de alterações; a auditoria conserva apenas o estado atual e metadados da última alteração.
- [ ] implementar MFA usando aplicativo autenticador
- [ ] rate limiting distribuído por padrão.
- [ ] há algumas abstrações incompletas ou não utilizadas, além de mapeamento de erros baseado em análise textual das mensagens do banco.
- [ ] SEC-01	Corrigir o comportamento do bloqueio de contas
- [ ] TEST-01	Adicionar CI com PostgreSQL
- [ ] API-01	Completar optimistic locking HTTP
- [ ] DB-01	Uniformizar tratamento de exceções
- [ ] PROD-01	Tornar obrigatória a interpolação Docker
- [ ] CFG-01	Alinhar rate limiting à decisão arquitetural
- [ ] PKG-01	Corrigir empacotamento do wheel
- [ ] OPS-01/02	Melhorar manutenção e health checks
- [ ] SEC-02	Validar IP real atrás do proxy

## in concept
- [ ] O endpoint de bootstrap pode ser usado para assumir o primeiro administrador em banco vazio.