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
| [ ] Parcial | **RF-AUZ-001** — Modelo RBAC hierárquico | Existem associações N:N em [modelos de junção](../../app/models/join.py), mas [autorização](../../app/dependencies.py) reúne permissões dos papéis associados, sem herança hierárquica. Papel excluído logicamente é ignorado; não há campo `is_active` em Role. |
| [ ] Parcial | **RF-AUZ-002** — Papéis e hierarquia | O [bootstrap](../../app/services/user.py) cria `admin` e a [confirmação](../../app/services/email_verification.py) provisiona `viewer` quando necessário; não foram encontrados provisionamento de `operator`, `verifier` e `reviewer`, nem herança entre eles. |
| [ ] Parcial | **RF-AUZ-003** — Atributos de Role | [Role](../../app/models/role.py) contém identidade, descrição e metadados; usa `deleted_at`, `is_default` e `is_system`, mas não possui `is_active`. |
| [ ] Parcial | **RF-AUZ-004** — Gerenciar papéis | [Rotas](../../app/routers/role.py) e [serviço](../../app/services/role.py) permitem CRUD e associação de permissões e protegem papéis de sistema. Falta provisionar todos os papéis padrão e implementar hierarquia e administração conforme a matriz. |
| [ ] Parcial | **RF-AUZ-005** — Catálogo | [Permission](../../app/models/permission.py) agora persiste `resource` separado, derivado do enum atual de ações; a [migração](../../alembic/versions/f83b20a9d641_add_permission_resource.py) preenche registros existentes, e a [API](../../app/routers/permission.py) retorna e permite filtrar o catálogo por entidade (`user`, `role`, `permission`). A sincronização gera entradas a partir do enum e não permite criação manual arbitrária. Continua parcial: o catálogo depende de manutenção manual do [enum](../../app/enum/permission_action.py), que ainda inclui `execute` sem operação correspondente; adicionar rotas/ações não atualiza automaticamente o enum. |
| [ ] Parcial | **RF-AUZ-006** — Permissões e admin | [Autorização](../../app/dependencies.py) concede acesso automático ao admin e usa ações `ação:recurso`. Viewer é provisionado na confirmação, mas não há matriz hierárquica; o catálogo diverge das operações reais. |
| [ ] Parcial | **RF-AUZ-007** — Usuários e papéis | N:N e atualização de associações existem em [modelos](../../app/models/join.py) e [serviço](../../app/services/user.py). A proteção do último admin não foi encontrada; usuários com `update:user` podem gerenciar associações sujeitos à [política de delegação](../../app/services/permission_policy.py), inclusive sem proibição geral de alteração dos próprios papéis. |
| [ ] Parcial | **RF-AUZ-008** — Papéis e permissões | N:N e atualização estão em [modelos](../../app/models/join.py) e [rotas](../../app/routers/role.py); admin tem acesso automático. A gestão também pode ser delegada por `update:role` sob política de permissões. A confirmação recusa viewer com permissões além de `read:user` e `read:role`, portanto a ampliação prevista na baseline ainda precisa ser reconciliada com a segurança do autocadastro. |
| [ ] Parcial | **RF-AUZ-009** — Verificação de autorização | [Dependências](../../app/dependencies.py), [rotas](../../app/routers/) e [tratamento de erros](../../app/handlers/exceptions.py) implementam verificações, 401 e 403. As rotas de usuário aceitam acesso ao próprio registro sem a permissão correspondente; não há hierarquia nem estado ativo de papel independente da exclusão. |
| [ ] Não implementado | **RF-AUZ-010** — Interface conforme permissões | Proposta incorporada para validação; não foi encontrada interface funcional em [templates](../../app/templates/) ou [static](../../app/static/). A proteção de servidor existe independentemente da interface. |
| [ ] Fora do escopo inicial | **RF-AUZ-011** — Escalada por nível | Pendente de definição. A [política atual](../../app/services/permission_policy.py) restringe delegação a permissões possuídas e reserva papéis de sistema, mas não compara níveis hierárquicos. |
| [ ] Parcial | **RF-AUZ-012** — Último administrador | A [rota](../../app/routers/user.py) impede exclusão física da própria conta admin, mas não foi encontrada proteção geral contra exclusão lógica, desativação ou remoção do papel do último admin ativo. |

## Recursos e CRUD

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [ ] Parcial | **RF-RES-001** — Definição de recursos | `User`, `Role` e `Permission` têm [modelos próprios](../../app/models/) e rotas; o catálogo, porém, deriva de um [enum manual](../../app/enum/permission_action.py), não das operações efetivamente expostas. |
| [ ] Parcial | **RF-RES-002** — Operações CRUD | [Rotas de usuário](../../app/routers/user.py) e [papel](../../app/routers/role.py) fornecem CRUD, exclusão lógica e física. As exclusões físicas não usam uma permissão `purge` específica; catálogo e operações expostas divergem. |
| [ ] Parcial | **RF-RES-003** — Consulta | [Repositório base](../../app/repositories/base.py) oculta excluídos e pagina com ordenação fixa; [rotas de usuário](../../app/routers/user.py) e [papel](../../app/routers/role.py) verificam permissões. Busca e filtros não estão expostos nas listagens gerais. |
| [ ] Parcial | **RF-RES-004** — Exclusão lógica e restauração | Há soft delete e restore em [repositório](../../app/repositories/base.py), [usuários](../../app/routers/user.py) e [papéis](../../app/routers/role.py). As listagens `/audit` incluem ativos e excluídos, não são listagens exclusivas de excluídos; restauração de papéis exige `update:role`, não exclusivamente admin. Permission é somente leitura na API. |
| [ ] Parcial | **RF-RES-005** — Exclusão física | Há endpoints `/hard` separados para usuários e papéis, com histórico tratado pelos [eventos de auditoria](../../app/services/audit_events.py). Usuários exigem admin e papéis `delete:role`, não uma permissão específica `purge`; testes de auditoria passaram em SQLite. |

## Fluxo de verificação e aprovação

Não foi encontrado recurso de negócio configurado com estados, transições ou permissões `verify`/`approve` nas [rotas](../../app/routers/), [modelos](../../app/models/) e [enum de permissões](../../app/enum/permission_action.py). As operações CRUD genéricas existentes não comprovam a implementação desse fluxo.

| Estado | Requisito | Trabalho restante |
| --- | --- | --- |
| [ ] Não implementado | **RF-FLW-001** — Criação em rascunho | Definir recurso aplicável, validar campos e criar registro em rascunho. |
| [ ] Não implementado | **RF-FLW-002** — Consulta individual | Disponibilizar consulta do recurso sujeito ao fluxo. |
| [ ] Não implementado | **RF-FLW-003** — Listagem | Paginar, ordenar e filtrar inclusive por status e autor, com busca textual. |
| [ ] Não implementado | **RF-FLW-004** — Edição | Autorizar edição de rascunho/rejeitado sem restrição de autor. |
| [ ] Não implementado | **RF-FLW-005** — Submissão | Implementar transição para verificação. |
| [ ] Não implementado | **RF-FLW-006** — Verificação | Implementar verificação/rejeição, permissão e justificativa obrigatória. |
| [ ] Não implementado | **RF-FLW-007** — Aprovação | Implementar aprovação/rejeição, permissão e justificativa obrigatória. |
| [ ] Não implementado | **RF-FLW-008** — Correção | Permitir corrigir e ressubmeter registros rejeitados. |
| [ ] Não implementado | **RF-FLW-009** — Reinício | Retornar registro verificado a rascunho ao editar. |
| [ ] Não implementado | **RF-FLW-010** — Imutabilidade | Impedir edição após aprovação. |
| [ ] Não implementado | **RF-FLW-011** — Exclusão | Aplicar regras gerais e definir política específica para aprovados. |
| [ ] Parcial | **RF-FLW-012** — Mensagens | [Tratamento de erros](../../app/handlers/exceptions.py) padroniza erros da API; não há interface ou mensagens específicas do fluxo. |
| [ ] Não implementado | **RF-FLW-013** — Acúmulo de funções | Implementar hierarquia cumulativa e transições sem impor segregação adicional não aprovada. |
| [ ] Fora do escopo inicial | **RF-FLW-014** — Importação/exportação | Opcional; inclusão de CSV/JSON depende de decisão. |
| [ ] Fora do escopo inicial | **RF-FLW-015** — Concorrência | Opcional. Há controle otimista para entidades existentes em [AuditMixin](../../app/models/base.py) e testes em [test_optimistic_locking.py](../../tests/concurrency/test_optimistic_locking.py); não existe recurso de fluxo para verificar sua aplicação. |

## Auditoria

| Estado | Requisito | Evidência e lacuna |
| --- | --- | --- |
| [ ] Parcial | **RF-AUD-001** — Histórico de versões | [Eventos ORM](../../app/services/audit_events.py) registram entidades e associações na transação; [serviço](../../app/services/audit_service.py) registra operação, ator e snapshots e expõe histórico por registro. Não foi encontrada API de diferenças entre versões; SQL direto e operações bulk podem não gerar eventos ORM. |
| [ ] Parcial | **RF-AUD-002** — Abrangência | Os eventos cobrem `User`, `Role`, `Permission`, `UserRole` e `RolePermission`; não há recurso de fluxo ou mecanismo automático para outros modelos futuros. |
| [ ] Parcial | **RF-AUD-003** — Eventos de autenticação | Proposta para validação. [Serviço de autenticação](../../app/services/auth.py) registra avisos de falha e atualiza `last_login`; não foi encontrado registro estruturado de sucesso e falha com IP. Política de retenção e privacidade depende de decisão. |
| [ ] Parcial | **RF-AUD-004** — Autoria e datas | [AuditMixin](../../app/models/base.py) e [serviços](../../app/services/) incluem metadados; a atribuição de ator em operações internas e de autenticação não está demonstrada para todos os eventos. |
| [ ] Não implementado | **RF-AUD-005** — Transições | O fluxo e seu histórico de transições, incluindo justificativa, não foram encontrados. |
| [ ] Não implementado | **RF-AUD-006** — Imutabilidade do histórico de transições | O histórico de transições não existe; a política de imutabilidade geral permanece pendente e não se deve confundir ausência de API de alteração com proteção contra alteração direta no banco. |
| [ ] Parcial | **RF-AUD-007** — Consulta e filtros | [Rotas de usuários](../../app/routers/user.py), [papéis](../../app/routers/role.py) e [permissões](../../app/routers/permission.py) expõem histórico paginado por registro. O histórico de transições e seus filtros propostos não existem. |
| [ ] Parcial | **RF-AUD-008** — Autorização de auditoria | As rotas existentes exigem `AdminUser`; não há `read:audit` no [enum](../../app/enum/permission_action.py), delegação dessa leitura ou consulta de diferenças. |

## Sequência proposta

Prioridades sugeridas para planejamento; não autorizam mudança da baseline nem dispensam especificação e testes.

1. **Completar proteção de autenticação:** ajustar bloqueio para 15 minutos e testar concorrência real em PostgreSQL. A emissão de tokens foi corrigida e testada em SQLite. Abrange RF-AUT-001 e 008.
2. **Preservar acesso administrativo:** proteger o último admin ativo em exclusão, desativação e alteração de papéis, inclusive sob concorrência; alinhar restauração e `purge` às permissões aprovadas. Abrange RF-AUZ-007/012 e RF-RES-004/005.
3. **Validar identidade e cadastro:** recuperação iniciada por administrador foi implementada. Validar concorrência da confirmação em PostgreSQL e planejar a confirmação de contas existentes. Abrange RF-AUT-005/006.
4. **Alinhar RBAC:** provisionar os cinco papéis, modelar herança e matriz, reconciliar catálogo com operações reais e revisar políticas de delegação. Incluir testes de autorização e migrações para alterações de esquema. Abrange RF-AUZ-001 a 009 e RF-RES-001/002.
5. **Completar CRUD e auditoria:** decidir padrões de listagem; oferecer consulta de excluídos, diferenças entre versões e `read:audit` se a baseline for mantida. Preservar histórico e transações. Abrange RF-USR-003, RF-RES-003 a 005 e RF-AUD-001/007/008.
6. **Implementar fluxo em recurso definido:** acordar recurso e política de exclusão de aprovados; criar estados, transições, permissões, justificativas e histórico imutável, com testes de regras e concorrência aplicáveis. Abrange RF-FLW-001 a 013 e RF-AUD-005/006.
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
