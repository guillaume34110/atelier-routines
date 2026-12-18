"""Dependency and redacted secret checks; fail closed without ignoring findings."""
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    workspace = Path(os.environ['TASK_WORKSPACE'])
    commands = {
        'locked_dependencies': [
            'rtk', 'proxy', sys.executable, '-m', 'pip_audit', '-r', 'requirements.lock', '--disable-pip', '--no-deps',
            '--strict', '--format', 'json', '--output', str(workspace / 'dependencies.json')],
        'git_history_secrets': [
            'rtk', 'proxy', 'gitleaks', 'git', '.', '--redact', '--no-banner', '--log-opts=--all',
            '--report-format', 'json', '--report-path', str(workspace / 'secret-scan.json')],
    }
    # Only fixed keys and exit codes may be uploaded from a public workflow.
    checks = {}
    for index, (name, argv) in enumerate(commands.items()):
        with (workspace / ('security-' + str(index) + '.log')).open('w') as log:
            try:
                checks[name] = subprocess.run(argv, stdout=log, stderr=subprocess.STDOUT, timeout=180).returncode
            except (OSError, subprocess.TimeoutExpired) as error:
                checks[name] = type(error).__name__
    passed = all(code == 0 for code in checks.values())
    summary = json.dumps({'passed': passed, 'checks': checks})
    (workspace / 'security-summary.json').write_text(summary + '\n')
    print(summary)
    return 0 if passed else 1


if __name__ == '__main__':
    raise SystemExit(main())
