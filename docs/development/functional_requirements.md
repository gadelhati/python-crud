# Requisitos Funcionais --- Sistema Web com CRUD, Autenticação e Autorização

**Documento:** Levantamento integrado de requisitos funcionais\
**Versão:** 2.1\
**Data:** 11 de dezembro de 2026\
**Status:** Baseline funcional em consolidação\
**Origem:** Compilação do levantamento realizado nesta conversa e do
documento complementar elaborado pelo Claude.

------------------------------------------------------------------------

## 1. Objetivo

Este documento consolida os requisitos funcionais de um sistema web
genérico para gerenciamento de recursos persistidos em banco de dados,
com operações CRUD, autenticação, autorização baseada em papéis (RBAC) e
auditoria.

A compilação incorpora as decisões do levantamento principal e os
requisitos complementares do documento do Claude. As definições
consolidadas neste documento constituem a baseline funcional; propostas
que ainda dependem de decisão permanecem identificadas como pendentes.

O sistema não será vinculado inicialmente a um domínio de negócio
específico. Os recursos serão definidos previamente durante o
desenvolvimento, cada um com sua própria estrutura de dados e
persistência. Os recursos que exigirem análise formal poderão utilizar
um fluxo de trabalho de verificação e aprovação. O termo `recurso`, usado
no documento complementar, representa um exemplo desse tipo de recurso,
não uma limitação do fluxo a uma entidade específica.

## 2. Convenções e classificação

-   `RF`: requisito funcional.
-   `RN`: regra de negócio.
-   `AUT`: autenticação.
-   `AUZ`: autorização.
-   `USR`: usuários.
-   `ITM`: recurso `recurso` e seu fluxo de trabalho.
-   `AUD`: auditoria.
-   Permissões seguem o formato `ação:recurso`, por exemplo
    `create:user`.
-   Requisitos identificados como **opcionais** ou **candidatos** não
    integram automaticamente o escopo obrigatório da primeira versão.
-   As decisões principais já acordadas são identificadas como
    **baseline**.
-   Decisões consolidadas integram a baseline; somente os pontos ainda
    não definidos permanecem na seção de pendências.

## 3. Visão geral e escopo

### 3.1 Escopo funcional da baseline

A versão inicial deverá contemplar:

-   Autenticação local por `username` ou `email` e senha.
-   Emissão de Access Token JWT e Refresh Token.
-   Rotação e revogação de Refresh Tokens.
-   Bootstrap controlado do primeiro usuário administrador.
-   Autocadastro com confirmação de e-mail.
-   Atribuição automática do papel `viewer` após confirmação do e-mail.
-   Gerenciamento administrativo de usuários.
-   Recuperação de senha por e-mail e redefinição iniciada
    administrativamente.
-   Política de senha com mínimo de 12 caracteres.
-   Bloqueio após cinco tentativas consecutivas malsucedidas, por 15
    minutos.
-   RBAC com associação muitos-para-muitos entre usuários e papéis e
    entre papéis e permissões.
-   Papéis padrão `viewer`, `operator`, `verifier`, `reviewer` e
    `admin`, organizados hierarquicamente.
-   Catálogo de permissões gerado pelo sistema, no formato
    `action:resource`.
-   Fluxo de verificação e aprovação aplicável aos recursos configurados
    para esse processo.
-   Recursos definidos previamente no desenvolvimento e persistidos em
    tabelas próprias.
-   CRUD, exclusão lógica, consulta de excluídos, restauração e exclusão
    física controlada.
-   Auditoria com histórico de versões de entidades e associações.
-   Consulta de auditoria por administradores ou por papéis com
    `read:audit`.

### 3.2 Extensões complementares incorporadas para avaliação

O documento do Claude acrescenta propostas que enriquecem o sistema:

-   Alteração da própria senha mediante senha atual.
-   Paginação, ordenação, filtros e busca nas listagens.
-   Respostas HTTP diferenciadas para falha de autenticação e falta de
    autorização.
-   Declaração explícita da permissão exigida em cada endpoint/ação.
-   Ocultação ou desabilitação, na interface, de ações não autorizadas.
-   Regras de proteção contra escalada de privilégios.
-   Fluxo de trabalho para recursos sujeitos a verificação e aprovação,
    com estados de rascunho, em verificação, verificado, aprovado e
    rejeitado.
-   Justificativa obrigatória para rejeições.
-   Registro de logins bem-sucedidos e malsucedidos.
-   Histórico imutável de transições de estado.
-   Registro de IP nos eventos de autenticação.
-   Requisitos não funcionais de segurança, desempenho e proteção de
    aplicações web.
-   Funcionalidades opcionais: MFA, LDAP/AD/SSO, importação/exportação e
    controle de concorrência.

Essas extensões são detalhadas nas seções seguintes, com indicação de
seu status.

------------------------------------------------------------------------

# PARTE I --- REQUISITOS FUNCIONAIS DA BASELINE

## 4. Autenticação

### RF-AUT-001 --- Autenticação de usuários

O sistema deverá:

1.  Permitir autenticação por nome de usuário (`username`) ou endereço
    de e-mail (`email`), juntamente com a senha.
2.  Disponibilizar um único enpoint de identificação de
    login, aceitando `username` ou `email`.
3.  Validar as credenciais informadas.
4.  Impedir a autenticação de contas inativas, não verificadas ou
    temporariamente bloqueadas.
5.  Atualizar `last_login` após autenticação bem-sucedida.
6.  Emitir os tokens definidos no RF-AUT-002 após autenticação
    bem-sucedida.

### RF-AUT-002 --- Emissão e gerenciamento de tokens

O sistema deverá:

1.  Emitir um Access Token no formato JWT após autenticação
    bem-sucedida.
2.  Emitir um Refresh Token associado à sessão autenticada.
3.  Utilizar o Access Token para autenticar e autorizar requisições
    subsequentes.
4.  Permitir a renovação do Access Token mediante apresentação de
    Refresh Token válido.
5.  Implementar rotação de Refresh Token, invalidando o token anterior
    após sua utilização.
6.  Permitir o encerramento da sessão, revogando os tokens associados a
    ela.
7.  Recusar tokens inválidos, expirados ou revogados.
8.  Impedir a reutilização de Refresh Tokens já utilizados.

Os tempos de expiração e os detalhes de armazenamento serão definidos na
especificação técnica.

### RF-AUT-003 --- Autenticação multifator

**Baseline:** MFA não fará parte da versão inicial. A autenticação será
realizada exclusivamente por usuário e senha.

**Proposta opcional do Claude:** oferecer autenticação em dois fatores
(2FA/MFA) em fase posterior.

### RF-AUT-004 --- Bootstrap do primeiro administrador

O sistema deverá:

1.  Disponibilizar mecanismo controlado para criação do primeiro usuário
    administrador.
2.  Atribuir o papel `admin` ao usuário criado pelo bootstrap.
3.  Permitir a execução do bootstrap somente quando a condição de
    inicialização estiver satisfeita.
4.  Impedir que o mecanismo seja reutilizado para criação irrestrita de
    administradores após sua conclusão normal.

### RF-AUT-005 --- Autocadastro e confirmação de e-mail

O sistema deverá:

1.  Permitir que pessoas realizem o próprio cadastro.
2.  Solicitar, no mínimo, nome completo, nome de usuário, endereço de
    e-mail e senha.
3.  Enviar mensagem de confirmação para o endereço informado.
4.  Disponibilizar mecanismo para confirmação do endereço de e-mail.
5.  Impedir a autenticação antes da confirmação do endereço.
6.  Não permitir que o usuário escolha ou atribua papéis durante o
    autocadastro.
7.  Atribuir automaticamente o papel padrão `viewer` após a confirmação
    do e-mail.
8.  Não conceder privilégios administrativos em decorrência do
    autocadastro ou da confirmação.

### RF-AUT-006 --- Recuperação e redefinição de senha

O sistema deverá:

1.  Permitir que o usuário solicite recuperação de senha informando seu
    endereço de e-mail.
2.  Enviar link temporário para redefinição.
3.  Validar o token de recuperação antes de permitir a definição de nova
    senha.
4.  Impedir a reutilização de tokens utilizados ou expirados.
5.  Permitir que administradores autorizados iniciem o processo de
    redefinição de senha de outros usuários.
6.  Exigir que o próprio usuário defina a nova senha por procedimento
    seguro.
7.  Não permitir que administradores visualizem ou obtenham a senha do
    usuário.
8.  Revogar as sessões existentes após a alteração da senha.

### RF-AUT-007 --- Política de senhas

O sistema deverá:

1.  Exigir senhas com no mínimo 12 caracteres.
2.  Permitir frases-senha e espaços.
3.  Exigir pelo menos uma letra maiúscula, uma letra minúscula, um número
    e um caractere especial. Espaços não contam como caracteres especiais.
4.  Rejeitar senhas conhecidas por terem sido comprometidas, quando
    houver mecanismo de verificação disponível.
5.  Armazenar senhas exclusivamente por hash criptográfico apropriado
    para senhas.
6.  Não armazenar senhas em texto puro.

### RF-AUT-008 --- Proteção contra tentativas malsucedidas

O sistema deverá:

1.  Contabilizar tentativas consecutivas malsucedidas de autenticação.
2.  Bloquear temporariamente a conta após cinco tentativas consecutivas
    malsucedidas.
3.  Aplicar bloqueio com duração de 15 minutos.
4.  Recusar tentativas enquanto a conta estiver bloqueada.
5.  Zerar o contador após autenticação bem-sucedida.
6.  Permitir novas tentativas após o término do bloqueio.
7.  Tratar requisições simultâneas de modo que não seja possível
    contornar o limite.

### RF-AUT-009 --- Alteração da própria senha

O sistema deverá permitir que o usuário autenticado altere a própria senha,
informando a senha atual e uma nova senha que atenda à política definida no
RF-AUT-007.

A alteração deverá invalidar as sessões existentes, incluindo tokens de
acesso e de atualização, conforme a regra já estabelecida para mudança de
senha.

## 5. Usuários

### RF-USR-001 --- Dados e atributos do usuário

A entidade `User` deverá contemplar, no mínimo:

  -----------------------------------------------------------------------
  Atributo                            Finalidade
  ----------------------------------- -----------------------------------
  `id`                                Identificador UUID

  `name`                              Nome completo

  `username`                          Nome de usuário único

  `email`                             Endereço de e-mail único

  `password`                          Hash da senha

  `is_active`                         Indica se a conta está ativa

  `is_verified`                       Indica se o endereço de e-mail foi
                                      confirmado

  `last_login`                        Data e hora do último acesso

  `failed_login_attempts`             Quantidade de tentativas
                                      consecutivas malsucedidas

  `locked_until`                      Data e hora até quando a conta
                                      permanece bloqueada

  `created_at`                        Data e hora da criação

  `created_by`                        Usuário responsável pela criação,
                                      quando aplicável

  `updated_at`                        Data e hora da última atualização

  `updated_by`                        Usuário responsável pela
                                      atualização, quando aplicável
  -----------------------------------------------------------------------

Os campos de autoria deverão admitir ausência de usuário responsável
quando a operação for executada por processo interno, bootstrap ou
autocadastro.

### RF-USR-002 --- Gerenciamento administrativo de usuários

O sistema deverá:

1.  Permitir que usuários autorizados consultem usuários cadastrados.
2.  Permitir cadastro administrativo de usuários.
3.  Permitir atualização dos dados dos usuários.
4.  Permitir exclusão lógica de usuários.
5.  Permitir ativação e desativação de contas.
6.  Permitir associação e remoção de papéis, conforme RF-AUZ-007.
7.  Restringir operações administrativas às permissões correspondentes.
8.  Impedir que usuários comuns alterem os próprios papéis.
9.  Permitir que usuário com papel adequado à gerencia de papeis, altere seus próprios papéis, observada a proteção do último administrador ativo.

### RF-USR-003 --- Listagem de usuários

**Proposta complementar do Claude --- incorporada para validação:**
disponibilizar listagem de usuários com paginação, ordenação e filtros.

### RF-USR-004 --- Consulta e edição dos próprios dados

**Proposta complementar incorporada:**
permitir que qualquer usuário autenticado visualize e edite os próprios
dados, independentemente das permissões administrativas, respeitando os
campos que podem ser alterados pelo próprio titular.

Essa proposta não concede ao usuário capacidade de alterar seus papéis,
estado de verificação, estado de ativação, contadores de autenticação ou
metadados de auditoria.

## 6. Autorização e RBAC

### RF-AUZ-001 --- Modelo de autorização

O sistema deverá adotar RBAC hierárquico (Role-Based Access Control).

-   Um usuário poderá possuir vários papéis.
-   Um papel poderá estar associado a vários usuários.
-   Um papel poderá possuir várias permissões.
-   Uma permissão poderá estar associada a vários papéis.
-   As permissões efetivas do usuário serão obtidas a partir dos papéis
    ativos associados e da herança hierárquica.
-   Cada papel herdará as permissões dos papéis que estiverem abaixo
    dele na hierarquia.
-   Não haverá concessão direta de permissões individuais a usuários.

### RF-AUZ-002 --- Papéis padrão e hierarquia

O sistema deverá criar os seguintes papéis padrão, na ordem hierárquica
indicada:

`viewer` < `operator` < `verifier` < `reviewer` < `admin`

| Papel | Responsabilidade |
| --- | --- |
| `viewer` | Consultar os recursos e dados para os quais possua acesso. |
| `operator` | Criar, editar e submeter registros dos recursos sujeitos ao fluxo de aprovação. |
| `verifier` | Verificar registros submetidos e aprová-los para a etapa de revisão ou rejeitá-los. |
| `reviewer` | Aprovar ou rejeitar registros que tenham concluído a verificação. |
| `admin` | Administrar usuários, papéis e permissões e possuir acesso integral ao sistema. |

Cada papel herdará as permissões dos papéis inferiores. Assim, por
exemplo, `reviewer` também terá as permissões de `verifier`, `operator`
e `viewer`.

O papel `admin` será atribuído ao primeiro usuário criado pelo
bootstrap. O papel `viewer` será atribuído após a confirmação de e-mail
dos usuários de autocadastro. Os demais papéis serão atribuídos por
administradores autorizados.

### RF-AUZ-003 --- Atributos da entidade Role

A entidade `Role` deverá contemplar:

  Atributo        Finalidade
  --------------- ------------------------------------------------
  `id`            Identificador UUID
  `name`          Nome único do papel
  `description`   Descrição
  `is_active`     Indica se o papel está ativo
  `created_at`    Data e hora da criação
  `created_by`    Responsável pela criação, quando aplicável
  `updated_at`    Data e hora da última atualização
  `updated_by`    Responsável pela atualização, quando aplicável

### RF-AUZ-004 --- Gerenciamento de papéis

O sistema deverá:

1.  Criar automaticamente os papéis padrão `viewer`, `operator`,
    `verifier`, `reviewer` e `admin`.
2.  Manter a hierarquia padrão definida no RF-AUZ-002.
3.  Permitir que administradores consultem os papéis.
4.  Permitir que administradores criem papéis adicionais, quando
    necessário.
5.  Permitir que administradores atualizem as descrições e permissões
    dos papéis, respeitadas as regras de herança.
6.  Permitir exclusão lógica de papéis adicionais, respeitando
    associações existentes.
7.  Permitir associação de permissões aos papéis.
8.  Proteger os papéis padrão e sua hierarquia contra alterações ou
    exclusões que comprometam suas finalidades.

### RF-AUZ-005 --- Catálogo e atributos de permissões

As permissões serão geradas e mantidas pelo sistema, a partir dos
recursos e operações efetivamente implementados.

A entidade `Permission` deverá contemplar:

  Atributo        Finalidade
  --------------- ------------------------------------------------
  `id`            Identificador UUID
  `name`          Identificador no formato `action:resource`
  `description`   Descrição
  `resource`      Identificador do recurso protegido
  `action`        Operação autorizada
  `created_at`    Data e hora da criação
  `created_by`    Responsável pela criação, quando aplicável
  `updated_at`    Data e hora da última atualização
  `updated_by`    Responsável pela atualização, quando aplicável

O sistema deverá:

1.  Gerar automaticamente permissões para operações disponíveis.
2.  Disponibilizar o catálogo para associação aos papéis.
3.  Permitir consulta administrativa do catálogo.
4.  Impedir criação manual de permissões arbitrárias.
5.  Atualizar o catálogo quando novos recursos ou operações forem
    disponibilizados.
6.  Persistir o catálogo no banco de dados.

### RF-AUZ-006 --- Permissões e acesso administrativo

As permissões deverão seguir o formato `ação:recurso`, por exemplo:

-   `create:user`
-   `read:user`
-   `update:user`
-   `delete:user`
-   `purge:user`
-   `create:role`
-   `read:role`
-   `update:role`
-   `delete:role`
-   `create:permission`
-   `read:permission`

O papel `admin` terá acesso integral e automático a todas as
funcionalidades e permissões, inclusive as adicionadas futuramente. Esse
acesso poderá ser implementado como regra explícita de autorização, sem
exigir associação física de cada permissão ao papel.

As permissões específicas de cada papel serão definidas pela matriz
hierárquica da seção 17. O papel `viewer` será a base da hierarquia e
receberá inicialmente as permissões de consulta ali indicadas.

O administrador poderá ajustar as permissões dos papéis, respeitando a
herança: um papel superior sempre acumulará as permissões efetivas dos
papéis inferiores.

### RF-AUZ-007 --- Associação entre usuários e papéis (UserRole)

O sistema deverá:

1.  Permitir múltiplos papéis por usuário e múltiplos usuários por
    papel.
2.  Permitir que somente usuários com autorização administrativa
    gerenciem as associações.
3.  Impedir que usuários comuns alterem os próprios papéis.
4.  Permitir que usuário com papel `admin` gerencie os próprios papéis.
5.  Impedir que operações deixem o sistema sem administradores ativos.
6.  Preservar a integridade das associações durante remoções.

### RF-AUZ-008 --- Associação entre papéis e permissões (RolePermission)

O sistema deverá:

1.  Permitir múltiplas permissões por papel e múltiplos papéis por
    permissão.
2.  Permitir que somente administradores gerenciem as associações.
3.  Aplicar acesso integral automático ao papel `admin`.
4.  Permitir ampliação ou restrição das permissões do papel `viewer`.
5.  Considerar alterações nas próximas verificações de autorização.

### RF-AUZ-009 --- Verificação de autorização

O sistema deverá:

1.  Verificar a permissão exigida antes de executar cada operação
    protegida.
2.  Associar explicitamente cada endpoint/ação à permissão necessária.
3.  Retornar HTTP 401 para requisições não autenticadas ou com
    autenticação inválida.
4.  Retornar HTTP 403 para requisições autenticadas sem a permissão
    necessária.
5.  Considerar o estado ativo da conta e dos papéis durante a
    autorização.
6.  Não impor restrição de propriedade do registro: quando a permissão
    permitir a operação, o usuário poderá atuar sobre qualquer registro
    do recurso, salvo regra de fluxo específica do próprio recurso.

### RF-AUZ-010 --- Interface conforme permissões

**Proposta complementar do Claude --- incorporada para validação:** a
interface deverá ocultar ou desabilitar ações para as quais o usuário
não possua permissão.

A proteção na interface é complementar. A autorização deverá ser
obrigatoriamente validada no servidor, independentemente do
comportamento da interface.

### RF-AUZ-011 --- Prevenção de escalada de privilégios

**Proposta complementar do Claude --- pendente de definição:** impedir
que um usuário atribua a outro usuário um papel superior ao seu próprio.

Essa regra pressupõe a existência de uma hierarquia de papéis. Ela não
integra a baseline atual, que define RBAC por associação de papéis e
permissões, sem hierarquia aprovada.

### RF-AUZ-012 --- Proteção do último administrador

O sistema deverá impedir a exclusão, desativação ou rebaixamento do
último administrador ativo, de modo que sempre exista pelo menos um
usuário administrador ativo.

## 7. Recursos e operações CRUD

### RF-RES-001 --- Definição dos recursos

1.  Os recursos serão definidos previamente durante o desenvolvimento.
2.  Cada recurso terá estrutura de dados própria.
3.  Os registros serão persistidos no banco de dados.
4.  A inclusão de novos tipos de recurso dependerá de alterações no
    desenvolvimento.
5.  Não será necessária, nesta versão, uma entidade genérica `Resource`
    no banco de dados.
6.  O catálogo de recursos e operações será derivado da implementação da
    aplicação.

Exemplos de recursos: `user`, `role`, `permission` e recursos de negócio
como `book`, `author`, `publisher` ou `recurso`.

### RF-RES-002 --- Operações CRUD

O sistema deverá disponibilizar, conforme aplicável a cada recurso:

-   `create`: criação de registros.
-   `read`: consulta de registros.
-   `update`: atualização de registros.
-   `delete`: exclusão lógica.
-   `purge`: exclusão física, mediante permissão específica.

O catálogo deverá refletir somente operações efetivamente implementadas
para cada recurso.

### RF-RES-003 --- Consulta de registros

Um usuário com `read:resource` poderá consultar todos os registros não
excluídos logicamente daquele recurso, sem restrição por proprietário.

**Proposta complementar do Claude --- incorporada para validação:** as
listagens poderão oferecer paginação, ordenação, busca textual e filtros
específicos do recurso.

### RF-RES-004 --- Exclusão lógica e restauração

O sistema deverá:

1.  Tratar `delete` como exclusão lógica por padrão.
2.  Preservar os dados no banco de dados.
3.  Ocultar registros excluídos das consultas convencionais.
4.  Disponibilizar consulta específica de registros excluídos.
5.  Restringir consulta de registros excluídos a administradores.
6.  Permitir que administradores restaurem registros excluídos.
7.  Retornar o registro ao estado ativo após restauração.

Foram identificadas as permissões candidatas `read_deleted:resource` e
`restore:resource`. A decisão atual restringe essas operações a
administradores; a eventual delegação por permissões específicas deverá
ser confirmada.

### RF-RES-005 --- Exclusão física

O sistema deverá:

1.  Disponibilizar `purge` como operação separada de `delete`.
2.  Exigir permissão específica para executar a exclusão física.
3.  Remover definitivamente o registro do armazenamento operacional.
4.  Impedir sua recuperação pelas funcionalidades convencionais.
5.  Preservar o histórico de auditoria relacionado ao registro removido.

A política de retenção e a preservação de referências históricas deverão
ser definidas na especificação técnica.

------------------------------------------------------------------------

# PARTE II --- FLUXO DE TRABALHO DOS RECURSOS

## 8. Abrangência do fluxo de trabalho

A aplicação deverá oferecer um fluxo de verificação e aprovação que
possa ser associado aos recursos gerenciados que necessitem desse
processo.

O fluxo será aplicável aos recursos/itens gerenciados pela aplicação,
não ficando restrito a uma entidade denominada `item`.

Os requisitos desta parte utilizam `resource` como identificador
genérico do recurso. Cada registro deverá percorrer as etapas do fluxo
compatíveis com sua situação, sem prejuízo das operações CRUD
correspondentes.

## 9. Papéis envolvidos no fluxo

O fluxo utiliza os papéis padrão definidos no RF-AUZ-002:

| Papel | Atuação no fluxo |
| --- | --- |
| `viewer` | Consulta registros, sem executar transições de estado. |
| `operator` | Cria, edita e submete registros para verificação. |
| `verifier` | Verifica registros submetidos, podendo concluir a verificação ou rejeitá-los. |
| `reviewer` | Analisa registros verificados, podendo aprová-los ou rejeitá-los. |
| `admin` | Possui todas as permissões, inclusive as etapas do fluxo e a administração do sistema. |

A hierarquia é cumulativa: cada papel herda as permissões dos papéis
inferiores. Portanto, `reviewer` também pode executar as operações
atribuídas a `verifier`, `operator` e `viewer`.

## 10. Permissões dos recursos sujeitos ao fluxo

O catálogo de permissões deverá contemplar:

  -----------------------------------------------------------------------
  Recurso                             Permissões
  ----------------------------------- -----------------------------------
  Usuário                             `create:user`, `read:user`,
                                      `update:user`, `delete:user`

  Papel                               `create:role`, `read:role`,
                                      `update:role`, `delete:role`

  Permissão                           `create:permission`,
                                      `read:permission`,
                                      `update:permission`,
                                      `delete:permission`

  Recurso sujeito ao fluxo            `create:resource`, `read:resource`,
                                      `update:resource`, `do:resource`,
                                      `verify:resource`, `review:resource`,
                                      `delete:resource`
  -----------------------------------------------------------------------

Para os recursos configurados com fluxo de trabalho, são necessárias
as ações específicas `do:resource`, `verify:resource` e `review:resource`.
Elas não são operações CRUD convencionais, mas ações de domínio.

O documento do Claude descarta a ação genérica `execute`. Essa proposta
é compatível com a decisão de usar permissões explícitas por operação e
recurso.

Para exclusão lógica e física, aplicam-se as permissões gerais
`delete:resource` e `purge:resource`. A política de exclusão de cada
recurso deverá respeitar a matriz de autorização e as regras específicas
definidas para esse recurso.

## 11. Estados e transições dos recursos sujeitos ao fluxo

### 11.1 Estados

  -----------------------------------------------------------------------
  Estado                              Descrição
  ----------------------------------- -----------------------------------
  Rascunho                            Recurso recém-criado ou retornado ao
                                      início após edição.

  Em verificação                      Recurso submetido pelo operador,
                                      aguardando verificador.

  Verificado                          Recurso conferido pelo verificador,
                                      aguardando revisor.

  Rejeitado                           Recurso recusado pelo verificador ou
                                      revisor, com justificativa.

  Aprovado                            Registro aprovado pelo revisor. Estado
                                      final.
  -----------------------------------------------------------------------

### 11.2 Transições propostas

  -----------------------------------------------------------------------
  Transição               Responsável             Permissão
  ----------------------- ----------------------- -----------------------
  Novo → Rascunho         `operator` ou superior  `create:resource`

  Rascunho/Rejeitado → Em `operator` ou superior  `do:resource`
  verificação                                     

  Em verificação →        `verifier` ou superior  `verify:resource`
  Verificado                                      

  Em verificação →        `verifier` ou superior  `verify:resource`
  Rejeitado                                       

  Verificado → Aprovado   `reviewer` ou superior  `review:resource`

  Verificado → Rejeitado  `reviewer` ou superior  `review:resource`

  Verificado → Rascunho,  `operator` ou superior  `update:resource`
  por edição                                      
  -----------------------------------------------------------------------

### 11.3 Requisitos funcionais do fluxo

**RF-FLW-001 --- Criação:** permitir criar recurso com validação de campos
obrigatórios e formatos. O recurso deverá iniciar em estado `Rascunho`.

**RF-FLW-002 --- Consulta individual:** permitir consultar um recurso por
identificador.

**RF-FLW-003 --- Listagem:** permitir listar registros com paginação,
ordenação, busca textual e filtros, incluindo status e autor.

**RF-FLW-004 --- Edição:** permitir que usuário com capacidade de
operação edite qualquer registro em estado `Rascunho` ou `Rejeitado`,
sem restrição por autor.

**RF-FLW-005 --- Execução pelo operador:** permitir ao operador concluir a
etapa operacional do recurso com a permissão `do:resource`, encaminhando-o
para verificação.

**RF-FLW-006 --- Verificação:** permitir que usuário com `verify:resource`
marque o recurso como `Verificado` ou `Rejeitado`. A rejeição deverá exigir
justificativa.

**RF-FLW-007 --- Revisão:** permitir que usuário com `review:resource`
aprove recurso verificado ou o rejeite. A rejeição deverá exigir
justificativa.

**RF-FLW-008 --- Retorno para correção:** recurso rejeitado deverá retornar
ao operador para correção e nova submissão.

**RF-FLW-009 --- Reinício do fluxo:** a edição de recurso já verificado
deverá reiniciar o fluxo, retornando-o a `Rascunho`.

**RF-FLW-010 --- Imutabilidade após aprovação:** registro aprovado não
poderá ser editado.

**RF-FLW-011 --- Exclusão:** a exclusão de registros deverá obedecer às
permissões do recurso e às regras gerais de exclusão lógica e física.
A exclusão de registros aprovados deverá ser tratada conforme regra
específica a ser definida para o recurso.

**RF-FLW-012 --- Mensagens:** o sistema deverá exibir mensagens claras
de sucesso e de erro de validação.

**RF-FLW-013 --- Acúmulo de funções:** as permissões são cumulativas
pela hierarquia. Não se estabelece, nesta versão, uma regra adicional
de segregação de funções que impeça um mesmo usuário de atuar em mais
de uma etapa do fluxo. A necessidade de impedir que o autor verifique
ou aprove o próprio registro deverá ser definida como regra de negócio.

**RF-FLW-014 --- Importação e exportação (opcional):** permitir importar
e exportar registros em CSV e/ou JSON.

**RF-FLW-015 --- Concorrência na edição (opcional):** controlar
concorrência para evitar sobrescrita simultânea de alterações.

------------------------------------------------------------------------

# PARTE III --- AUDITORIA E HISTÓRICO

## 12. Auditoria completa

### RF-AUD-001 --- Histórico de versões

O sistema deverá:

1.  Registrar as operações realizadas sobre os recursos gerenciados.
2.  Manter histórico de cada versão dos registros.
3.  Identificar o usuário responsável por cada operação, quando
    aplicável.
4.  Registrar data e hora das alterações.
5.  Identificar o tipo de operação: criação, atualização, exclusão
    lógica, restauração ou exclusão física.
6.  Permitir consultar versões anteriores.
7.  Permitir consultar diferenças entre versões.
8.  Preservar histórico mesmo após exclusão física do registro
    operacional.
9.  Registrar alterações nas associações `UserRole` e `RolePermission`.

A estratégia será baseada em tabelas históricas, mantendo cada versão,
em vez de armazenar somente os estados anterior e atual.

### RF-AUD-002 --- Abrangência

A auditoria deverá contemplar:

-   `User`
-   `Role`
-   `Permission`
-   `UserRole`
-   `RolePermission`
-   Todos os recursos/itens gerenciados pela aplicação.

### RF-AUD-003 --- Eventos de autenticação

**Proposta complementar do Claude --- incorporada para validação:**
registrar logins bem-sucedidos e malsucedidos, com data, usuário e
endereço IP.

O registro de IP deverá observar a política de privacidade e retenção
definida para o sistema.

### RF-AUD-004 --- Autoria e datas

O sistema deverá registrar autoria e data de criação e alteração de cada
registro, em complemento aos atributos `created_at`, `created_by`,
`updated_at` e `updated_by` das entidades aplicáveis.

### RF-AUD-005 --- Transições do Recurso

Para cada recurso configurado com o fluxo, o sistema deverá registrar cada
transição de estado, incluindo:

-   Quem executou a transição.
-   Quando a transição ocorreu.
-   Estado anterior.
-   Novo estado.
-   Justificativa, quando exigida.

### RF-AUD-006 --- Imutabilidade do histórico

O documento do Claude determina que o histórico de transições seja
imutável, somente de inserção, sem edição ou exclusão, inclusive por
administradores.

Essa exigência é incorporada como requisito para o histórico de
transições do Recurso e como proposta de política para os demais registros
históricos. A política geral de imutabilidade e retenção deverá ser
formalizada na especificação técnica.

### RF-AUD-007 --- Consulta e filtros

O sistema deverá permitir consultar o histórico por registro. Para o
histórico de transições do Recurso, o documento complementar propõe filtros
por usuário, período e tipo de transição.

### RF-AUD-008 --- Autorização da auditoria

Uma única permissão será utilizada para o módulo:

-   `read:audit`: consultar eventos, histórico de versões e diferenças
    entre versões.

O papel `admin` terá acesso automático. Outros papéis poderão receber
essa permissão por associação administrativa.

A consulta será somente de leitura pela interface. Os registros
históricos não poderão ser alterados ou excluídos por funcionalidades
convencionais do sistema.

------------------------------------------------------------------------

# PARTE IV --- REQUISITOS NÃO FUNCIONAIS COMPLEMENTARES

## 13. Segurança

O documento do Claude inclui os seguintes requisitos não funcionais, que
são mantidos nesta compilação, mas não são classificados como requisitos
funcionais:

-   HTTPS obrigatório.
-   Proteção contra CSRF.
-   Proteção contra XSS.
-   Proteção contra SQL Injection.
-   Tempo de expiração configurável para tokens e sessões.
-   Política de complexidade de senha.

A política de senha funcional estabelece mínimo de 12 caracteres e exige
pelo menos uma letra maiúscula, uma letra minúscula, um número e um
caractere especial, sem deixar de permitir frases-senha e espaços. O
mecanismo de armazenamento deverá utilizar hash apropriado para senhas.

## 14. Desempenho e experiência de uso

O catálogo de permissões deverá contemplar:

-   Paginação no servidor para listagens.
-   Índices nos campos utilizados em filtros.
-   Desempenho adequado nas listagens.
-   Mensagens claras de sucesso e erro de validação.

Esses pontos deverão ser detalhados em requisitos não funcionais
mensuráveis na próxima etapa.

------------------------------------------------------------------------

# PARTE V --- CATÁLOGOS E MATRIZES

## 15. Catálogo geral de permissões

As permissões serão geradas automaticamente conforme as operações
efetivamente disponibilizadas por cada recurso.

  -------------------------------------------------------------------------
  Ação                    Identificador             Finalidade
  ----------------------- ------------------------- -----------------------
  Criação                 `create:resource`         Criar registros

  Consulta                `read:resource`           Consultar registros não
                                                    excluídos

  Atualização             `update:resource`         Atualizar registros

  Exclusão lógica         `delete:resource`         Excluir logicamente

  Exclusão física         `purge:resource`          Excluir fisicamente

  Consulta de excluídos   `read_deleted:resource`   Consultar registros
                                                    excluídos

  Restauração             `restore:resource`        Restaurar registros
                                                    excluídos

  Verificação             `verify:resource`         Executar verificação de
                                                    domínio, quando
                                                    aplicável

  Revisão                 `review:resource`         Executar revisão de
                                                    domínio, quando
                                                    aplicável

  Auditoria               `read:audit`              Consultar eventos e
                                                    histórico de auditoria
  -------------------------------------------------------------------------

`resource` representa o identificador do recurso protegido. As ações
`do`, `verify` e `review` somente deverão ser geradas para recursos que
implementem esse fluxo.

O documento do Claude descarta a ação genérica `execute`; esta
compilação mantém o modelo de ações explícitas.

## 16. Visão geral dos papéis padrão

| Papel | Capacidades principais |
| --- | --- |
| `viewer` | Consulta dos recursos e dados autorizados. |
| `operator` | Todas as capacidades de `viewer`, além de criar, editar e submeter registros dos recursos sujeitos ao fluxo. |
| `verifier` | Todas as capacidades de `operator`, além de verificar e rejeitar registros submetidos. |
| `reviewer` | Todas as capacidades de `verifier`, além de aprovar ou rejeitar registros verificados. |
| `admin` | Acesso integral e automático ao sistema, incluindo administração de usuários, papéis e permissões. |

A hierarquia não impede que permissões adicionais sejam atribuídas
administrativamente aos papéis, desde que isso não contrarie as regras
de segurança e a herança estabelecida.

## 17. Matriz hierárquica de papéis

A matriz abaixo representa as permissões efetivas decorrentes da
hierarquia. Cada papel herda as permissões dos papéis que o antecedem.

| Permissão | viewer | operator | verifier | reviewer | admin |
| --- | :-: | :-: | :-: | :-: | :-: |
| `read:resource` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `read:user`, `read:role` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `create:resource` |  | ✓ | ✓ | ✓ | ✓ |
| `update:resource` |  | ✓ | ✓ | ✓ | ✓ |
| `do:resource` |  | ✓ | ✓ | ✓ | ✓ |
| `verify:resource` |  |  | ✓ | ✓ | ✓ |
| `review:resource` |  |  |  | ✓ | ✓ |
| `read:permission` |  |  |  | ✓ | ✓ |
| `delete:resource` |  |  |  |  | ✓ |
| `create/update/delete:user` |  |  |  |  | ✓ |
| `create/update/delete:role` |  |  |  |  | ✓ |
| `create/update/delete:permission` |  |  |  |  | ✓ |

As permissões de fluxo (`do:resource`, `verify:resource` e `review:resource`) serão
geradas para os recursos gerenciados pela aplicação. As demais
permissões específicas serão geradas conforme as operações efetivamente
implementadas.

------------------------------------------------------------------------

# PARTE VI --- DECISÕES E PONTOS PENDENTES

## 18. Decisões consolidadas da baseline

| Tema | Decisão |
| --- | --- |
| Natureza | CRUD genérico |
| Recursos | Definidos previamente no desenvolvimento |
| Persistência | Banco de dados, com estrutura própria por recurso |
| Autorização | RBAC hierárquico |
| Hierarquia | `viewer` < `operator` < `verifier` < `reviewer` < `admin` |
| Papéis padrão | `viewer`, `operator`, `verifier`, `reviewer` e `admin` |
| Herança | Cada papel herda as permissões dos papéis inferiores |
| Permissões | Geradas automaticamente por ação e recurso |
| Associação usuário--papel | N:N |
| Associação papel--permissão | N:N |
| Acesso admin | Integral e automático |
| Papel padrão no autocadastro | `viewer`, após confirmação de e-mail |
| Login | `username` ou `email` e senha |
| Tokens | Access Token JWT e Refresh Token |
| Renovação | Rotação de Refresh Token |
| MFA | Fora do escopo inicial |
| Cadastro | Bootstrap e autocadastro com confirmação de e-mail |
| Recuperação de senha | E-mail e processo administrativo |
| Senha mínima | 12 caracteres |
| Bloqueio | 5 falhas consecutivas por 15 minutos |
| Exclusão padrão | Lógica |
| Exclusão física | `purge`, com permissão específica |
| Registros excluídos | Ocultos das consultas comuns; consulta e restauração restritas a administradores |
| Auditoria | Histórico completo de versões |
| Consulta à auditoria | `admin` ou papéis com `read:audit` |
| Restrição por proprietário | Não há restrição geral por autor/proprietário |
| Fluxo de aprovação | Aplicável aos recursos definidos para verificação e aprovação |

## 19. Pontos pendentes para validação

Os pontos abaixo ainda precisam de definição antes do encerramento da
especificação funcional:

1. **Autorização de exclusão:** detalhar a regra de exclusão dos recursos
   sujeitos ao fluxo, inclusive registros aprovados, e sua relação com
   `delete` lógico e `purge` físico.
2. **Leitura do próprio usuário:** confirmar se todo usuário autenticado
   poderá visualizar e editar os próprios dados, independentemente de
   permissões, e quais campos poderão ser alterados.
3. **Alteração da própria senha:** confirmar a inclusão do fluxo com
   validação da senha atual.
4. **Atribuição de papéis:** definir se um administrador poderá atribuir
   papéis superiores ao seu próprio nível e quais restrições serão
   aplicadas para evitar escalada indevida de privilégios.
5. **Listagens:** confirmar paginação, ordenação, filtros e busca textual
   como padrão para todos os recursos ou conforme cada recurso.
6. **Respostas HTTP:** formalizar os códigos 401 e 403 para falhas de
   autenticação e autorização.
7. **Interface:** confirmar ocultação/desabilitação de ações não
   autorizadas, mantendo sempre a validação obrigatória no servidor.
8. **Eventos de autenticação:** confirmar registro de IP em logins
   bem-sucedidos e malsucedidos e definir retenção.
9. **Histórico imutável:** definir se a política somente de inserção,
   sem edição ou exclusão inclusive por administradores, será aplicada a
   todo o histórico ou inicialmente às transições do fluxo.
10. **Permissões especiais:** padronizar `read_deleted:resource` e
    `restore:resource`, mantendo a regra atual de acesso administrativo
    até eventual delegação.
11. **Tempos de tokens:** definir validade de Access Token e Refresh
    Token e comportamento diante de reutilização de Refresh Token.
12. **E-mail:** definir validade dos tokens de confirmação e recuperação,
    reenvio e limites de solicitações.
13. **Bloqueio:** detalhar reinicialização do contador após o fim do
    bloqueio e tratamento de tentativas distribuídas.
14. **Último administrador:** formalizar os cenários de proteção contra
    exclusão, desativação, remoção de papel ou rebaixamento.
15. **Importação/exportação:** decidir se CSV/JSON será incluído em
    versão futura.
16. **Concorrência:** decidir se será implementado controle de
    concorrência para evitar sobrescrita simultânea.
17. **Integração externa:** MFA e LDAP/AD/SSO permanecem opcionais e
    fora do escopo inicial.

## 20. Encerramento

Este documento compila o levantamento principal e o documento
complementar do Claude, preservando os requisitos genéricos de
autenticação, autorização, CRUD e auditoria, além das propostas
adicionais de fluxo de trabalho, usabilidade, segurança e desempenho.

As propostas conflitantes ou ainda não confirmadas foram mantidas
explicitamente como pendências, evitando que sejam interpretadas como
decisões já aprovadas.

A hierarquia de papéis e a existência do fluxo de verificação e
aprovação para recursos configurados já integram a baseline desta
versão. Os pontos remanescentes da seção 19 deverão ser definidos antes
da elaboração dos casos de uso, critérios de aceitação e especificação
técnica.
