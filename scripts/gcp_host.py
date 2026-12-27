"""Install or run the Natural Translator native messaging host."""

import argparse
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys

NAME = "com.natural_translator.gcp"


def install():
    chrome = (
        "Library/Application Support/Google/Chrome"
        if sys.platform == "darwin"
        else ".config/google-chrome"
    )
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=["install"])
    parser.add_argument("--extension-id", required=True)
    parser.add_argument("--project", required=True)
    parser.add_argument("--openai", metavar="SECRET_ID")
    parser.add_argument("--gateway", metavar="SECRET_ID")
    parser.add_argument("--host-dir", type=Path, default=Path.home() / chrome / "NativeMessagingHosts")
    args = parser.parse_args()
    if sys.platform not in ("darwin", "linux"):
        parser.error("The helper supports macOS and Linux.")
    if not re.fullmatch(r"[a-p]{32}", args.extension_id):
        parser.error("Expected a Chromium extension ID.")
    if not re.fullmatch(r"[a-z][a-z0-9-]{4,28}[a-z0-9]|[0-9]+", args.project):
        parser.error("Expected a project ID or number.")
    secrets = {"openai": args.openai, "gateway": args.gateway}
    if not any(secrets.values()) or any(
        name is not None and not re.fullmatch(r"[A-Za-z0-9_-]{1,255}", name)
        for name in secrets.values()
    ):
        parser.error("Supply a secret ID for --openai, --gateway or both.")
    gcloud = shutil.which("gcloud")
    if not gcloud:
        parser.error("Install the Google Cloud CLI first.")
    if any(c.isspace() for c in sys.executable):
        parser.error("Use a Python executable with no spaces in its path.")

    os.umask(0o077)
    directory = args.host_dir.expanduser().resolve()
    directory.mkdir(parents=True, exist_ok=True)
    host = directory / f"{NAME}.py"
    origin = f"chrome-extension://{args.extension_id}/"
    config = {
        "origin": origin,
        "gcloud": os.path.abspath(gcloud),
        "project": args.project,
        "secrets": secrets,
    }
    manifest = {
        "name": NAME,
        "description": "Natural Translator Secret Manager",
        "path": str(host),
        "type": "stdio",
        "allowed_origins": [origin],
    }
    host.write_text(f"#!{sys.executable} -I\n" + Path(__file__).read_text())
    host.chmod(0o700)
    host.with_suffix(".conf").write_text(json.dumps(config))
    host.with_suffix(".json").write_text(json.dumps(manifest, indent=2))
    print(f"Installed {NAME} in {directory}")


def read_key(origin):
    config = json.loads(Path(__file__).with_suffix(".conf").read_text())
    (size,) = struct.unpack("=I", sys.stdin.buffer.read(4))
    if origin != config["origin"] or size > 1024:
        return {"error": "access"}
    data = sys.stdin.buffer.read(size)
    if len(data) != size:
        return {"error": "access"}
    request = json.loads(data)
    if request not in ({"provider": "openai"}, {"provider": "gateway"}):
        return {"error": "access"}
    secret = config["secrets"][request["provider"]]
    if not secret:
        return {"error": "unconfigured"}
    key = subprocess.check_output(
        [
            config["gcloud"], "secrets", "versions", "access", "latest",
            f"--project={config['project']}", f"--secret={secret}", "--quiet",
            "--user-output-enabled",
            '--format=value[terminator="",private](payload.data.decode(base64).decode(utf8))',
        ],
        env=dict(os.environ, CLOUDSDK_CORE_DISABLE_FILE_LOGGING="true", CLOUDSDK_CORE_LOG_HTTP="false"),
        stdin=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        timeout=15,
        encoding="utf-8",
    ).strip()
    if not re.fullmatch(r"[!-~]+", key):
        return {"error": "access"}
    return {"apiKey": key}


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] in ("install", "-h", "--help"):
        install()
    else:
        try:
            result = read_key(sys.argv[1])
        except (OSError, ValueError, KeyError, TypeError, struct.error, subprocess.SubprocessError):
            result = {"error": "access"}
        message = json.dumps(result).encode()
        sys.stdout.buffer.write(struct.pack("=I", len(message)) + message)
