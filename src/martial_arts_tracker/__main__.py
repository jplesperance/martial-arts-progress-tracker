"""Local, explicitly configured operator entry point."""

import getpass
import http.client
import os
import re
import ssl
import stat
import sys
import warnings
from pathlib import Path

import uvicorn

from martial_arts_tracker.accounts import Role
from martial_arts_tracker.app import ReadyStatus, create_app
from martial_arts_tracker.config import APPLICATION, AUTHORITY, Config, ConfigError
from martial_arts_tracker.db import (
    AccountIntegrityError,
    ConflictError,
    StorageError,
    initialize,
    migrate,
    restore_recovery,
    serve_lock,
    validate_store,
)
from martial_arts_tracker.diagnostics import Event, emit
from martial_arts_tracker.operator_accounts import admin_account

PORT = 8000


def tls_file(name: str, *, private: bool = False) -> Path:
    try:
        directory = Path(os.environ["R001_TLS_DIR"])
        if not directory.is_absolute() or directory.resolve(strict=True) != directory:
            raise ConfigError("invalid TLS directory")
        info = directory.stat()
        if not stat.S_ISDIR(info.st_mode) or info.st_uid != os.geteuid() or info.st_mode & 0o077:
            raise ConfigError("invalid TLS directory permissions")
        path = directory / name
        info = path.lstat()
        if not stat.S_ISREG(info.st_mode) or info.st_uid != os.geteuid():
            raise ConfigError("invalid TLS material")
        if (private and info.st_mode & 0o077) or info.st_mode & 0o022:
            raise ConfigError("invalid TLS file permissions")
        return path
    except (OSError, KeyError) as exc:
        raise ConfigError("TLS material unavailable") from exc


def check(config: Config) -> int:
    try:
        context = ssl.create_default_context(cafile=str(tls_file("server-ca.crt")))
        context.minimum_version = ssl.TLSVersion.TLSv1_2
        context.load_cert_chain(
            str(tls_file("probe.crt")), str(tls_file("probe.key", private=True))
        )
        connection = http.client.HTTPSConnection("127.0.0.1", PORT, timeout=3, context=context)
        try:
            connection.request("GET", "/api/v1/status", headers={"Host": AUTHORITY})
            response = connection.getresponse()
            if response.status != 200:
                return 1
            data = response.read(1024)
            if len(data) >= 1024:
                return 1
            ready = ReadyStatus.model_validate_json(data)
            return 0 if ready.application == APPLICATION and ready.version == config.version else 1
        finally:
            connection.close()
    except (OSError, ValueError, http.client.HTTPException):
        return 1


def serve(config: Config) -> int:
    validate_store(config)
    root = Path(__file__).resolve().parents[2]
    app = create_app(config, root / "frontend" / "dist")
    server = uvicorn.Server(
        uvicorn.Config(
            app,
            host="0.0.0.0",  # noqa: S104 - private mutually authenticated container listener
            port=PORT,
            workers=1,
            proxy_headers=False,  # noqa: S104 - private container network only
            ssl_certfile=str(tls_file("server.crt")),
            ssl_keyfile=str(tls_file("server.key", private=True)),
            ssl_ca_certs=str(tls_file("client-ca.crt")),
            ssl_cert_reqs=ssl.CERT_REQUIRED,
            limit_concurrency=32,
            timeout_keep_alive=30,
            access_log=False,
            log_config=None,
        )
    )
    emit(Event.START_REQUESTED, operator=True)
    server.run()
    return 0 if server.started else 1


def _prompt() -> str:
    if not sys.stdin.isatty():
        raise ValueError("interactive terminal required")
    with warnings.catch_warnings():
        warnings.simplefilter("error", getpass.GetPassWarning)
        try:
            password = getpass.getpass("New password: ")
            confirmation = getpass.getpass("Confirm password: ")
        except (getpass.GetPassWarning, EOFError, KeyboardInterrupt) as exc:
            raise ValueError("safe terminal input unavailable") from exc
    if password != confirmation:
        raise ValueError("password confirmation differs")
    return password


def _account_command(args: list[str]) -> int:
    if len(args) not in {3, 4}:
        return 2
    action = args[1]
    events = {
        "create": Event.ACCOUNT_CREATED,
        "reset-password": Event.ACCOUNT_RESET,
        "disable": Event.ACCOUNT_DISABLED,
        "enable": Event.ACCOUNT_ENABLED,
        "reconcile": Event.ACCOUNT_RECONCILED,
    }
    if action not in events or len(args) != (4 if action in {"create", "reconcile"} else 3):
        return 2
    if action == "reconcile" and args[3] not in {"active", "disabled"}:
        return 2
    try:
        role = Role(args[2])
        config = Config.from_environment()
        admin_account(
            config,
            action,
            role,
            username=args[3] if action == "create" else None,
            activate=(args[3] == "active") if action == "reconcile" else None,
            prompt=_prompt,
        )
        emit(events[action], operator=True, target_role=role.value)
        return 0
    except ConflictError:
        return 3
    except (ConfigError, ValueError):
        return 2
    except AccountIntegrityError:
        emit(Event.INTEGRITY_FAILED, operator=True)
        # The guard translates this private result to public exit 1 after host logging.
        return 4 if os.environ.get("R002_GUARD_RESULT") == "1" else 1
    except (StorageError, OSError):
        return 1


def main(args: list[str] | None = None) -> int:
    args = sys.argv[1:] if args is None else args
    if args and args[0] == "account":
        return _account_command(args)
    recovery = (
        len(args) == 3
        and args[:2] == ["migrate", "--recover"]
        and bool(re.fullmatch(r"\.pre-migrate-[A-Za-z0-9_]+", args[2]))
    )
    if not recovery and (len(args) != 1 or args[0] not in {"init", "serve", "check", "migrate"}):
        emit(Event.CONFIG_INVALID, operator=True)
        return 2
    operation = args[0]
    try:
        config = Config.from_environment()
        if operation == "serve":
            with serve_lock(config.data_dir):
                return serve(config)
        if operation == "check":
            return check(config)
        if operation == "migrate":
            if recovery:
                restore_recovery(config, args[2])
            else:
                migrate(config)
            emit(Event.MIGRATE_SUCCEEDED, operator=True)
            return 0
        initialize(config)
    except ConfigError:
        emit(Event.CONFIG_INVALID, operator=True)
        return 2
    except ConflictError:
        event = {"migrate": Event.MIGRATE_FAILED, "init": Event.INIT_CONFLICT}.get(
            operation, Event.START_FAILED
        )
        emit(event, operator=True)
        return 3
    except (StorageError, OSError, ValueError) as exc:
        if isinstance(exc, AccountIntegrityError):
            emit(Event.INTEGRITY_FAILED, operator=True)
        if operation == "migrate":
            emit(Event.MIGRATE_FAILED, operator=True)
        else:
            emit(Event.INIT_FAILED if operation == "init" else Event.START_FAILED, operator=True)
        return 1
    emit(Event.INIT_SUCCEEDED, operator=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
