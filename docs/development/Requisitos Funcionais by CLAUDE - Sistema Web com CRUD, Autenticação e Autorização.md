# Requisitos Funcionais — Sistema Web com CRUD, Autenticação e Autorização

Versão 1.0 · 10 de dezembro de 2026 · Status: consolidado para validação

## 1. Visão geral

Este documento reúne os requisitos funcionais de um sistema web que realiza CRUD da entidade de negócio **item**, com autenticação de usuários e autorização baseada em perfis (RBAC) hierárquicos e permissões granulares. Os itens passam por um fluxo de criação, verificação e aprovação.

**Convenções**

- Os requisitos são identificados por prefixo do módulo: AUT (autenticação), AUZ (autorização), USR (usuários), ITM (itens) e AUD (auditoria).
- Requisitos marcados com *(Opcional)* não fazem parte do escopo obrigatório e podem ser incluídos em uma fase posterior.
- Permissões seguem o formato `ação:recurso` (ex.: `create:user`).

## 2. Perfis (roles)

Os perfis formam uma hierarquia, na qual cada perfil herda todas as permissões dos perfis inferiores:

`viewer` < `operator` < `verifier` < `reviewer` < `admin`

| Perfil | Responsabilidade |
| --- | --- |
| viewer | Consulta de dados. |
| operator | Cria e edita itens e os submete para verificação. |
| verifier | Verifica (ou rejeita) itens submetidos. |
| reviewer | Aprova (ou rejeita) itens verificados. |
| admin | Administra usuários, perfis, permissões e exclui itens. |

## 3. Permissões

| Recurso | Permissões |
| --- | --- |
| Usuário | `create:user`, `read:user`, `update:user`, `delete:user` |
| Perfil | `create:role`, `read:role`, `update:role`, `delete:role` |
| Permissão | `create:permission`, `read:permission`, `update:permission`, `delete:permission` |
| Item | `create:item`, `read:item`, `update:item`, `verify:item`, `approve:item`, `delete:item` |

A ação `execute` foi descartada do modelo.

### 3.1 Matriz perfil × permissão

Considerando a herança, a tabela mostra a permissão a partir do perfil que a recebe.

| Permissão | viewer | operator | verifier | reviewer | admin |
| --- | :-: | :-: | :-: | :-: | :-: |
| `read:item` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `read:user`, `read:role` | ✓ | ✓ | ✓ | ✓ | ✓ |
| `create:item` |  | ✓ | ✓ | ✓ | ✓ |
| `update:item` |  | ✓ | ✓ | ✓ | ✓ |
| `verify:item` |  |  | ✓ | ✓ | ✓ |
| `approve:item` |  |  |  | ✓ | ✓ |
| `read:permission` |  |  |  | ✓ | ✓ |
| `delete:item` |  |  |  |  | ✓ |
| `create/update/delete:user` |  |  |  |  | ✓ |
| `create/update/delete:role` |  |  |  |  | ✓ |
| `create/update/delete:permission` |  |  |  |  | ✓ |

## 4. Autenticação

| ID | Requisito |
| --- | --- |
| RF-AUT01 | O sistema deve permitir login com identificador (e-mail ou nome de usuário) e senha. |
| RF-AUT02 | O sistema deve emitir token de sessão (JWT ou cookie de sessão) após login válido. |
| RF-AUT03 | O sistema deve permitir logout, invalidando a sessão/token. |
| RF-AUT04 | O sistema deve renovar a sessão por refresh token ou mecanismo equivalente. |
| RF-AUT05 | O sistema deve armazenar senhas apenas com hash seguro (bcrypt ou argon2). |
| RF-AUT06 | O sistema deve bloquear temporariamente a conta após N tentativas de login falhas. |
| RF-AUT07 | O usuário deve poder alterar a própria senha, informando a senha atual. |
| RF-AUT08 | O sistema deve permitir a recuperação/redefinição de senha (por e-mail ou por um administrador). |
| RF-AUT09 | *(Opcional)* O sistema deve oferecer autenticação em dois fatores (2FA). |
| RF-AUT10 | *(Opcional)* O sistema deve integrar-se com LDAP/AD ou SSO. |

## 5. Autorização

| ID | Requisito |
| --- | --- |
| RF-AUZ01 | O sistema deve controlar o acesso por perfis, seguindo a hierarquia da seção 2, com herança de permissões. |
| RF-AUZ02 | Cada permissão deve seguir o formato `ação:recurso`. |
| RF-AUZ03 | Cada endpoint/ação deve declarar a permissão exigida. |
| RF-AUZ04 | O sistema deve responder 401 a requisições não autenticadas e 403 a requisições sem a permissão necessária. |
| RF-AUZ05 | Um usuário deve poder ter um ou mais perfis. |
| RF-AUZ06 | O admin deve poder criar, consultar, alterar e excluir perfis e permissões, e associar permissões a perfis. |
| RF-AUZ07 | A atribuição de perfis a um usuário só pode ser feita por quem possui `update:user`. |
| RF-AUZ08 | Um usuário não deve poder atribuir a outro um perfil superior ao seu próprio (evita escalada de privilégio). |
| RF-AUZ09 | O sistema deve impedir a exclusão ou o rebaixamento do último admin ativo. |
| RF-AUZ10 | A interface deve ocultar ou desabilitar as ações para as quais o usuário não tem permissão. |

Não há restrição por propriedade do registro: qualquer operator pode editar qualquer item.

## 6. Gestão de usuários

| ID | Requisito |
| --- | --- |
| RF-USR01 | O sistema deve permitir cadastrar usuário (nome, identificador, e-mail, senha inicial e perfis). |
| RF-USR02 | O sistema deve listar usuários com paginação, ordenação e filtros. |
| RF-USR03 | O sistema deve permitir editar os dados e os perfis do usuário. |
| RF-USR04 | O sistema deve permitir ativar e desativar um usuário sem excluí-lo. |
| RF-USR05 | O sistema deve permitir excluir usuário por exclusão lógica (soft delete), com possibilidade de restauração. |
| RF-USR06 | O usuário deve poder visualizar e editar os próprios dados (a confirmar, ver seção 10). |

## 7. Item: CRUD e fluxo de aprovação

### 7.1 Status e transições

| Status | Descrição |
| --- | --- |
| Rascunho | Item recém-criado ou que voltou ao início após edição. |
| Em verificação | Item submetido pelo operator, aguardando o verifier. |
| Verificado | Item conferido pelo verifier, aguardando o reviewer. |
| Rejeitado | Item recusado pelo verifier ou pelo reviewer, com justificativa. |
| Aprovado | Item aprovado pelo reviewer. Estado final. |

| Transição | Quem executa | Permissão |
| --- | --- | --- |
| (novo) → Rascunho | operator ou superior | `create:item` |
| Rascunho / Rejeitado → Em verificação | operator ou superior | `update:item` |
| Em verificação → Verificado | verifier ou superior | `verify:item` |
| Em verificação → Rejeitado | verifier ou superior | `verify:item` |
| Verificado → Aprovado | reviewer ou superior | `approve:item` |
| Verificado → Rejeitado | reviewer ou superior | `approve:item` |
| Verificado → Rascunho (por edição) | operator ou superior | `update:item` |

### 7.2 Requisitos

| ID | Requisito |
| --- | --- |
| RF-ITM01 | O sistema deve permitir criar um item com validação de campos obrigatórios e formatos; o item nasce com status Rascunho. |
| RF-ITM02 | O sistema deve permitir consultar um item por identificador. |
| RF-ITM03 | O sistema deve listar itens com paginação, ordenação, busca textual e filtros, incluindo filtro por status e por autor. |
| RF-ITM04 | Qualquer operator (ou superior) deve poder editar um item em Rascunho ou Rejeitado, sem restrição por autor. |
| RF-ITM05 | O operator deve poder submeter o item para verificação. |
| RF-ITM06 | Quem possui `verify:item` deve poder marcar o item como Verificado ou Rejeitado, com justificativa obrigatória na rejeição. |
| RF-ITM07 | Quem possui `approve:item` deve poder aprovar um item Verificado ou rejeitá-lo, com justificativa obrigatória na rejeição. |
| RF-ITM08 | Item Rejeitado deve voltar ao operator para correção e nova submissão. |
| RF-ITM09 | A edição de um item já Verificado deve reiniciar o fluxo (volta a Rascunho). |
| RF-ITM10 | Item Aprovado não pode ser editado. |
| RF-ITM11 | Somente o admin (`delete:item`) pode excluir itens, com confirmação prévia, inclusive os aprovados. |
| RF-ITM12 | O sistema deve exibir mensagens claras de sucesso e de erro de validação. |
| RF-ITM13 | Quem possui as permissões correspondentes pode criar, verificar e aprovar o próprio item. Não há separação de funções além das permissões (ex.: reviewer e admin podem percorrer todo o fluxo). |
| RF-ITM14 | *(Opcional)* O sistema deve permitir importar e exportar itens (CSV/JSON). |
| RF-ITM15 | *(Opcional)* O sistema deve controlar concorrência na edição, evitando sobrescrita simultânea. |

## 8. Auditoria e registro

| ID | Requisito |
| --- | --- |
| RF-AUD01 | O sistema deve registrar os logins (sucesso e falha), com data, usuário e IP. |
| RF-AUD02 | O sistema deve registrar autoria e data de criação e alteração de cada registro. |
| RF-AUD03 | O sistema deve registrar cada transição de status de item (quem, quando, status anterior e novo, justificativa). |
| RF-AUD04 | O histórico de transições deve ser imutável (somente inserção), sem edição ou exclusão, nem pelo admin. |
| RF-AUD05 | O histórico deve ser consultável por item e filtrável por usuário, período e tipo de transição. |
| RF-AUD06 | O sistema deve registrar operações sensíveis: exclusões, mudanças de perfil, de permissões e de atribuições. |
| RF-AUD07 | O admin deve poder consultar os logs de auditoria. |

Como o fluxo do item não impõe separação de funções (RF-ITM13), o histórico imutável é a principal salvaguarda de rastreabilidade.

## 9. Requisitos não funcionais relacionados

- HTTPS obrigatório.
- Proteção contra CSRF, XSS e SQL injection.
- Tempo de expiração configurável para tokens e sessões.
- Política de complexidade de senha.
- Desempenho adequado nas listagens (paginação no servidor e índices nos filtros).

## 10. Pontos a confirmar

1. **Leitura de usuários, perfis e permissões:** a matriz propõe `read:user` e `read:role` para todos os perfis e `read:permission` a partir de reviewer. Confirmar se faz sentido.
2. **Dados do próprio usuário (RF-USR06):** confirmar se todo usuário autenticado pode ver e editar os próprios dados, independentemente de permissão.
3. **Opcionais:** 2FA, LDAP/AD/SSO, importação/exportação e controle de concorrência permanecem opcionais, a reavaliar em fase posterior.
