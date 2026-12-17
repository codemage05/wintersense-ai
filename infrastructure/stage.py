"""Prepare the local CLI launcher and the initial review files. One STS read only."""

import json
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from . import deploy, policies
from .preflight import ROOT, CheckError, aws
from .release import Stop, package

DEST = ROOT / "wintersense-stack.py"


def main():
    try:
        package()
        deploy.template()
        identity = aws("sts", "get-caller-identity")
        target = deploy.fingerprint(identity)
        folder = ROOT / "wintersense-iam"
        policies.save(folder, "01-start.json", policies.first())
        for filename in ("runtime-trust.json", "runtime-policy.json"):
            doc = (
                (ROOT / "infrastructure" / filename)
                .read_text()
                .replace("ACCOUNT_ID", identity["Account"])
            )
            policies.save(folder, filename, json.loads(doc))
        source = (
            '"""Local WinterSense deployment. Read-only unless a create flag is supplied."""\n'
            "from pathlib import Path\nimport sys\n"
            "sys.path.insert(0, str(Path(__file__).resolve().parent))\n"
            "from infrastructure.deploy import main\n"
            'if __name__ == "__main__":\n'
            f"    main({target!r})\n"
        )
        with TemporaryDirectory(dir=DEST.parent) as part:
            temp = Path(part) / DEST.name
            temp.write_text(source)
            temp.chmod(0o600)
            temp.replace(DEST)
    except (CheckError, Stop) as exc:
        raise SystemExit(str(exc)) from None
    except (BadZipFile, ValueError, OSError, KeyError) as exc:
        raise SystemExit(
            f"Check package and project files ({type(exc).__name__})."
        ) from None
    print("Local ZIP and identity verified. No AWS changes.")
    print(
        "Review wintersense-iam/01-start.json first. The runtime files are for the second step."
    )
    print("Use the new wintersense-stack.py locally. No CloudShell required.")


if __name__ == "__main__":
    main()
