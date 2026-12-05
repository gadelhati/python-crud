# Sistema de Auditoria - Documentação

## Visão Geral

O sistema de auditoria implementa o rastreamento completo de mudanças em entidades principais (`User`, `Role`, `Permission`) e suas relações many-to-many (`user_roles`, `role_permissions`).

Cada mudança é registrada em uma tabela de auditoria correspondente com um UUID único (`version_id`) para identificar a versão específica da mudança.

## Tabelas de Auditoria

### Tabelas de Entidades

1. **user_aud** - Rastreia mudanças em usuários
   - Referencia: `users.id`
   - Captura: todos os campos do usuário + metadados de auditoria

2. **role_aud** - Rastreia mudanças em papéis
   - Referencia: `roles.id`
   - Captura: todos os campos do papel + metadados de auditoria

3. **permission_aud** - Rastreia mudanças em permissões
   - Referencia: `permissions.id`
   - Captura: todos os campos da permissão + metadados de auditoria

### Tabelas de Relações Many-to-Many

4. **user_roles_aud** - Rastreia associações usuário-papel
   - Referencia: `users.id`, `roles.id`
   - Captura: timestamp de criação

5. **role_permissions_aud** - Rastreia associações papel-permissão
   - Referencia: `roles.id`, `permissions.id`
   - Captura: timestamp de criação

## Campos Comuns de Auditoria

Cada registro de auditoria possui:

- `id` (UUID): Identificador único do registro de auditoria
- `version_id` (UUID): Identificador único da versão (mudança)
- `record_timestamp` (DateTime): Timestamp da criação do registro
- `{entity}_id`: Referência à entidade original

## Uso do AuditService

### Importação

```python
from app.services.audit_service import AuditService
from sqlalchemy.orm import Session
from app.models import User, Role, Permission
```

### Auditoria de Entidades

```python
# Auditoria de um usuário
user = User(username="john", email="john@example.com", password="...")
db.add(user)
db.flush()
AuditService.audit_user(db, user)
db.commit()

# Auditoria de um papel
role = Role(name="admin", description="Administrator")
db.add(role)
db.flush()
AuditService.audit_role(db, role)
db.commit()

# Auditoria de uma permissão
permission = Permission(name="read_users", action=EnumPermissionAction.READ_USER)
db.add(permission)
db.flush()
AuditService.audit_permission(db, permission)
db.commit()
```

### Auditoria de Relações Many-to-Many

```python
# Auditoria de atribuição usuário-papel
AuditService.audit_user_role_assignment(db, user.id, role.id)
db.commit()

# Auditoria de atribuição papel-permissão
AuditService.audit_role_permission_assignment(db, role.id, permission.id)
db.commit()
```

## Fluxo de Exemplo Completo

```python
from sqlalchemy.orm import Session
from app.services.audit_service import AuditService
from app.models import User, Role, Permission
from app.enum.permission_action import EnumPermissionAction

def setup_user_with_audit(db: Session, username: str, role_name: str):
    # 1. Criar usuário
    user = User(
        username=username,
        email=f"{username}@example.com",
        password="hashed_password"
    )
    db.add(user)
    db.flush()
    
    # 2. Auditoria do usuário criado
    AuditService.audit_user(db, user)
    
    # 3. Criar papel
    role = Role(
        name=role_name,
        description=f"{role_name} role",
        is_system=False
    )
    db.add(role)
    db.flush()
    
    # 4. Auditoria do papel criado
    AuditService.audit_role(db, role)
    
    # 5. Criar e auditar permissão
    permission = Permission(
        name=f"{role_name}:read",
        action=EnumPermissionAction.READ_USER
    )
    db.add(permission)
    db.flush()
    AuditService.audit_permission(db, permission)
    
    # 6. Atribuir papel ao usuário
    user.roles.append(role)
    db.flush()
    AuditService.audit_user_role_assignment(db, user.id, role.id)
    
    # 7. Atribuir permissão ao papel
    role.permissions.append(permission)
    db.flush()
    AuditService.audit_role_permission_assignment(db, role.id, permission.id)
    
    db.commit()
    return user
```

## Consultando Auditoria

```python
from sqlalchemy.orm import Session
from app.models import UserAudit, RoleAudit, PermissionAudit

# Obter todo o histórico de um usuário
user_audit_records = db.query(UserAudit).filter(
    UserAudit.user_id == user_id
).order_by(UserAudit.record_timestamp).all()

# Obter um registro específico por version_id
specific_version = db.query(UserAudit).filter(
    UserAudit.version_id == version_id
).first()

# Obter histórico de um papel
role_history = db.query(RoleAudit).filter(
    RoleAudit.role_id == role_id
).all()

# Obter histórico de atribuições usuário-papel
user_role_history = db.query(UserRolesAudit).filter(
    UserRolesAudit.user_id == user_id
).all()
```

## Estrutura de Dados de Auditoria

### Exemplo de Registro UserAudit

```json
{
  "id": "550e8400-e29b-41d4-a716-446655440000",
  "version_id": "6ba7b810-9dad-11d1-80b4-00c04fd430c8",
  "user_id": "550e8400-e29b-41d4-a716-446655440001",
  "username": "john",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": true,
  "created_at": "2026-01-15T10:30:00+00:00",
  "updated_at": "2026-01-15T10:30:00+00:00",
  "version": 1,
  "record_timestamp": "2026-01-15T10:30:00+00:00"
}
```

## Benefícios

1. **Rastreabilidade Completa**: Todo o histórico de mudanças fica registrado
2. **Versionamento**: Cada mudança tem um UUID único (`version_id`)
3. **Conformidade**: Atende requisitos de auditoria e compliance
4. **Recuperação**: Possibilita reverter para versões anteriores
5. **Análise**: Facilita análise de mudanças ao longo do tempo

## Próximas Melhorias

- Implementar triggers de banco de dados para auditoria automática
- Adicionar campos de usuário que fez a mudança
- Criar endpoints de API para consultar histórico
- Implementar compressão e arquivamento de registros antigos
- Adicionar encriptação para dados sensíveis (senhas)
