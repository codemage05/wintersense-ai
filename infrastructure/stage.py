"""Prepare one inspectable file for CloudShell. Does not deploy or upload."""

from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import BadZipFile

from . import admin
from .preflight import ROOT, CheckError, aws
from .release import Stop, package

DEST = ROOT / "wintersense-stack.py"


def render(identity, template):
    admin.check_template(template)
    target = admin.fingerprint(identity)
    # Only a fingerprint and the reviewed, plain-text template accompany the code.
    return Path(admin.__file__).read_text() + (
        f"\n\nTARGET = {target!r}\nTEMPLATE = '''{template}'''\n"
        '\nif __name__ == "__main__":\n    main(TARGET, TEMPLATE)\n'
    )


def main():
    try:
        package()
        template = (ROOT / "infrastructure/template.yaml").read_text()
        source = render(aws("sts", "get-caller-identity"), template)
        compile(source, DEST.name, "exec")
        with TemporaryDirectory(dir=DEST.parent) as folder:
            temp = Path(folder) / DEST.name
            temp.write_text(source)
            temp.chmod(0o600)
            temp.replace(DEST)
    except (CheckError, Stop) as exc:
        raise SystemExit(str(exc)) from None
    except (BadZipFile, KeyError, OSError, SyntaxError, ValueError) as exc:
        raise SystemExit(
            f"Check your local package and project files ({type(exc).__name__})."
        ) from None
    print("ZIP and hackathon-dev verified. No resources created or uploaded.")
    print("CloudShell upload |", DEST)


if __name__ == "__main__":
    main()
