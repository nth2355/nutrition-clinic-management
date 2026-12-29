from pydantic import BaseModel, ConfigDict, Field, SecretStr, field_validator


class StrictBody(BaseModel):
    model_config = ConfigDict(extra="forbid")


class LoginBody(StrictBody):
    login_name: str = Field(min_length=1, max_length=100)
    password: SecretStr

    @field_validator("password")
    @classmethod
    def bound_password(cls, value):
        if len(value.get_secret_value()) > 128:
            raise ValueError("Password exceeds maximum length")
        return value


class PasswordBody(StrictBody):
    current_password: SecretStr
    new_password: SecretStr

    @field_validator("current_password", "new_password")
    @classmethod
    def bound_password(cls, value):
        if len(value.get_secret_value()) > 128:
            raise ValueError("Password exceeds maximum length")
        return value
