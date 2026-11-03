from __future__ import annotations

import os
from abc import ABC, abstractmethod
from enum import StrEnum


# #
# environment

class Env(StrEnum):
    DEVELOP = "develop"
    PRODUCTION = "production"


class AppConfig(ABC):
    @property
    @abstractmethod
    def APPLICATION_ENVIRONMENT(self) -> Env: ...


class DefaultAppConfig(AppConfig):
    @property
    def APPLICATION_ENVIRONMENT(self) -> Env:
        raw = os.environ.get("APP_ENV", Env.DEVELOP.value)
        return Env(raw)


def get_app_config() -> AppConfig:
    config = DefaultAppConfig()
    return config

def get_app_environment() -> Env:
    return get_app_config().APPLICATION_ENVIRONMENT

def is_develop() -> bool:
    return (
        get_app_environment() == Env.DEVELOP
    )


# #
# worker

class WorkerConfig(ABC):
    @property
    @abstractmethod
    def CONCURRENCY(self) -> int: ...


class DevelopWorkerConfig(WorkerConfig):
    @property
    def CONCURRENCY(self) -> int:
        return int(os.environ["DEVELOP_WORKER_CONCURRENCY"])


class ProductionWorkerConfig(WorkerConfig):
    @property
    def CONCURRENCY(self) -> int:
        return int(os.environ["PRODUCTION_WORKER_CONCURRENCY"])


def get_worker_config() -> WorkerConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopWorkerConfig()
    elif env == Env.PRODUCTION:
        config = ProductionWorkerConfig()
    else:
        raise NotImplementedError(f"worker config not implemented for env={env}")
    return config


# #
# server

class ServerConfig(ABC):
    @property
    @abstractmethod
    def HOST(self) -> str: ...

    @property
    @abstractmethod
    def PORT(self) -> int: ...

    @property
    @abstractmethod
    def CORS_ORIGINS(self) -> list[str]: ...


class DevelopServerConfig(ServerConfig):
    @property
    def HOST(self) -> str:
        return os.environ["DEVELOP_API_HOST"]

    @property
    def PORT(self) -> int:
        return int(os.environ["DEVELOP_API_CONTAINER_PORT"])

    @property
    def CORS_ORIGINS(self) -> list[str]:
        port = os.environ["DEVELOP_WUI_PORT"]
        return [
            f"http://127.0.0.1:{port}",
            f"http://localhost:{port}",
        ]


class ProductionServerConfig(ServerConfig):
    @property
    def HOST(self) -> str:
        return os.environ["PRODUCTION_API_HOST"]

    @property
    def PORT(self) -> int:
        return int(os.environ["PRODUCTION_API_CONTAINER_PORT"])

    @property
    def CORS_ORIGINS(self) -> list[str]:
        port = os.environ["PRODUCTION_WUI_PORT"]
        return [
            f"http://127.0.0.1:{port}",
            f"http://localhost:{port}",
        ]


def get_server_config() -> ServerConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopServerConfig()
    elif env == Env.PRODUCTION:
        config = ProductionServerConfig()
    else:
        raise NotImplementedError(f"server config not implemented for env={env}")
    return config


# #
# postgres

class PostgresConfig(ABC):
    @property
    @abstractmethod
    def POSTGRES_HOST(self) -> str: ...

    @property
    @abstractmethod
    def POSTGRES_PORT(self) -> int: ...

    @property
    @abstractmethod
    def POSTGRES_USER(self) -> str: ...

    @property
    @abstractmethod
    def POSTGRES_PASSWORD(self) -> str: ...

    @property
    @abstractmethod
    def POSTGRES_DB(self) -> str: ...

    @property
    @abstractmethod
    def POSTGRES_APP_USER(self) -> str: ...

    @property
    @abstractmethod
    def POSTGRES_APP_PASSWORD(self) -> str: ...

    def async_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://"
            f"{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
            f"/{self.POSTGRES_DB}"
        )

    def database_url(self) -> str:
        return (
            f"postgresql://"
            f"{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
            f"/{self.POSTGRES_DB}"
        )

    def async_app_database_url(self) -> str:
        return (
            f"postgresql+asyncpg://"
            f"{self.POSTGRES_APP_USER}:{self.POSTGRES_APP_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
            f"/{self.POSTGRES_DB}"
        )

    def app_database_url(self) -> str:
        return (
            f"postgresql://"
            f"{self.POSTGRES_APP_USER}:{self.POSTGRES_APP_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}"
            f"/{self.POSTGRES_DB}"
        )


class DevelopPostgresConfig(PostgresConfig):
    @property
    def POSTGRES_HOST(self) -> str:
        return os.environ["DEVELOP_POSTGRES_HOST"]

    @property
    def POSTGRES_PORT(self) -> int:
        return int(os.environ["DEVELOP_POSTGRES_CONTAINER_PORT"])

    @property
    def POSTGRES_USER(self) -> str:
        return os.environ["DEVELOP_POSTGRES_USER"]

    @property
    def POSTGRES_PASSWORD(self) -> str:
        return os.environ["DEVELOP_POSTGRES_PASSWORD"]

    @property
    def POSTGRES_DB(self) -> str:
        return os.environ["DEVELOP_POSTGRES_DB"]

    @property
    def POSTGRES_APP_USER(self) -> str:
        return os.environ["DEVELOP_POSTGRES_APP_USER"]

    @property
    def POSTGRES_APP_PASSWORD(self) -> str:
        return os.environ["DEVELOP_POSTGRES_APP_PASSWORD"]


class ProductionPostgresConfig(PostgresConfig):
    @property
    def POSTGRES_HOST(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_HOST"]

    @property
    def POSTGRES_PORT(self) -> int:
        return int(os.environ["PRODUCTION_POSTGRES_CONTAINER_PORT"])

    @property
    def POSTGRES_USER(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_USER"]

    @property
    def POSTGRES_PASSWORD(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_PASSWORD"]

    @property
    def POSTGRES_DB(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_DB"]

    @property
    def POSTGRES_APP_USER(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_APP_USER"]

    @property
    def POSTGRES_APP_PASSWORD(self) -> str:
        return os.environ["PRODUCTION_POSTGRES_APP_PASSWORD"]


def get_postgres_config() -> PostgresConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopPostgresConfig()
    elif env == Env.PRODUCTION:
        config = ProductionPostgresConfig()
    else:
        raise NotImplementedError(f"postgres config not implemented for env={env}")
    return config


# #
# test postgres

class TestPostgresConfig(PostgresConfig):
    @property
    def POSTGRES_HOST(self) -> str:
        return os.environ["TEST_POSTGRES_HOST"]

    @property
    def POSTGRES_PORT(self) -> int:
        return int(os.environ["TEST_POSTGRES_CONTAINER_PORT"])

    @property
    def POSTGRES_USER(self) -> str:
        return os.environ["TEST_POSTGRES_USER"]

    @property
    def POSTGRES_PASSWORD(self) -> str:
        return os.environ["TEST_POSTGRES_PASSWORD"]

    @property
    def POSTGRES_DB(self) -> str:
        return os.environ["TEST_POSTGRES_DB"]

    @property
    def POSTGRES_APP_USER(self) -> str:
        return os.environ["TEST_POSTGRES_APP_USER"]

    @property
    def POSTGRES_APP_PASSWORD(self) -> str:
        return os.environ["TEST_POSTGRES_APP_PASSWORD"]


def get_test_postgres_config() -> PostgresConfig:
    config = TestPostgresConfig()
    return config


# #
# session

class SessionConfig(ABC):
    @property
    @abstractmethod
    def SESSION_TTL_DAYS(self) -> int: ...


class DevelopSessionConfig(SessionConfig):
    @property
    def SESSION_TTL_DAYS(self) -> int:
        return int(os.environ["DEVELOP_SESSION_TTL_DAYS"])


class ProductionSessionConfig(SessionConfig):
    @property
    def SESSION_TTL_DAYS(self) -> int:
        return int(os.environ["PRODUCTION_SESSION_TTL_DAYS"])


def get_session_config() -> SessionConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopSessionConfig()
    elif env == Env.PRODUCTION:
        config = ProductionSessionConfig()
    else:
        raise NotImplementedError(f"session config not implemented for env={env}")
    return config


# #
# encryption

class EncryptionConfig(ABC):
    @property
    @abstractmethod
    def ENCRYPTION_KEY(self) -> str: ...


class DevelopEncryptionConfig(EncryptionConfig):
    @property
    def ENCRYPTION_KEY(self) -> str:
        return os.environ.get("DEVELOP_ENCRYPTION_KEY", "")


class ProductionEncryptionConfig(EncryptionConfig):
    @property
    def ENCRYPTION_KEY(self) -> str:
        return os.environ.get("PRODUCTION_ENCRYPTION_KEY", "")


def get_encryption_config() -> EncryptionConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopEncryptionConfig()
    elif env == Env.PRODUCTION:
        config = ProductionEncryptionConfig()
    else:
        raise NotImplementedError(f"encryption config not implemented for env={env}")
    return config


# #
# agent

class AgentConfig(ABC):
    @property
    @abstractmethod
    def AGENT_URL(self) -> str: ...

    @property
    @abstractmethod
    def AGENT_TOKEN(self) -> str: ...


class DevelopAgentConfig(AgentConfig):
    @property
    def AGENT_URL(self) -> str:
        return os.environ["DEVELOP_AGENT_URL"]

    @property
    def AGENT_TOKEN(self) -> str:
        return os.environ["DEVELOP_AGENT_TOKEN"]


class ProductionAgentConfig(AgentConfig):
    @property
    def AGENT_URL(self) -> str:
        return os.environ["PRODUCTION_AGENT_URL"]

    @property
    def AGENT_TOKEN(self) -> str:
        return os.environ["PRODUCTION_AGENT_TOKEN"]


def get_agent_config() -> AgentConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopAgentConfig()
    elif env == Env.PRODUCTION:
        config = ProductionAgentConfig()
    else:
        raise NotImplementedError(f"agent config not implemented for env={env}")
    return config


# #
# model

class ModelConfig(ABC):
    @property
    @abstractmethod
    def CODEX_BIN(self) -> str: ...

    @property
    @abstractmethod
    def CODEX_MODEL(self) -> str: ...

    @property
    @abstractmethod
    def CLAUDE_CODE_OAUTH_TOKEN(self) -> str: ...


class DevelopModelConfig(ModelConfig):
    @property
    def CODEX_BIN(self) -> str:
        return os.environ["DEVELOP_CODEX_BIN"]

    @property
    def CODEX_MODEL(self) -> str:
        return os.environ["DEVELOP_CODEX_MODEL"]

    @property
    def CLAUDE_CODE_OAUTH_TOKEN(self) -> str:
        return os.environ.get("DEVELOP_CLAUDE_CODE_OAUTH_TOKEN", "")


class ProductionModelConfig(ModelConfig):
    @property
    def CODEX_BIN(self) -> str:
        return os.environ["PRODUCTION_CODEX_BIN"]

    @property
    def CODEX_MODEL(self) -> str:
        return os.environ["PRODUCTION_CODEX_MODEL"]

    @property
    def CLAUDE_CODE_OAUTH_TOKEN(self) -> str:
        return os.environ.get("PRODUCTION_CLAUDE_CODE_OAUTH_TOKEN", "")


def get_model_config() -> ModelConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopModelConfig()
    elif env == Env.PRODUCTION:
        config = ProductionModelConfig()
    else:
        raise NotImplementedError(f"model config not implemented for env={env}")
    return config


# #
# reaction

class ReactionConfig(ABC):
    @property
    @abstractmethod
    def MAX_ATTEMPTS(self) -> int: ...

    @property
    @abstractmethod
    def BACKOFF_BASE_SEC(self) -> int: ...

    @property
    @abstractmethod
    def BACKOFF_CAP_SEC(self) -> int: ...

    @property
    @abstractmethod
    def LEASE_SEC(self) -> int: ...

    @property
    @abstractmethod
    def SWEEP_INTERVAL_SEC(self) -> int: ...

    @property
    @abstractmethod
    def SWEEP_LIMIT(self) -> int: ...


class DefaultReactionConfig(ReactionConfig):
    @property
    def MAX_ATTEMPTS(self) -> int:
        return int(os.environ.get("REACTION_MAX_ATTEMPTS", "5"))

    @property
    def BACKOFF_BASE_SEC(self) -> int:
        return int(os.environ.get("REACTION_BACKOFF_BASE_SEC", "10"))

    @property
    def BACKOFF_CAP_SEC(self) -> int:
        return int(os.environ.get("REACTION_BACKOFF_CAP_SEC", "3600"))

    @property
    def LEASE_SEC(self) -> int:
        return int(os.environ.get("REACTION_LEASE_SEC", "3600"))

    @property
    def SWEEP_INTERVAL_SEC(self) -> int:
        return int(os.environ.get("REACTION_SWEEP_INTERVAL_SEC", "5"))

    @property
    def SWEEP_LIMIT(self) -> int:
        return int(os.environ.get("REACTION_SWEEP_LIMIT", "100"))


def get_reaction_config() -> ReactionConfig:
    config = DefaultReactionConfig()
    return config


# #
# research

class ResearchConfig(ABC):
    @property
    @abstractmethod
    def API_URL(self) -> str: ...

    @property
    @abstractmethod
    def DATA_PATH(self) -> str: ...


class DevelopResearchConfig(ResearchConfig):
    @property
    def API_URL(self) -> str:
        return os.environ.get("DEVELOP_API_URL") or f"http://api:{os.environ['DEVELOP_API_CONTAINER_PORT']}"

    @property
    def DATA_PATH(self) -> str:
        return "/data"


class ProductionResearchConfig(ResearchConfig):
    @property
    def API_URL(self) -> str:
        return os.environ.get("PRODUCTION_API_URL") or f"http://api:{os.environ['PRODUCTION_API_CONTAINER_PORT']}"

    @property
    def DATA_PATH(self) -> str:
        return "/data"


def get_research_config() -> ResearchConfig:
    env = get_app_config().APPLICATION_ENVIRONMENT
    if env == Env.DEVELOP:
        config = DevelopResearchConfig()
    elif env == Env.PRODUCTION:
        config = ProductionResearchConfig()
    else:
        raise NotImplementedError(f"research config not implemented for env={env}")
    return config
