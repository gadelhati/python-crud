# 🚀 Guia de Setup do Sistema de Auditoria

> Guia histórico: chamadas manuais ao `AuditService` podem duplicar os registros automáticos atuais. Consulte [a documentação atual](docs/AUDIT_SYSTEM.md).

## Quickstart

### 1. Aplicar as Migrations (já feito em desenvolvimento)
```bash
python -m alembic upgrade head
```

### 2. Usar em um Repositório
```python
from app.models import User
from app.services.audit_service import AuditService

# Criar usuário e auditar
user = User(username="john", email="john@example.com", password="...")
db.add(user)
db.flush()
AuditService.audit_user(db, user)
db.commit()
```

### 3. Consultar Histórico
```python
from app.models import UserAudit

# Obter todo o histórico
records = db.query(UserAudit).filter(UserAudit.user_id == user_id).all()

# Obter versão específica
version = db.query(UserAudit).filter(UserAudit.version_id == version_id).first()

# Listar por timestamp
history = (
    db.query(UserAudit)
    .filter(UserAudit.user_id == user_id)
    .order_by(UserAudit.record_timestamp.desc())
    .all()
)
```

## Integração em Repositórios Existentes

### Opção 1: Usar o Mixin (Recomendado)
```python
from app.repositories.audit_mixin import AuditRepositoryMixin
from app.models import User


class UserRepository(AuditRepositoryMixin):
    @staticmethod
    def create_user(db, username, email, password):
        user = User(username=username, email=email, password=password)
        # Usar método do mixin para criar com auditoria
        return AuditRepositoryMixin.create_user_with_audit(db, user)
```

### Opção 2: Chamar o Serviço Diretamente
```python
from app.services.audit_service import AuditService

user = User(...)
db.add(user)
db.flush()
AuditService.audit_user(db, user)
db.commit()
```

## Estrutura de Dados

### Registro UserAudit
```json
{
  "id": "UUID",                      // ID único do registro de auditoria
  "version_id": "UUID",              // Identificador da versão (mudança)
  "user_id": "UUID",                 // Referência ao usuário original
  "username": "john",
  "email": "john@example.com",
  "first_name": "John",
  "last_name": "Doe",
  "is_active": true,
  "is_verified": true,
  "created_at": "2026-01-15T...",
  "updated_at": "2026-01-15T...",
  "created_by": "UUID",              // Usuário que criou
  "updated_by": "UUID",              // Usuário que atualizou
  "version": 1,                       // Versão otimista do lock
  "record_timestamp": "2026-01-15T..." // Quando foi auditado
}
```

## Queries Úteis

### Histórico Completo de um Usuário
```python
history = (
    db.query(UserAudit)
    .filter(UserAudit.user_id == user_id)
    .order_by(UserAudit.record_timestamp.asc())
    .all()
)
```

### Mudanças Recentes
```python
recent = db.query(UserAudit).order_by(UserAudit.record_timestamp.desc()).limit(100).all()
```

### Comparar Duas Versões
```python
v1 = db.query(UserAudit).filter(UserAudit.version_id == version_id_1).first()
v2 = db.query(UserAudit).filter(UserAudit.version_id == version_id_2).first()

# Campos que mudaram
changes = {
    k: (getattr(v1, k), getattr(v2, k)) for k in vars(v1) if getattr(v1, k) != getattr(v2, k)
}
```

### Auditoria de Usuários Específicos
```python
admin_changes = (
    db.query(UserAudit)
    .filter(UserAudit.username == "admin")
    .order_by(UserAudit.record_timestamp.desc())
    .all()
)
```

### Mudanças por Data
```python
from datetime import datetime, timedelta

yesterday = datetime.now() - timedelta(days=1)
changes = db.query(UserAudit).filter(UserAudit.record_timestamp >= yesterday).all()
```

## Testes

Executar os testes de auditoria:
```bash
python -m pytest tests/test_audit_service.py -v
```

Executar toda a suite:
```bash
python -m pytest -v
```

## Troubleshooting

### "no such table: user_aud"
**Solução**: Executar `python -m alembic upgrade head`

### "AttributeError: 'UserAudit' has no attribute 'version_id'"
**Solução**: Certifique-se de que a migration foi aplicada corretamente

### Auditoria não está sendo criada
**Verificação**:
1. Verificar se `AuditService.audit_*` está sendo chamado
2. Verificar se `db.commit()` está sendo executado
3. Verificar os logs para erros

## Performance

### Índices Criados
- `ix_user_aud_user_id` - queries por usuário original
- `ix_role_aud_role_id` - queries por papel original
- `ix_permission_aud_permission_id` - queries por permissão original
- `ix_user_roles_aud_user_id` - queries por usuário em associações
- `ix_user_roles_aud_role_id` - queries por papel em associações
- `ix_role_permissions_aud_role_id` - queries por papel em associações
- `ix_role_permissions_aud_permission_id` - queries por permissão em associações

### Dicas de Performance
1. Usar índices ao consultar histórico
2. Paginar resultados em listas grandes
3. Arquivar registros antigos periodicamente
4. Comprimir dados históricos

## Segurança

⚠️ **IMPORTANTE**: Senhas são capturadas em texto simples no audit!

Para melhorar:
1. Encriptar o campo `password` em audit
2. Usar coluna separada para hash de mudanças
3. Implementar revisão de mudanças sensíveis

## Documentação Adicional

- [docs/AUDIT_SYSTEM.md](docs/AUDIT_SYSTEM.md) - Documentação completa
- [AUDIT_IMPLEMENTATION_SUMMARY.md](AUDIT_IMPLEMENTATION_SUMMARY.md) - Sumário técnico
- [AUDIT_FINAL_REPORT.md](AUDIT_FINAL_REPORT.md) - Relatório final
- [app/repositories/user_audit_example.py](app/repositories/user_audit_example.py) - Exemplo prático

## Suporte

Para dúvidas ou problemas:
1. Consultar a documentação em `docs/AUDIT_SYSTEM.md`
2. Revisar exemplos em `app/repositories/user_audit_example.py`
3. Executar testes: `python -m pytest tests/test_audit_service.py -v`
