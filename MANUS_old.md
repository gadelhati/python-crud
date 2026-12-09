# Relatório de Auditoria Técnica — `gadelhati/python-crud`

**Data da análise:** 24/11/2026  
**Commit avaliado:** `e5bb17fa8872cbf2407dc3016d35648f6b364a8e` (`fix: ruff fix`)  
**Referência usada:** `ANALYSIS.md`, fornecido junto à solicitação.  
**Escopo:** arquitetura, qualidade Python, persistência, segurança, contratos HTTP, auditoria, testes, migrations, CI, documentação e evolução.

## 1. Resumo executivo

O projeto apresenta uma base tecnicamente bem organizada para um backend FastAPI pequeno: separa routers, services e repositories; usa SQLAlchemy 2, Pydantic 2 e Alembic; possui RBAC, soft delete, versionamento ORM, lockout de login, rotação de refresh tokens e uma suíte de testes relativamente ampla. A implementação de PBKDF2-HMAC-SHA256 com salt aleatório e 600.000 iterações está alinhada à referência atual da OWASP para PBKDF2-HMAC-SHA256 [2].

A principal ressalva é que o repositório não deve ser tratado como “production-ready” no estado avaliado. Há problemas confirmados no fluxo transacional da autenticação, no logout, na delegação de operações sobre papéis, na validação efetiva da CI PostgreSQL e no desenho da auditoria. Existem também lacunas importantes na cobertura de concorrência, migrations e contrato HTTP do optimistic locking.

A nota final é **6,2/10**. A pontuação reconhece uma boa fundação e decisões corretas, mas desconta riscos que precisam ser corrigidos antes de produção, especialmente porque a CI atualmente pode dar a impressão de validar PostgreSQL sem executar a suíte funcional nesse banco.

## 2. Pontos positivos

- A divisão entre routers, services e repositories é clara e, em geral, preserva responsabilidades razoáveis. Não há evidência de necessidade de microservices, CQRS ou novas camadas.
- O `get_db()` centraliza commit e rollback da requisição em `app/database.py:16-23`, o que é uma boa direção arquitetural, embora exista uma violação importante no serviço de autenticação descrita em AUD-04.
- O JWT fixa explicitamente `HS256`, exige `exp`, `sub`, `jti` e `token_type`, usa segredos distintos para access e refresh tokens e diferencia os tipos em `app/services/token.py:14-65`. Isso reduz confusão entre tokens e rejeita tokens incompletos [3].
- A rotação de refresh token usa `jti` persistido, chave primária e tratamento de conflito em `app/services/auth.py:85-112`. Há teste específico para replay e corrida em `tests/concurrency/test_refresh_token_race.py`.
- O usuário inativo é rejeitado tanto durante login quanto na dependência que valida cada access token (`app/services/auth.py:41-44` e `app/dependencies.py:62-68`).
- Há proteção explícita contra IDOR nos endpoints de usuário com `self-or-permission` (`app/dependencies.py:130-149`) e teste correspondente em `tests/security/test_authorization.py`.
- As regras de delegação de permissões impedem, em vários fluxos, conceder permissões que o ator não possui e atribuir o papel `admin` por um não administrador (`app/services/permission_policy.py:42-90`).
- O bootstrap do primeiro administrador usa atualização condicional do singleton em `app/services/user.py:159-178`, uma abordagem adequada para reduzir corrida nessa operação.
- O modelo de soft delete e os campos de autoria (`created_by`, `updated_by`, `deleted_by`) oferecem rastreabilidade do estado atual, embora não constituam um histórico de eventos completo.
- O projeto exclui `.env` do Git e a CI usa `permissions: contents: read`, reduzindo riscos básicos de exposição de configuração e permissões excessivas.

## 3. Problemas identificados

| ID | Prioridade | Área | Arquivo | Problema | Impacto |
|---|---|---|---|---|---|
| AUD-01 | ALTA | CI/PostgreSQL | `.github/workflows/ci.yml:61-64`, `tests/config.py:11-35` | O job PostgreSQL sobrescreve a URL com o default SQLite durante os testes | O job pode passar sem exercitar PostgreSQL, locks e corridas reais |
| AUD-02 | ALTA | Migrations/testes | `tests/conftest.py:44-54` | A suíte funcional usa `create_all`, não o schema criado por Alembic | Divergências entre migration e models podem passar despercebidas |
| AUD-03 | MÉDIA | Qualidade | `.github/workflows/ci.yml:55-56`, `pyproject.toml:24-25` | `pytest-cov` existe, mas não há gate ou relatório de cobertura na CI | Regressões de cobertura não impedem o merge |
| AUD-04 | ALTA | Transações | `app/services/auth.py:59-65` | O serviço chama `commit()` internamente em falha de senha | Pode confirmar alterações pendentes e quebra o limite transacional da requisição |
| AUD-05 | ALTA | Segurança/concorrência | `app/services/auth.py:46-65` | Contador de falhas usa read-modify-write sem estratégia concorrente específica | Pode haver subcontagem, erro 500 ou comportamento inconsistente sob tentativas simultâneas |
| AUD-06 | MÉDIA | API/concorrência | `app/services/base.py:114-123`, `app/schemas/base.py:28-41` | Optimistic locking não é uma pré-condição do contrato HTTP | Clientes não conseguem declarar a versão esperada nem obter 409 de forma contratual |
| AUD-07 | MÉDIA | Auditoria | `app/models/base.py:19-50`, `app/services/base.py:146-168` | Auditoria é snapshot do estado atual, não histórico de eventos | Não é possível reconstruir valores anteriores, diffs ou sequência de alterações |
| AUD-08 | MÉDIA | Persistência | `app/repositories/base.py:78-93`, migration:89-104 | Soft delete preserva unicidade global de username/email | Registros excluídos não podem ser recriados; comportamento não está explicitamente documentado |
| AUD-09 | MÉDIA | Integridade | `app/models/revoked_token.py:15-18`, migration:277-295 | `revoked_tokens.user_id` não possui FK para `users.id` | Podem existir referências órfãs e não há política referencial explícita |
| AUD-10 | MÉDIA | Portabilidade | `tests/config.py`, `app/models/base.py:22-26` | Diferenças de timezone e semântica SQLite/PostgreSQL não são suficientemente exercitadas | Expiração, ordenação e comparações temporais podem divergir entre ambientes |
| SEC-01 | MÉDIA | RBAC | `app/routers/role.py:94-118`, `app/services/role.py:124-134` | Delete e restore de papel não aplicam `ensure_can_manage_role()` | Um delegador pode remover/restaurar papel com permissões que não possui |
| SEC-02 | MÉDIA | Rate limiting | `app/config.py:23-26`, `app/rate_limit.py:6-9` | Default `memory://` não é distribuído | Em múltiplos workers/instâncias, o limite efetivo pode ser excedido |
| SEC-03 | MÉDIA | Sessão/JWT | `app/routers/auth.py:26-28`, `app/services/auth.py:114-132` | Logout revoga apenas refresh token, não access tokens já emitidos | Access token roubado continua válido até expirar, por padrão 30 minutos |
| SEC-04 | BAIXA/MÉDIA | Operação | `.env.example:1-5`, `README.md:90-102` | Exemplo recomendado ao usuário ativa `UVICORN_RELOAD=true` | Copiar o exemplo sem revisão pode habilitar auto-reload em produção |
| DOC-01 | BAIXA | Documentação | `README.md:5-10`, `107`, `156` | Badges apontam para `forgepack/python-crud` e portas 9000/9001 divergem | Dificulta operação e reduz confiabilidade da documentação |

### Detalhamento técnico

#### AUD-01 — O job PostgreSQL não testa efetivamente PostgreSQL

**Confiança:** confirmado. **Impacto:** alto. **Probabilidade:** alta em cada execução do job. **Esforço:** baixo.

`.github/workflows/ci.yml:61-64` define `UVICORN_DATABASE_URL` como PostgreSQL. Porém `tests/config.py:11-15` usa `PYTEST_DATABASE_URL`, cujo default é `sqlite:///./db_test.sqlite3`, e `tests/config.py:32-35` sobrescreve `UVICORN_DATABASE_URL` antes da importação da aplicação. Portanto, o Alembic é executado em PostgreSQL, mas a suíte funcional pode ser executada em SQLite. Os testes de corrida marcados como PostgreSQL são pulados quando o backend é SQLite.

O resultado é uma falsa sensação de cobertura: UUID, ENUM, isolamento, bloqueios e concorrência específicos do PostgreSQL não são validados no passo chamado “Run tests (PostgreSQL)”. A correção é definir `PYTEST_DATABASE_URL` no job PostgreSQL e adicionar uma asserção que registre o backend real antes da suíte.

#### AUD-02 — A suíte funcional não valida o schema migrado

**Confiança:** confirmado. **Impacto:** alto. **Probabilidade:** média/alta quando uma migration divergir dos models. **Esforço:** médio.

`tests/conftest.py:44-54` executa `Base.metadata.drop_all()` e `Base.metadata.create_all()`. O próprio `tests/README.md` documenta que Alembic é validado separadamente. Isso significa que os testes podem passar com um schema gerado diretamente pelos models mesmo quando o banco criado por `alembic upgrade head` está incompleto ou diferente.

Deve existir pelo menos uma suíte de integração que execute contra um banco preparado por Alembic. `create_all` pode permanecer para testes isolados, mas não deve ser a única validação do contrato de persistência.

#### AUD-04 — Commit interno no serviço de autenticação

**Confiança:** confirmado. **Impacto:** alto. **Probabilidade:** média em composição de operações ou uso direto do serviço. **Esforço:** baixo.

`get_db()` é responsável pelo commit/rollback da requisição. Entretanto, `ServiceAuth.authenticate()` chama `self.db.commit()` em `app/services/auth.py:59-65` quando a senha está incorreta. Esse commit pode confirmar outras alterações pendentes na mesma sessão e torna o comportamento diferente entre uma chamada HTTP e uma chamada composta por serviços.

O benefício esperado da correção é recuperar atomicidade e previsibilidade: serviços fazem `flush()` quando necessário e a fronteira transacional continua em `get_db()` ou em um unit of work claramente definido.

#### AUD-05 — Lockout não é robusto sob concorrência

**Confiança:** provável, com base em implementação confirmada. **Impacto:** alto. **Probabilidade:** média sob carga ou ataque distribuído. **Esforço:** médio/alto.

O fluxo lê `failed_login_attempts`, incrementa o objeto em memória e faz commit. Duas requisições simultâneas podem trabalhar com o mesmo valor anterior. O modelo habilita versionamento ORM, mas o serviço não captura nem traduz `StaleDataError` nesse caminho.

A recomendação é fazer o incremento de forma atômica no banco ou proteger a leitura com lock apropriado no PostgreSQL, tratar o conflito e adicionar teste específico com tentativas simultâneas. Não é suficiente apenas aumentar a cobertura unitária do contador.

#### AUD-06 — Optimistic locking não é contrato HTTP completo

**Confiança:** confirmado como lacuna de contrato. **Impacto:** médio. **Probabilidade:** alta em atualizações concorrentes por clientes distintos. **Esforço:** médio.

`version_id` é retornado em `SchemaAudit`, mas os requests de usuário e papel não carregam uma versão esperada. O update genérico aplica os campos do request e depende do estado do objeto SQLAlchemy carregado naquela sessão. O teste existente valida sessões ORM diretas, não o endpoint nem a resposta HTTP.

Se o projeto deseja expor optimistic locking como garantia de API, deve aceitar uma versão esperada no payload ou em `If-Match`, executar a atualização condicional e converter conflito em HTTP 409. Se a garantia for apenas interna ao ORM, isso deve ser documentado sem apresentar o recurso como controle completo de concorrência da API.

#### AUD-07 — Auditoria atual não preserva histórico

**Confiança:** confirmado. **Impacto:** médio, podendo ser alto em contexto regulatório. **Probabilidade:** alta quando há múltiplas alterações. **Esforço:** alto.

Os campos do `AuditMixin` registram quem criou, atualizou ou marcou como excluído e qual é o estado atual. Os endpoints `/audit` consultam o mesmo registro, sem tabela de eventos, versão histórica ou diff. Depois de três alterações, não há como saber os valores anteriores nem a sequência de operações.

A decisão necessária é semântica: se o objetivo é apenas expor o estado atual, renomear/documentar essa capacidade com precisão. Se for necessária rastreabilidade histórica, criar eventos append-only contendo entidade, operação, ator, timestamp, versão e mudanças, gravados na mesma transação.

#### SEC-01 — Delegação incompleta em delete/restore de papéis

**Confiança:** confirmado. **Impacto:** médio. **Probabilidade:** média. **Esforço:** baixo/médio.

Atualização e alteração de permissões chamam `PermissionPolicy.ensure_can_manage_role()`, mas `ServiceRole.soft_delete()` e `ServiceRole.delete()` apenas impedem exclusão de papel sistêmico. O restore requer `UPDATE_ROLE`, mas também não verifica as permissões contidas no papel.

Assim, um usuário não administrador com `DELETE_ROLE` ou `UPDATE_ROLE` pode remover ou restaurar um papel que contém permissões que ele próprio não possui. O fluxo deve aplicar a mesma política de delegação antes de delete, hard delete e restore, com testes de segurança específicos.

#### SEC-02 — Rate limiting não é distribuído por padrão

**Confiança:** confirmado. **Impacto:** médio. **Probabilidade:** alta quando há mais de um worker/instância. **Esforço:** baixo/médio.

O backend padrão é `memory://`. Cada processo mantém seu próprio contador. Em uma implantação horizontal, um atacante pode distribuir tentativas entre instâncias e superar o limite agregado. Além disso, a chave é apenas o endereço remoto; proxy mal configurado ou NAT pode reduzir a precisão da política.

Para produção, exigir Redis ou backend compartilhado, documentar confiança em proxy e avaliar limites combinando IP, identidade e endpoint. Não é necessário adicionar infraestrutura ao template local, mas o modo de produção deve falhar fechado ou sinalizar explicitamente a configuração insegura.

#### SEC-03 — Logout não invalida access token

**Confiança:** confirmado. **Impacto:** médio. **Probabilidade:** depende de roubo de token. **Esforço:** médio.

O endpoint de logout recebe refresh token e grava apenas seu `jti` na blacklist. O `decode_access_token()` sabe consultar a blacklist, mas o logout não conhece nem revoga o `jti` do access token apresentado. Consequentemente, um access token roubado continua aceito até expirar.

Isso não é necessariamente defeito se a política declarada for “logout impede renovação, mas não encerra access tokens já emitidos”. Porém o README e os comentários sugerem revogação mais ampla. A política deve ser explicitada; para logout imediato, usar revogação do access token atual, versão de sessão ou invalidação por usuário.

## 4. Análise de segurança

### Controles adequados

A validação fixa de algoritmo e tipo de token, a exigência de claims, a separação de segredos e a rotação de refresh token são bons controles. A OWASP observa que JWT não possui revogação de usuário embutida e que uma denylist ou mecanismo equivalente é necessário quando se exige invalidação imediata [3]. O projeto já possui a base de denylist, mas aplica-a de forma efetiva somente aos refresh tokens no logout.

O armazenamento de senha também é um ponto positivo. `app/services/password.py` usa salt aleatório de 16 bytes, PBKDF2-HMAC-SHA256 e 600.000 iterações. A OWASP recomenda 600.000 iterações para PBKDF2-HMAC-SHA256 quando PBKDF2 é usado [2]. Ainda assim, deve-se medir custo sob a carga esperada e considerar rehash futuro quando os parâmetros evoluírem.

Não encontrei evidência confirmada de SQL injection, algoritmo JWT arbitrário, exposição de senha nas respostas, bypass direto de conta inativa ou IDOR nos fluxos de usuário testados estaticamente. A ausência de `aud`/`iss` é apenas endurecimento potencial, não uma vulnerabilidade confirmada neste contexto.

### Riscos a corrigir

Os riscos mais importantes são SEC-01, SEC-02 e SEC-03. SEC-01 é uma falha concreta de autorização por capacidade delegada. SEC-02 reduz a eficácia do controle contra brute force em produção distribuída. SEC-03 deve ser tratado por decisão explícita de sessão, pois o comportamento atual pode surpreender operadores e usuários.

O uso de `logger.warning()` com username (`app/services/auth.py:43-63`) não expõe senha ou token, mas usernames são dados pessoais em alguns contextos. Recomenda-se revisar retenção, acesso e mascaramento de logs conforme a política de privacidade.

## 5. Deficiências arquiteturais

A arquitetura em camadas deve ser mantida. Ela é simples, compreensível e adequada ao tamanho do projeto. Não há benefício demonstrado em introduzir microservices, CQRS, event sourcing ou abstrações adicionais neste momento.

A principal revisão arquitetural necessária é definir uma única fronteira transacional. Hoje o padrão é bom em `get_db()`, mas `ServiceAuth.authenticate()` viola-o com commit interno. O segundo ponto é separar claramente “estado atual com metadados de auditoria” de “histórico de auditoria”. O nome e o README atualmente sugerem uma capacidade mais forte do que a implementação oferece.

A política RBAC também deve ser centralizada de modo consistente. O projeto já possui `PermissionPolicy`; o problema é que delete/restore não a utilizam em todos os caminhos. A correção deve reutilizar a política existente, não criar mais uma camada.

## 6. Testes e confiabilidade

A suíte tem boa variedade nominal: unit, integration, e2e, security e concurrency. Há 37 funções de teste identificáveis e aproximadamente 1.286 linhas de testes para cerca de 2.917 linhas de Python da aplicação. Essa proporção é positiva, mas não substitui cobertura de comportamento crítico.

As lacunas mais relevantes são:

1. corrigir a configuração do job PostgreSQL e provar no log o backend efetivo;
2. executar integração contra schema criado por Alembic;
3. adicionar corrida de tentativas falhas e validar lockout;
4. testar optimistic locking pelo endpoint, incluindo HTTP 409;
5. cobrir rollback quando uma etapa posterior de uma operação falha;
6. testar FK, ENUM, timezone e downgrade/upgrade nos dois bancos;
7. adicionar testes para delete/restore de papéis com permissões não delegadas;
8. medir cobertura e estabelecer um gate gradual, incluindo branches e módulos críticos.

### Validações executadas

- `git clone --depth 1 https://github.com/gadelhati/python-crud`: concluído.
- Commit avaliado: `e5bb17fa8872cbf2407dc3016d35648f6b364a8e`.
- `python3 -m compileall -q app tests alembic`: **concluído com sucesso**, usando Python 3.12.3.
- `python3 -m pip install -e ".[dev]"`: **não concluído**, pois o projeto exige Python `>=3.13,<3.16` e o ambiente disponível possui Python 3.12.3.
- `pytest -q`: **não executado**; o comando não estava disponível antes da instalação.
- `ruff check .`: **não executado**; o comando não estava disponível antes da instalação.
- `alembic upgrade head` e ciclo downgrade/upgrade: **não executados**; o comando não estava disponível antes da instalação.

Portanto, não é correto afirmar que os testes, Ruff ou migrations passaram. A conclusão sobre esses itens é baseada na revisão da configuração, dos arquivos e dos comandos que puderam ser executados.

## 7. Necessidades de evolução

### Necessárias antes de produção

- Corrigir o job PostgreSQL e validar a suíte no backend correto.
- Definir uma estratégia única de transações e remover o commit interno do serviço de autenticação.
- Tornar o lockout seguro sob concorrência.
- Corrigir a política de delegação em delete/restore de papéis.
- Decidir e implementar a política de logout para access tokens.
- Trocar o rate limiting de memória por armazenamento compartilhado em produção.
- Validar o schema real por migrations, não somente por `create_all`.

### Recomendáveis antes de produção

- Expor optimistic locking como contrato HTTP ou reduzir a alegação no README.
- Adicionar FK de `revoked_tokens.user_id` com política de retenção definida.
- Formalizar a política de username/email após soft delete.
- Adicionar cobertura e testes de exceções, rollback e timezone.
- Corrigir `.env.example` para não sugerir auto-reload em produção.
- Adicionar headers de segurança e política HTTPS no deployment, caso a aplicação seja exposta diretamente à internet. Isso é configuração operacional, não precisa ser acoplado ao CRUD.

### Importantes somente com crescimento

- Observabilidade com métricas de latência, erros, pool de conexões e rate limiting.
- Estratégia documentada de backup, restore e retenção.
- Gestão de sessões por dispositivo e invalidação global por usuário.
- Testes de carga com metas p95 definidas para o ambiente real.

### Opcionais no contexto atual

- Migrar PBKDF2 para Argon2id se não houver requisito de FIPS e após medir custo operacional.
- Histórico completo append-only, caso auditoria regulatória ou investigação forense seja requisito real.
- Introduzir abstrações adicionais de repository/service. Não há justificativa atual para isso.

## 8. Plano de ação priorizado

| Ordem | Ação | Módulos | Resultado esperado | Prioridade/esforço |
|---|---|---|---|---|
| 1 | Corrigir `PYTEST_DATABASE_URL` no job PostgreSQL e registrar o backend efetivo | `.github/workflows/ci.yml`, `tests/config.py` | CI realmente testa PostgreSQL e deixa de pular corridas críticas | Alta / baixo |
| 2 | Garantir que uma suíte de integração use `alembic upgrade head` | `tests/conftest.py`, CI, Alembic | Models e migrations são validados juntos | Alta / médio |
| 3 | Unificar fronteira transacional e remover `commit()` interno | `app/services/auth.py`, `app/database.py` | Rollback e composição de serviços previsíveis | Alta / baixo |
| 4 | Tornar contador de lockout atômico e testar corrida | `app/services/auth.py`, repository/migration, testes de segurança | Bloqueio confiável sob tentativas simultâneas | Alta / médio/alto |
| 5 | Corrigir política de delete/restore de papéis | `app/services/role.py`, routers e testes | Nenhum delegador manipula papel fora de sua autoridade | Alta / baixo/médio |
| 6 | Definir logout: somente refresh ou sessão completa; implementar a decisão | `app/services/auth.py`, `token.py`, schemas e testes | Comportamento de sessão explícito e verificável | Média / médio |
| 7 | Exigir backend compartilhado para rate limiting em produção | `config.py`, `rate_limit.py`, documentação/deployment | Limites funcionam entre workers e instâncias | Média / baixo/médio |
| 8 | Contratualizar optimistic locking e adicionar 409 HTTP | schemas, services, routers e testes | Conflitos concorrentes são previsíveis para clientes | Média / médio |
| 9 | Definir auditoria como snapshot ou histórico; implementar apenas se necessário | models, services, migrations, testes | README e comportamento ficam semanticamente alinhados | Média / médio/alto |
| 10 | Adicionar cobertura, validar migrations e corrigir documentação | CI, README, `.env.example` | Pipeline e operação ficam reproduzíveis | Média/baixa / baixo/médio |

## 9. Avaliação final e nota

O projeto é uma **boa base de backend CRUD**, com organização superior à de um protótipo simples e com controles de segurança relevantes já implementados. O uso de tipos modernos, schemas separados, repositories, migrations, RBAC e testes por categoria indica intenção de manutenção de longo prazo.

A maturidade, porém, ainda é **intermediária**. A CI PostgreSQL não valida o que seu nome sugere, a suíte não é executada contra migrations, o lockout não tem garantia concorrente suficiente, a auditoria não preserva histórico e há falhas de consistência no RBAC e no logout. Esses pontos não justificam uma reescrita arquitetural, mas exigem correção objetiva antes de declarar o template pronto para produção.

### Nota: **6,2/10**

**Justificativa da nota:**

- Arquitetura e organização: **7,5/10**
- Qualidade e legibilidade: **7,0/10**
- Segurança: **6,0/10**
- Persistência e consistência: **6,0/10**
- Testes e CI: **5,5/10**
- Documentação e operação: **5,5/10**

A nota pode subir de forma significativa sem uma refatoração ampla: corrigir os itens AUD-01, AUD-02, AUD-04, AUD-05, SEC-01 e SEC-03, além de provar os testes em Python 3.13+ e PostgreSQL.

## Referências

[1]: https://github.com/gadelhati/python-crud "Repositório gadelhati/python-crud"
[2]: https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html "OWASP Password Storage Cheat Sheet"
[3]: https://cheatsheetseries.owasp.org/cheatsheets/JSON_Web_Token_for_Java_Cheat_Sheet.html "OWASP JSON Web Token Cheat Sheet"
