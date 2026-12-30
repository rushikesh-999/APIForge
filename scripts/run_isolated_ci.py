"""Build, run, and remove a fresh Compose project for an approved CI suite."""

import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]
SERVICES = [f"rbp-{name}" for name in ("booking", "room", "branding", "assets", "auth", "report", "message")]


def fixture_credentials(readme):
    content = readme.read_text(encoding="utf-8")
    values = {}
    for name in ("Username", "Password"):
        match = re.search(rf"^\* {name}:\s*(\S+)\s*$", content, re.MULTILINE)
        if not match:
            raise ValueError("The pinned target README did not contain the expected sandbox fixture login.")
        values[f"APIFORGE_RBP_{name.upper()}"] = match.group(1)
    return values


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("suite", choices=("smoke", "regression"))
    parser.add_argument("--upstream-readme", type=Path, default=ROOT / "target_app/upstream/README.md")
    parser.add_argument("--artifacts", type=Path, required=True)
    args = parser.parse_args()

    artifacts = args.artifacts.resolve()
    artifacts.mkdir(parents=True, exist_ok=True)
    if any(artifacts.iterdir()):
        parser.error("Choose an empty output directory so results from different runs stay separate.")

    project = f"apiforge-ci-{uuid4().hex[:12]}"
    command = ["docker", "compose", "--project-name", project, "-f", "docker-compose.yml", "-f", "docker-compose.ci.yml"]
    environment = {**os.environ, "APIFORGE_CI_ARTIFACTS": artifacts.as_posix()}
    result = {"project": project, "suite": args.suite, "stage": "configuration", "suite_exit_code": None,
              "cleanup_exit_code": None}
    exit_code = 2
    started = False

    def compose(args, **kwargs):
        return subprocess.run(command + args, cwd=ROOT, env=environment, **kwargs)

    try:
        credentials = fixture_credentials(args.upstream_readme)
        compose(["config", "--quiet"], check=True, timeout=30)
        result["stage"] = "build"
        compose(["build", "qa"], check=True, timeout=360)
        result["stage"] = "startup"
        started = True
        compose(["up", "-d", "--no-build", "--pull", "missing", *SERVICES], check=True, timeout=450)
        result["stage"] = "suite"
        environment.update(credentials)
        result["suite_exit_code"] = compose([
            "run", "--rm", "--no-deps", "-T", "-e", "APIFORGE_RBP_USERNAME", "-e", "APIFORGE_RBP_PASSWORD",
            "qa", args.suite,
        ], timeout=240).returncode
        exit_code = result["suite_exit_code"]
    except (OSError, ValueError, subprocess.SubprocessError) as error:
        print(f"Isolated CI run failed during {result['stage']} ({type(error).__name__}).", flush=True)
    finally:
        for key in ("APIFORGE_RBP_USERNAME", "APIFORGE_RBP_PASSWORD"):
            environment.pop(key, None)
        if started:
            try:
                with (artifacts / "compose-status.jsonl").open("w", encoding="utf-8") as status:
                    compose(["ps", "--all", "--format", "json"], stdout=status, timeout=20)
            except (OSError, subprocess.SubprocessError):
                print(f"Could not collect container state for {project}.", flush=True)
            finally:
                try:
                    result["cleanup_exit_code"] = compose(["down", "--remove-orphans"], timeout=60).returncode
                except (OSError, subprocess.SubprocessError):
                    result["cleanup_exit_code"] = 2
                if result["cleanup_exit_code"] != 0:
                    print(f"Cleanup failed for {project}.", flush=True)
                    if exit_code == 0:
                        exit_code = 2
        result["exit_code"] = exit_code
        (artifacts / "ci-status.json").write_text(json.dumps(result, indent=2), encoding="utf-8")
    return exit_code


if __name__ == "__main__":
    raise SystemExit(main())
