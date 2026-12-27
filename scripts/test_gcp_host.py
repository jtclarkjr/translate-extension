"""Exercise the installed native host in a temporary Chrome profile."""

import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest


class NativeHostTest(unittest.TestCase):
    def test_allowlisted_secret_and_errors(self):
        with tempfile.TemporaryDirectory() as home:
            gcloud = Path(home) / "gcloud"
            gcloud.write_text(
                "#!/bin/sh\n"
                '[ "$CLOUDSDK_CORE_DISABLE_FILE_LOGGING" = true ] || exit 1\n'
                '[ "$CLOUDSDK_CORE_LOG_HTTP" = false ] || exit 1\n'
                '[ "$1 $2 $3 $4 $5" = "secrets versions access latest --project=sample-project" ] || exit 1\n'
                '[ "$7 $8" = "--quiet --user-output-enabled" ] || exit 1\n'
                '[ "$9" = \'--format=value[terminator="",private](payload.data.decode(base64).decode(utf8))\' ] || exit 1\n'
                'case "$6" in\n'
                "  --secret=openai-key) echo fake-key ;;\n"
                "  --secret=gateway-key) echo fake-gateway ;;\n"
                "  *) exit 1 ;;\n"
                "esac\n"
            )
            gcloud.chmod(0o700)
            extension = "a" * 32
            origin = f"chrome-extension://{extension}/"

            def install(*args):
                subprocess.run(
                    [
                        sys.executable, Path(__file__).with_name("gcp_host.py"), "install",
                        "--extension-id", extension, "--project", "sample-project",
                        "--openai", "openai-key", *args,
                    ],
                    env={"HOME": home, "PATH": home},
                    check=True,
                    capture_output=True,
                )

            install()
            manifest = next(Path(home).rglob("com.natural_translator.gcp.json"))
            config = json.loads(manifest.read_text())
            self.assertEqual(config["allowed_origins"], [origin])

            def request(message, caller=origin):
                data = json.dumps(message).encode()
                response = subprocess.run(
                    [config["path"], caller],
                    input=struct.pack("=I", len(data)) + data,
                    env={"HOME": home, "PATH": ""},
                    check=True,
                    capture_output=True,
                )
                self.assertEqual(response.stderr, b"")
                header, body = response.stdout[:4], response.stdout[4:]
                self.assertEqual(header, struct.pack("=I", len(body)))
                return json.loads(body)

            self.assertEqual(request({"provider": "openai"}), {"apiKey": "fake-key"})
            self.assertEqual(request({"provider": "gateway"}), {"error": "unconfigured"})
            install("--gateway", "gateway-key")
            self.assertEqual(request({"provider": "openai"}), {"apiKey": "fake-key"})
            self.assertEqual(request({"provider": "gateway"}), {"apiKey": "fake-gateway"})
            self.assertEqual(request({"provider": "openai", "secret": "other"}), {"error": "access"})
            self.assertEqual(request({"provider": "openai"}, origin + "x"), {"error": "access"})
            gcloud.write_text("#!/bin/sh\necho private-error >&2\necho private-key\nexit 1\n")
            self.assertEqual(request({"provider": "openai"}), {"error": "access"})


if __name__ == "__main__":
    unittest.main()
