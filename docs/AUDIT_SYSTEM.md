# Auditoria histórica

Alterações ORM de usuários, papéis, permissões e associações são registradas
automaticamente na mesma transação da alteração. Um rollback desfaz também o
histórico. A transação da requisição é confirmada antes da resposta; uma falha
na confirmação não retorna sucesso. Escritas SQL diretas e operações de
atualização em massa não passam pelos eventos ORM e, portanto, não são auditadas.

Cada registro possui uma linha central em `entity_aud`, uma implementação
concreta de `EntityBase`, e uma linha na tabela específica: `user_aud`,
`role_aud`, `permission_aud`, `user_roles_aud` ou `role_permissions_aud`.
`revision_id` na linha central corresponde ao UUID `version_id` da linha
específica. Esse UUID é diferente do `version_id` inteiro usado para controle
de concorrência da entidade original.

O evento central identifica o tipo, a operação e, quando há usuário autenticado,
o responsável. Operações do sistema, bootstrap e autenticação podem não ter
responsável identificado. Criação, atualização, exclusão lógica, restauração e
exclusão permanente são registradas; associações registram adição e remoção.
O histórico sobrevive à exclusão permanente da entidade original.

Novos registros de usuário não armazenam senhas ou hashes. Registros históricos
criados por versões anteriores podem ainda conter o valor anteriormente gravado.
Os endpoints históricos nunca retornam o campo de senha.

## Consultas HTTP

Os endpoints existentes `/audit` continuam retornando os metadados do estado
atual. Os seguintes endpoints adicionais retornam histórico e exigem
administrador:

- `GET /api/v1/user/audit/{user_id}/history`
- `GET /api/v1/user/audit/{user_id}/roles/history`
- `GET /api/v1/role/audit/{role_id}/history`
- `GET /api/v1/role/audit/{role_id}/permissions/history`
- `GET /api/v1/permission/audit/{permission_id}/history`

Substitua `v1` pela versão configurada. As respostas são paginadas com `page` e
`limit`, ordenadas por data de registro decrescente. Uma entidade sem histórico
retorna uma lista vazia. Os registros antigos migrados têm operação `snapshot`
e não identificam o responsável pela operação histórica.

## Migrações e limites

Execute `alembic upgrade head` antes de iniciar uma versão atualizada da
aplicação. A migração conserva os registros históricos existentes e cria suas
respectivas linhas centrais. O downgrade é recusado se houver registros cujo
objeto original foi excluído permanentemente, pois a estrutura anterior exigia
essas referências. A migração também é recusada se os registros anteriores
contiverem identificadores ou UUIDs de versão duplicados entre as tabelas.

A auditoria não é protegida contra alteração direta no banco nem constitui, por
si só, uma garantia de conformidade regulatória. Antes de produção, defina
controles de acesso, retenção, backup e proteção contra adulteração.
