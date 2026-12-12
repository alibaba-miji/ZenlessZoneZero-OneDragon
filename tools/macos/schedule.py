#!/usr/bin/python3
"""安装或卸载当前用户每天 06:00 触发一条龙的 LaunchAgent。"""

import argparse
import os
import plistlib
import subprocess
from pathlib import Path
from tempfile import NamedTemporaryFile

LABEL = 'com.onedragon.zzz.macos.daily'


def agent_config(log_path):
    return {
        'Label': LABEL,
        'ProgramArguments': [
            '/usr/bin/curl', '--disable', '--noproxy', '*', '--silent', '--show-error',
            '--fail-with-body', '--connect-timeout', '3', '--max-time', '15',
            '--request', 'POST', '--write-out', '\n',
            'http://127.0.0.1:23001/game/run/one-dragon?block=false',
        ],
        'LimitLoadToSessionType': 'Aqua',
        'StartCalendarInterval': {'Hour': 6, 'Minute': 0},
        'StandardOutPath': str(log_path),
        'StandardErrorPath': str(log_path),
    }


def configure(action, home, domain):
    plist = home / 'Library' / 'LaunchAgents' / f'{LABEL}.plist'
    service = f'{domain}/{LABEL}'
    loaded = subprocess.run(
        ['/bin/launchctl', 'print', service], capture_output=True,
    ).returncode == 0
    if action == 'uninstall':
        if loaded:
            subprocess.run(['/bin/launchctl', 'bootout', service], check=True)
        plist.unlink(missing_ok=True)
        return

    log = home / 'Library' / 'Logs' / 'com.onedragon.zzz.macos' / 'daily.log'
    expected = agent_config(log)
    if plist.exists():
        with plist.open('rb') as file:
            if plistlib.load(file) != expected:
                raise ValueError(f'已有不同配置，请先备份并卸载后重试。{plist}')
    else:
        plist.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=plist.parent, delete=False) as file:
            temporary = Path(file.name)
            try:
                plistlib.dump(expected, file)
                file.flush()
                temporary.replace(plist)
            finally:
                temporary.unlink(missing_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    if not loaded:
        subprocess.run(['/bin/launchctl', 'bootstrap', domain, str(plist)], check=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['install', 'uninstall'])
    action = parser.parse_args().action
    try:
        configure(action, Path.home(), f'gui/{os.getuid()}')
    except (OSError, ValueError, plistlib.InvalidFileException, subprocess.CalledProcessError) as exc:
        parser.exit(1, f'设置每日任务失败。{exc}\n')
    print('已设置每天 06:00 执行一条龙' if action == 'install' else '已卸载每日定时任务')
