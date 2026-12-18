# Roadmap de aderência aos requisitos funcionais

**Referência:** [Requisitos funcionais, versão 2.1](functional_requirements.md)  
**Data da análise:** 11 de dezembro de 2026  
**Escopo:** comparação do documento com o código e os testes presentes no repositório, incluindo alterações locais ainda não commitadas. Este arquivo não altera a baseline nem substitui o [roadmap de desenvolvimento](roadmap.md).

## Como ler

- **Implementado:** os critérios aplicáveis foram identificados no código. Não significa homologação ou execução de testes nesta análise.
- **Parcial:** há implementação relacionada, mas falta pelo menos um critério, ou há uma divergência que impede considerar o requisito atendido.
- **Não implementado:** não foi encontrada implementação do comportamento solicitado.
- **Fora do escopo inicial:** recurso opcional ou condicionado a uma decisão. Uma implementação parcial existente é indicada quando relevante.

As caixas marcadas representam aderência identificada por inspeção, não uma validação funcional completa. Os itens parcialmente implementados permanecem desmarcados. As classificações referem-se ao requisito inteiro, não apenas ao primeiro critério.

**Limitações:** o levantamento original foi estático, exceto pelo teste pontual de `expires_in`. Após a implementação da recuperação administrativa, a suíte em SQLite isolado passou com 132 testes e três testes específicos de PostgreSQL ignorados; a corrida de confirmação em PostgreSQL permanece não validada. A suíte prepara bancos de teste de forma destrutiva.

## Atualização: autenticação e confirmação

A alteração local que produzia `timedelta` em `expires_in` foi corrigida com autorização. [Cadastro e confirmação](../../app/routers/registration.py) foram implementados com reenvio, expiração e bloqueio de contas não verificadas. Contas existentes e bootstrap precisam confirmar o e-mail; consulte o [README](../../README.md#registration-and-email-confirmation) antes da implantação.

## Autenticação

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [x] Implementado | **RF-AUT-001** — Autenticação | [Serviço](../../app/services/auth.py) procura username ou e-mail, verifica senha, conta ativa, confirmação e bloqueio, atualiza `last_login` e emite tokens; [testes](../../tests/integration/test_auth.py) cobrem o fluxo da API. |
| [x] Implementado | **RF-AUT-002** — Tokens | [Serviço](../../app/services/auth.py) implementa emissão, rotação, revogação e logout; [dependência](../../app/dependencies.py) verifica revogação e versão. O teste de rotação em [test_auth.py](../../tests/integration/test_auth.py) passou em SQLite; a corrida em [test_refresh_token_race.py](../../tests/concurrency/test_refresh_token_race.py) requer PostgreSQL. |
| [x] Implementado | **RF-AUT-003** — MFA fora da versão inicial | Não há fluxo MFA; sua eventual inclusão permanece opcional no [roadmap existente](roadmap.md). |
| [x] Implementado | **RF-AUT-004** — Bootstrap | [Rota](../../app/routers/admin.py) e [serviço](../../app/services/user.py) criam o primeiro administrador e reivindicam atomicamente o estado de inicialização. Há testes de execução única e concorrência em [test_admin_bootstrap.py](../../tests/e2e/test_admin_bootstrap.py) e [test_bootstrap_race.py](../../tests/concurrency/test_bootstrap_race.py). |
| [x] Implementado | **RF-AUT-005** — Autocadastro e confirmação | [Rotas](../../app/routers/registration.py) e [serviço](../../app/services/email_verification.py) implementam cadastro sem papéis informados pelo usuário, confirmação por e-mail e atribuição segura de viewer após confirmação. [Testes focados](../../tests/integration/test_registration.py) passaram em SQLite; concorrência PostgreSQL permanece a validar. |
| [x] Implementado | **RF-AUT-006** — Recuperação e redefinição | [Rotas](../../app/routers/auth.py), [rota administrativa](../../app/routers/user.py) e [serviço](../../app/services/password_reset.py) permitem solicitar o link por e-mail ou por administrador, sem revelar o token na resposta. O próprio usuário define a senha; tokens expirados ou utilizados são rejeitados e sessões invalidadas. [Testes](../../tests/security/test_password_reset.py) passaram em SQLite. |
| [x] Implementado | **RF-AUT-007** — Política de senha | [Validação](../../app/validations/user.py) exige 12 a 128 caracteres, incluindo maiúscula, minúscula, número e caractere especial (espaços continuam permitidos); [hash](../../app/services/password.py) usa PBKDF2 com salt. Não foi encontrado mecanismo de consulta a senhas comprometidas; o requisito o condiciona à disponibilidade de mecanismo. |
| [>] Parcial | **RF-AUT-008** — Bloqueio | Duração ajustada para **15 minutos** (`ServiceAuth.LOCKOUT_DURATION`). A validação anterior (12/12/2026, SQLite) mostrou que cinco falhas simultâneas contabilizavam apenas uma e retornavam conflito nas demais, sem bloquear a conta. A autenticação agora lê o usuário com `SELECT ... FOR UPDATE` para serializar tentativas por conta no PostgreSQL. O teste [tests/concurrency/test_login_lockout_race.py](../../tests/concurrency/test_login_lockout_race.py) cobre o cenário, mas **não foi executado em PostgreSQL** (serviço local parado e sem permissão para iniciá-lo); em SQLite ele é ignorado. Evidência de implementação: [serviço](../../app/services/auth.py). |
| [x] Implementado | **RF-AUT-009** — Alterar a própria senha | A rota autenticada [`POST /login/password/change`](../../app/routers/auth.py) exige senha atual e valida a nova com a política do [RF-AUT-007](../../app/validations/user.py). O serviço incrementa `auth_version`, invalidando tokens de acesso e atualização; [testes](../../tests/integration/test_auth.py) cobrem sucesso, credenciais inválidas, política e invalidação de sessões. |

## Usuários

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [x] Implementado | **RF-USR-001** — Atributos | [User](../../app/models/user.py) e [AuditMixin](../../app/models/base.py) contêm UUID, identidade, estado, bloqueio e autoria. |
| [x] Implementado | **RF-USR-002** — Administração | [Rotas](../../app/routers/user.py) e [serviço](../../app/services/user.py) aplicam permissões por operação, delegação de papéis e proteção do último administrador ativo em desativação, remoção de papéis e exclusão. O estado singleton serializa operações concorrentes; [testes de usuário](../../tests/integration/test_user.py) passaram em SQLite. O teste de concorrência PostgreSQL está definido em [test_last_admin_race.py](../../tests/concurrency/test_last_admin_race.py), mas não foi executado porque o ambiente usa SQLite. |
| [x] Implementado | **RF-USR-003** — Listagem | A [rota de usuários](../../app/routers/user.py) oferece paginação, ordenação e filtros com a [base genérica](../../app/repositories/base.py), também aplicada a papéis e permissões. Os campos permitidos e o contrato estão documentados no [README](../../README.md); [testes](../../tests/integration/test_listing.py) cobrem filtros, ordenação, paginação e validação em SQLite. |
| [x] Implementado | **RF-USR-004** — Próprios dados | [Rotas](../../app/routers/user.py) permitem leitura e edição próprias sem permissão administrativa. [ServiceUser](../../app/services/user.py) impede o titular de alterar `is_active` pela atualização geral, mantendo essa operação disponível para administradores ao gerenciar outros usuários; [teste de integração](../../tests/integration/test_user.py) cobre leitura, edição e bloqueio. |

## Autorização e RBAC

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [ ] Parcial | **RF-AUZ-001** — Modelo RBAC hierárquico | As associações N:N permanecem em [modelos de junção](../../app/models/join.py); [autorização](../../app/dependencies.py) agora acumula permissões pela hierarquia padrão configurada em [role_hierarchy](../../app/services/role_hierarchy.py). Papéis excluídos são ignorados; Role ainda não possui `is_active` nem hierarquia configurável em banco. |
| [x] Implementado | **RF-AUZ-002** — Papéis e hierarquia | [ServiceRole](../../app/services/role.py) provisiona os cinco papéis padrão e as permissões base durante o startup. Viewer < operator < verifier < reviewer < admin acumula permissões; os papéis padrão são protegidos contra alteração ou exclusão pela API. |
| [ ] Parcial | **RF-AUZ-003** — Atributos de Role | [Role](../../app/models/role.py) contém identidade, descrição e metadados; usa `deleted_at`, `is_default` e `is_system`, mas não possui `is_active`. |
| [ ] Parcial | **RF-AUZ-004** — Gerenciar papéis | [Rotas](../../app/routers/role.py) e [serviço](../../app/services/role.py) permitem CRUD e associação de permissões, protegendo papéis de sistema. A administração das permissões dos papéis padrão não é permitida pela política de papéis de sistema. |
| [ ] Parcial | **RF-AUZ-005** — Catálogo | [Permission](../../app/models/permission.py) persiste `resource` separado e a API filtra o catálogo por entidade. As ações de Item (`create/read/update/delete/do/verify/review`) são sincronizadas pelo enum e pelas [migrações](../../alembic/versions/c4d7a928e106_add_items_and_custody_permissions.py). Migrações removem do catálogo ativo permissões `execute:*` legadas e renomeiam ações anteriores do Item, preservando vínculos aplicáveis e snapshots históricos. O catálogo ainda depende de manutenção manual do [enum](../../app/enum/permission_action.py). |
| [ ] Parcial | **RF-AUZ-006** — Permissões e admin | [Autorização](../../app/dependencies.py) concede acesso automático ao admin e calcula permissões herdadas para os papéis padrão. A matriz do Item está ativa; ainda há divergências entre o catálogo e operações de outros recursos. |
| [ ] Parcial | **RF-AUZ-007** — Usuários e papéis | N:N e atualização de associações existem em [modelos](../../app/models/join.py) e [serviço](../../app/services/user.py). A proteção do último admin não foi encontrada; usuários com `update:user` podem gerenciar associações sujeitos à [política de delegação](../../app/services/permission_policy.py), inclusive sem proibição geral de alteração dos próprios papéis. |
| [ ] Parcial | **RF-AUZ-008** — Papéis e permissões | N:N e atualização permanecem em [modelos](../../app/models/join.py) e [rotas](../../app/routers/role.py). A herança fornece as permissões do Item e o viewer confirmado recebe somente leitura de usuário, papel e Item; papéis padrão são protegidos. |
| [ ] Parcial | **RF-AUZ-009** — Verificação de autorização | [Dependências](../../app/dependencies.py) e [rotas](../../app/routers/item.py) verificam as permissões efetivas do fluxo. As rotas de usuário ainda permitem acesso próprio sem a permissão correspondente; Role não tem estado `is_active` independente da exclusão. |
| [ ] Não implementado | **RF-AUZ-010** — Interface conforme permissões | Proposta incorporada para validação; não foi encontrada interface funcional em [templates](../../app/templates/) ou [static](../../app/static/). A proteção de servidor existe independentemente da interface. |
| [ ] Fora do escopo inicial | **RF-AUZ-011** — Escalada por nível | Pendente de definição. A [política atual](../../app/services/permission_policy.py) restringe delegação a permissões possuídas e reserva papéis de sistema, mas não compara níveis hierárquicos. |
| [ ] Parcial | **RF-AUZ-012** — Último administrador | A [rota](../../app/routers/user.py) impede exclusão física da própria conta admin, mas não foi encontrada proteção geral contra exclusão lógica, desativação ou remoção do papel do último admin ativo. |

## Recursos e CRUD

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [ ] Parcial | **RF-RES-001** — Definição de recursos | `User`, `Role`, `Permission` e `Item` têm modelos e rotas próprias. O catálogo ainda deriva de um [enum manual](../../app/enum/permission_action.py), não da descoberta automática de operações. |
| [ ] Parcial | **RF-RES-002** — Operações CRUD | As rotas de [usuário](../../app/routers/user.py), [papel](../../app/routers/role.py) e [Item](../../app/routers/item.py) oferecem operações de gestão. Exclusões físicas não usam permissão `purge` específica. |
| [x] Implementado | **RF-RES-003** — Consulta | O Item possui listagem paginada, busca textual pelo nome, filtro por estado e ordenação; registros excluídos são omitidos por padrão. |
| [ ] Parcial | **RF-RES-004** — Exclusão lógica e restauração | Item, usuários e papéis oferecem soft delete e restauração; listagens `/audit` também incluem excluídos. A restauração de Item exige `update:item`. |
| [ ] Parcial | **RF-RES-005** — Exclusão física | Item tem exclusão física restrita ao administrador e mantém os registros históricos centralizados. Outros recursos continuam com as políticas já descritas; não há permissão `purge` específica. |

## Fluxo de verificação e aprovação

O recurso [Item](../../app/models/item.py) implementa etapas de custódia com permissões específicas e histórico. Seu fluxo é `draft` → `done` → `verified` → `reviewed`; não há rejeição, justificativa nem transferência de custódia entre responsáveis.

| Estado | Requisito | Trabalho restante |
| --- | --- | --- |
| [x] Implementado | **RF-FLW-001** — Criação em rascunho | Item exige nome e inicia em `draft`. |
| [x] Implementado | **RF-FLW-002** — Consulta individual | A rota autenticada consulta um Item por UUID com `read:item`. |
| [ ] Parcial | **RF-FLW-003** — Listagem | A API pagina, ordena, filtra por estado e busca pelo nome; não oferece filtro por autor. |
| [ ] Parcial | **RF-FLW-004** — Edição | Edição por operadores é permitida antes de `reviewed`; estados intermediários retornam a `draft`. Não há estado rejeitado. |
| [ ] Parcial | **RF-FLW-005** — Submissão | O operador registra `done`, sem etapa separada de submissão. |
| [ ] Parcial | **RF-FLW-006** — Verificação | `verifier` pode avançar `done` para `verified`; rejeição e justificativa não foram especificadas nem implementadas. |
| [ ] Parcial | **RF-FLW-007** — Aprovação | `reviewer` pode avançar `verified` para `reviewed`; rejeição e justificativa não foram especificadas nem implementadas. |
| [ ] Não implementado | **RF-FLW-008** — Correção | Não há estado rejeitado nem fluxo de ressubmissão. |
| [x] Implementado | **RF-FLW-009** — Reinício | Editar um Item antes de `reviewed` reinicia o estado em `draft`. |
| [x] Implementado | **RF-FLW-010** — Imutabilidade | Item em `reviewed` não pode ser editado pela API. |
| [ ] Parcial | **RF-FLW-011** — Exclusão | Exclusão lógica é autorizada por `delete:item` e exclusão física exige admin; não foi definida regra distinta para `reviewed`. |
| [ ] Parcial | **RF-FLW-012** — Mensagens | [Tratamento de erros](../../app/handlers/exceptions.py) padroniza erros da API; não há interface ou mensagens específicas do fluxo. |
| [x] Implementado | **RF-FLW-013** — Acúmulo de funções | O sistema acumula permissões na ordem viewer < operator < verifier < reviewer; admin mantém acesso automático. Não foi adicionada segregação de funções. |
| [ ] Fora do escopo inicial | **RF-FLW-014** — Importação/exportação | Opcional; inclusão de CSV/JSON depende de decisão. |
| [x] Implementado | **RF-FLW-015** — Concorrência | Transições e edição de Item exigem `version_id` e usam controle otimista de [AuditMixin](../../app/models/base.py). |

## Auditoria

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [ ] Parcial | **RF-AUD-001** — Histórico de versões | [Eventos ORM](../../app/services/audit_events.py) registram entidades e associações na transação; [serviço](../../app/services/audit_service.py) registra operação, ator e snapshots e expõe histórico por registro. Não foi encontrada API de diferenças entre versões; SQL direto e operações bulk podem não gerar eventos ORM. |
| [ ] Parcial | **RF-AUD-002** — Abrangência | Os eventos agora cobrem também `Item`; novos modelos ainda precisam ser incluídos explicitamente no sistema de auditoria. |
| [ ] Parcial | **RF-AUD-003** — Eventos de autenticação | Proposta para validação. [Serviço de autenticação](../../app/services/auth.py) registra avisos de falha e atualiza `last_login`; não foi encontrado registro estruturado de sucesso e falha com IP. Política de retenção e privacidade depende de decisão. |
| [ ] Parcial | **RF-AUD-004** — Autoria e datas | [AuditMixin](../../app/models/base.py) e [serviços](../../app/services/) incluem metadados; a atribuição de ator em operações internas e de autenticação não está demonstrada para todos os eventos. |
| [x] Implementado | **RF-AUD-005** — Transições | Mudanças de estado do Item geram snapshots auditáveis com operação, autor e versão, na mesma transação. Não há justificativa porque rejeição não foi incluída. |
| [ ] Parcial | **RF-AUD-006** — Imutabilidade do histórico de transições | A API não permite alterar snapshots e grava eventos na transação; alterações diretas no banco ainda não são impedidas por mecanismo de imutabilidade. |
| [ ] Parcial | **RF-AUD-007** — Consulta e filtros | Histórico paginado está disponível para Item e entidades existentes por rotas restritas a admin; ainda não há diferenças entre versões nem filtros adicionais. |
| [ ] Parcial | **RF-AUD-008** — Autorização de auditoria | As rotas existentes exigem `AdminUser`; não há `read:audit` no [enum](../../app/enum/permission_action.py), delegação dessa leitura ou consulta de diferenças. |

## Sequência proposta

Prioridades sugeridas para planejamento; não autorizam mudança da baseline nem dispensam especificação e testes.

1. **Completar proteção de autenticação:** ajustar bloqueio para 15 minutos e testar concorrência real em PostgreSQL. A emissão de tokens foi corrigida e testada em SQLite. Abrange RF-AUT-001 e 008.
2. **Preservar acesso administrativo:** proteger o último admin ativo em exclusão, desativação e alteração de papéis, inclusive sob concorrência; alinhar restauração e `purge` às permissões aprovadas. Abrange RF-AUZ-007/012 e RF-RES-004/005.
3. **Validar identidade e cadastro:** recuperação iniciada por administrador foi implementada. Validar concorrência da confirmação em PostgreSQL e planejar a confirmação de contas existentes. Abrange RF-AUT-005/006.
4. **Alinhar RBAC:** os cinco papéis e a herança padrão foram implementados para Item. Permanecem a revisão das políticas de delegação, da administração de papéis padrão e do catálogo geral. Abrange RF-AUZ-001 a 009 e RF-RES-001/002.
5. **Completar CRUD e auditoria:** decidir padrões de listagem; oferecer consulta de excluídos, diferenças entre versões e `read:audit` se a baseline for mantida. Preservar histórico e transações. Abrange RF-USR-003, RF-RES-003 a 005 e RF-AUD-001/007/008.
6. **Completar o fluxo do Item:** decidir se é necessário adicionar rejeição, justificativa, filtro por autor, transferência entre responsáveis e proteção contra alteração direta do histórico. Abrange RF-FLW-003 a 008/011 e RF-AUD-006.
7. **Tratar propostas condicionais:** decidir perfil próprio, alteração de senha, apresentação de permissões, eventos de autenticação, retenção, importação/exportação e opções futuras antes de incluí-los como entregas obrigatórias.

## Decisões e inconsistências da especificação

- A seção RF-AUZ-011 diz que a baseline não tem hierarquia aprovada, mas RF-AUZ-001/002, as seções 16–18 e o encerramento afirmam que ela está aprovada. Confirmar a redação; este roadmap considera a hierarquia parte da baseline, sem antecipar a regra opcional de escalada por nível.
- A seção 19 mantém 401/403, listagens, interface e eventos de autenticação como pendências, embora apareçam em outros trechos como requisitos ou propostas para validação. Confirmar alcance e critérios antes da homologação.
- A matriz inclui operações de escrita para permissões, enquanto RF-AUZ-005 proíbe criação manual arbitrária e o catálogo deve refletir operações existentes. Decidir quais operações administrativas de catálogo são realmente permitidas.
- Definir se `read_deleted` e `restore` continuarão exclusivos de admin ou serão delegáveis; definir também tempos de tokens, retenção, e-mail, proteção de último admin e exclusão de registros aprovados, conforme seção 19.
- Os requisitos não funcionais das seções 13–14 não possuem critérios mensuráveis completos. Não foram marcados como concluídos neste roadmap funcional; avaliar HTTPS, CSRF, XSS, SQL injection, índices e desempenho separadamente.

## Evidências de teste existentes

Os seguintes arquivos são pontos de partida para validação. A suíte foi executada em SQLite; os três testes específicos de concorrência em PostgreSQL foram ignorados:

- Autenticação e sessão: [test_auth.py](../../tests/integration/test_auth.py), [test_authentication.py](../../tests/security/test_authentication.py), [test_refresh_token_race.py](../../tests/concurrency/test_refresh_token_race.py).
- Bootstrap, autorização e delegação: [test_admin_bootstrap.py](../../tests/e2e/test_admin_bootstrap.py), [test_bootstrap_race.py](../../tests/concurrency/test_bootstrap_race.py), [test_authorization.py](../../tests/security/test_authorization.py), [test_privilege_escalation.py](../../tests/security/test_privilege_escalation.py).
- Recuperação e auditoria: [test_password_reset.py](../../tests/security/test_password_reset.py), [test_audit.py](../../tests/integration/test_audit.py), [test_audit_migration.py](../../tests/integration/test_audit_migration.py).
- Cadastro e confirmação: [test_registration.py](../../tests/integration/test_registration.py), [test_email_confirmation_race.py](../../tests/concurrency/test_email_confirmation_race.py) (corrida apenas em PostgreSQL).

Executar testes somente após confirmar isolamento e autorização do banco, conforme [instruções de teste](../../tests/README.md).
