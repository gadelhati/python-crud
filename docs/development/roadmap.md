# Roadmap

## In development

### 1. Segurança e autenticação

- [ ] **SEC-02 — Validar identificação do IP real atrás do proxy.**
  - Verificar o tratamento de `X-Forwarded-For`.
  - Configurar explicitamente os proxies confiáveis no Uvicorn.
  - Evitar confiar indiscriminadamente em cabeçalhos encaminhados.

### 3. Implantação e distribuição


- [ ] **PKG-01 — Completar o empacotamento do wheel.**
  - Incluir migrations e configuração Alembic na distribuição, caso o wheel seja um artefato de implantação independente.
  - Validar a instalação e execução das migrations a partir do pacote distribuído.
  - Caso a distribuição seja exclusivamente via Docker, ajustar a documentação e explicitar essa decisão.

### 4. Configuração e operação

- [ ] **CFG-01 — Alinhar rate limiting à decisão arquitetural.**
  - Restringir rate limiting ao endpoint de login.
  - Remover configurações e decorators dos demais endpoints.
  - Documentar que o backend padrão `memory://` é local ao processo e não compartilhado entre instâncias.

- [ ] **OPS-01 — Melhorar a manutenção de tokens.**
  - Implementar limpeza periódica de tokens expirados e registros de recuperação de senha utilizados.
  - Definir política de retenção e execução da rotina.

- [ ] **OPS-02 — Separar liveness e readiness.**
  - Implementar `/health/live` para verificar o processo.
  - Implementar `/health/ready` para verificar a disponibilidade dos recursos necessários, incluindo o PostgreSQL.
  - Ajustar os health checks do Docker.

## In concept

- [ ] **MFA — Implementar autenticação multifator.**
  - Aplicativo autenticador.
  - TOTP.
  - Cadastro e validação de dispositivo.
  - Códigos de recuperação.

- [ ] **Auditoria histórica — Avaliar histórico append-only de alterações.**
  - Atualmente a auditoria conserva o estado atual e os metadados da última alteração.
  - Evoluir para histórico imutável somente se houver requisito funcional, regulatório ou operacional que justifique o custo adicional.

- [ ] **Rate limiting distribuído.**
  - Avaliar Redis ou outro backend compartilhado caso o projeto passe a exigir múltiplas instâncias.
  - Não constitui requisito para a configuração padrão de instância única.

- [ ] **Bootstrap administrativo — Revisar o fluxo de inicialização do primeiro administrador.**
  - O endpoint de bootstrap permite criar o primeiro administrador quando o banco está vazio.
  - Sua utilização é uma decisão estratégica de implantação.
  - Manter controles de uso único e proteção contra inicialização indevida.

## Completed

- [x] **TEST-01 — Adicionar CI com PostgreSQL.**
  - Job dedicado com PostgreSQL 17.
  - Validação explícita do backend de testes.
  - Execução das migrations e testes no PostgreSQL.
  - Proteção contra operações destrutivas em bancos não autorizados.

- [x] **AUD-01 — Revogar access e refresh tokens no logout.**

- [x] **AUD-06 — Corrigir consultas N+1 na listagem de usuários.**

- [x] **AUD-08 — Corrigir documentação sobre migrations destrutivas.**

- [x] **AUD-09 — Tornar obrigatório o secret de refresh token e distingui-lo do secret de access token.**

- [x] **JWT — Tornar obrigatório o claim `auth_version` e utilizá-lo na invalidação de sessões.**

- [x] **RBAC — Corrigir política de delegação considerando roles excluídas logicamente.**

- [x] **Password Reset — Implementar persistência e validação de tokens de recuperação de senha.**