import hmac
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.settings import SETTINGS

security = (
    HTTPBearer()
)  # объект проверки да чтобы при заходе в документацию была красивая кнопка, но в отличии от Oath2 у него просто Value без user password


async def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    token = (
        credentials.credentials
    )  # это мы берем из объекта который возвращает сам токен, можно еще через shema взять его тип
    expected_token = SETTINGS.SECRET_KEY.get_secret_value()
    token_bytes = (
        token if isinstance(token, bytes) else token.encode("utf-8")
    )  # если вместо байтов текст, то превращаем в байты
    expected_bytes = (
        expected_token
        if isinstance(expected_token, bytes)
        else expected_token.encode("utf-8")
    )
    is_valid = hmac.compare_digest(token_bytes, expected_bytes)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return token
