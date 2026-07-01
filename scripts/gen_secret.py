"""生成 JWT / admin secret。"""
import secrets
print(secrets.token_urlsafe(48))
