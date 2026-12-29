from app.modules.administration.models import AuditLog


def audit(db, action: str, target_type: str, target_id: str = "authentication",
          actor_id=None, outcome: str = "success"):
    # Deliberately excludes body, passwords, tokens, cookies and request headers.
    db.add(AuditLog(actor_id=actor_id, action=action, target_type=target_type,
                    target_id=str(target_id), result=outcome))
