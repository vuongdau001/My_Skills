"""Inspect all workstreams, retire only unmodified scaffold markers and obsolete settings."""
import argparse
import json
import os
from pathlib import Path
import re
import tempfile

import kit

MARKER = b'CRM scaffold marker. This is not a requirement or approval.\n'
LEGACY = re.compile(r'(?i)\b(?:STORY|TASK)-CRM-\d+|"(?:kind|target_kind)"\s*:\s*"(?:Story|Task)"|\]\([^)]*(?:03-stories|04-tasks|/stories/|/tasks/)')


def upgrade(repo, apply=False):
    config = repo / kit.CONFIG
    if config.is_symlink() or (repo/'.agents').is_symlink():
        raise kit.KitError('Refusing symlinked config')
    previous = config.read_bytes()
    data = json.loads(previous)
    blockers, empty, changed = [], [], []
    for ws in data['workstreams']:
        had_mode = 'delivery_mode' in ws
        mode = ws.pop('delivery_mode', None)
        if mode not in (None, 'epic_direct', 'story_based'):
            raise kit.KitError('Unknown legacy mode')
        overrides = ws.get('artifact_paths', {})
        retired = {overrides.pop(k) for k in ('stories','tasks') if k in overrides}
        if retired or had_mode:
            changed.append(ws['id'])
        root = kit.relative(repo, ws['spec_root'])
        if not root.is_dir() or (repo/ws['spec_root']).resolve() != repo/ws['spec_root']:
            raise kit.KitError('Missing or indirect spec root')
        active = kit.support('layout').artifact_paths(ws, kit.KitError)
        for name in sorted(retired | {'03-stories','04-tasks','stories','tasks'}):
            folder = kit.relative(root, name)
            if root/name != folder or any(kit.overlaps(folder, kit.relative(root,k)) for k in active.values()):
                raise kit.KitError('Indirect or overlapping retired folder')
            if not folder.exists():
                continue
            marker = folder / '.crm-spec-kit-keep'
            if folder.is_dir() and (not list(folder.iterdir()) or
                    (list(folder.iterdir()) == [marker] and not marker.is_symlink()
                     and marker.is_file() and marker.read_bytes() == MARKER)):
                empty.append(folder)
            else:
                blockers.extend(str(p.relative_to(repo)) for p in
                                (folder.iterdir() if folder.is_dir() else [folder]))
        for p in root.rglob('*'):
            if p.is_symlink() or not p.is_file() or p.suffix.lower() not in ('.md','.json','.yaml','.yml'):
                continue
            if LEGACY.search(p.read_text(encoding='utf-8')):
                blockers.append(str(p.relative_to(repo)))
    kit.config_check(repo, data)
    if len(set(empty)) != len(empty):
        raise kit.KitError('Duplicate retired folder')
    kit.check_write_boundaries(repo, data, [config, *empty])
    result = dict(changed_workstreams=changed, empty_folders=[str(p.relative_to(repo)) for p in empty],
                  blockers=sorted(set(blockers)), applied=False)
    if not apply or blockers:
        return result
    if config.read_bytes() != previous:
        raise kit.KitError('Config changed during inspection')
    if changed:
        with tempfile.NamedTemporaryFile(dir=config.parent, delete=False) as temp:
            temp.write(kit.json_text(data).encode())
        os.chmod(temp.name, config.stat().st_mode & 0o777)
        os.replace(temp.name, config)
    for folder in empty:
        marker = folder / '.crm-spec-kit-keep'
        if marker.exists() and not marker.is_symlink() and marker.read_bytes() == MARKER:
            marker.unlink()
        folder.rmdir()
    result['applied'] = True
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--repo', type=Path, required=True)
    parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        report = upgrade(args.repo.resolve(), args.apply)
    except (kit.KitError, OSError, ValueError, KeyError, TypeError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, ensure_ascii=False, indent=2))
    raise SystemExit(1 if report['blockers'] else 0)
