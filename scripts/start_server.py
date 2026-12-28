"""First installation of the development stack on the local Docker Engine."""

import argparse
import http.client
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
PROJECT = "amc-local"
HOST = "127.0.0.1"
PORT = 8000
ENV = ROOT / ".env"
COMPOSE = (
    "docker", "compose", "--project-directory", str(ROOT), "-p", PROJECT,
    "--env-file", str(ENV), "-f", str(ROOT / "compose.yaml"),
)
LENGTHS = {
    "POSTGRES_PASSWORD": 80, "AMC_RUNTIME_PASSWORD": 80, "JWT_SECRET": 80,
    "AMC_DB_PROOF_KEY": 64, "AMC_QUOTA_KEY": 64, "AMC_SESSION_GENERATION": 64,
}


class SetupError(Exception):
    pass


def invoke(*command, timeout=30):
    # Never echo rendered Compose config, database URLs, daemon output or traceback.
    clean = {
        key: value for key, value in os.environ.items()
        if not key.upper().startswith(("AMC_", "COMPOSE_", "POSTGRES_", "JWT_"))
    }
    result = subprocess.run(
        command, cwd=ROOT, env=clean, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL, check=True, timeout=timeout,
    )
    return result.stdout.decode("utf-8").strip()


def local_engine():
    if any(os.getenv(key) for key in ("DOCKER_HOST", "BUILDKIT_HOST", "BUILDX_BUILDER")):
        raise SetupError("Cần Docker context cục bộ và builder mặc định.")
    endpoint = invoke("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    if not endpoint.startswith(("unix:///", "npipe:////./pipe/")):
        raise SetupError("Chỉ hỗ trợ Docker Engine cục bộ qua Unix socket hoặc named pipe.")
    invoke("docker", "compose", "version")


def fresh_only():
    volumes = set(invoke("docker", "volume", "ls", "--format", "{{.Name}}").splitlines())
    # Also guard the default checkout name and the setup in PR15-IDENTITY.md.
    default = re.sub("[^a-z0-9_-]", "", ROOT.name.lower()).lstrip("-_")
    for name in sorted({PROJECT, default, "amc-identity-dev"} - {""}):
        if volumes.intersection({name + "_postgres_data", name + "_dev_mailbox"}) or invoke(
            "docker", "ps", "-aq", "--filter", "label=com.docker.compose.project=" + name,
        ):
            raise SetupError(
                "Đã thấy dữ liệu hoặc container cũ. Giữ nguyên volume, khôi phục đúng bộ "
                "khóa gốc nếu thiếu và đối chiếu hướng dẫn nâng cấp trước khi thao tác."
            )
    with socket.socket() as probe:
        probe.bind((HOST, PORT))


def valid_config(template, active):
    # The first-run helper accepts exactly the development template with generated keys.
    if len(template) != len(active):
        return False
    secrets = set()
    seen = set()
    for source, current in zip(template, active):
        name = source.partition("=")[0]
        if name not in LENGTHS:
            if source != current:
                return False
            continue
        key, _, value = current.partition("=")
        if key != name or name in seen or not re.fullmatch("[0-9a-f]{%d}" % LENGTHS[name], value):
            return False
        secrets.add(value)
        seen.add(name)
    return seen == LENGTHS.keys() and len(secrets) == len(LENGTHS) and "AMC_HTTP_PORT=8000" in active


def prepare(status):
    if ENV.is_symlink():
        raise SetupError("Từ chối dùng .env qua liên kết.")
    if not ENV.exists() and not status:
        invoke(sys.executable, "-I", "-B", str(ROOT / "scripts" / "init_env.py"))
    if os.name == "posix" and ENV.is_file() and ENV.stat().st_mode & 0o077:
        raise SetupError("Tệp .env đang cho phép người khác đọc hoặc ghi. Giới hạn quyền về 600.")
    if not ENV.is_file() or not valid_config(
        (ROOT / ".env.example").read_text(encoding="utf-8").splitlines(),
        ENV.read_text(encoding="utf-8").splitlines(),
    ):
        raise SetupError("Cần đúng .env của scripts/init_env.py. Giữ khóa gốc và kiểm tra thủ công.")
    invoke(*COMPOSE, "config", "--quiet")


def healthy(service):
    identifier = invoke(*COMPOSE, "ps", "-q", service)
    return bool(identifier) and invoke(
        "docker", "inspect", "--format", "{{.State.Health.Status}}", identifier,
    ) == "healthy"


def host_health():
    connection = http.client.HTTPConnection(HOST, PORT, timeout=3)
    try:
        connection.request("GET", "/api/health")
        response = connection.getresponse()
        state = json.loads(response.read(4096))
        return (
            response.status == 200 and isinstance(state, dict) and state.get("status") == "ok"
            and state.get("environment") == "development" and state.get("production_ready") is False
        )
    except (OSError, ValueError, http.client.HTTPException):
        return False
    finally:
        connection.close()


def verify(status):
    if invoke(*COMPOSE, "port", "api", "8000") != f"{HOST}:{PORT}":
        raise SetupError("Cổng API không khớp cấu hình loopback. Kiểm tra Docker Compose.")
    deadline = time.monotonic() + 90
    while True:
        if healthy("db") and healthy("api") and host_health():
            return
        if status or time.monotonic() >= deadline:
            raise SetupError("PostgreSQL hoặc API chưa sẵn sàng. Kiểm tra lại bằng --status.")
        time.sleep(3)


def main():
    parser = argparse.ArgumentParser(description="Khởi tạo AMC cục bộ một lần trên checkout mới.")
    parser.add_argument("--status", action="store_true", help="Chỉ kiểm tra dịch vụ đã chạy.")
    status = parser.parse_args().status
    stage = "Docker Engine và Compose"
    try:
        local_engine()
        if not status:
            stage = "volume, container và cổng 8000"
            fresh_only()
        stage = "cấu hình phát triển"
        prepare(status)
        if not status:
            stage = "dựng ảnh, khởi động PostgreSQL, migration và API"
            print("Đang dựng ảnh và khởi động. Lần đầu cần mạng để tải phụ thuộc.", flush=True)
            invoke(*COMPOSE, "up", "-d", "--build", "api", timeout=1800)
        stage = "kiểm tra trạng thái PostgreSQL và API"
        verify(status)
    except SetupError as exc:
        print(str(exc), file=sys.stderr)
        return 1
    except (OSError, UnicodeError, subprocess.SubprocessError, KeyboardInterrupt):
        print(
            f"Dừng ở bước {stage}. Giữ .env và volume. Kiểm tra Docker cục bộ. "
            "Dịch vụ có thể đã chạy một phần. Không gửi log hoặc khóa ra ngoài.",
            file=sys.stderr,
        )
        return 1
    print(f"PostgreSQL và API phản hồi tại máy chủ. Mở http://{HOST}:{PORT}/ cho phát triển.")
    print("Chưa đủ điều kiện production. Worker và model không được bật.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
