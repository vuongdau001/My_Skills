"""Build a trusted source tree only. Run tests and verify both generated archives."""
import argparse
import json
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import zipfile

import kit


def version(root):
    value = kit.read_json(root / 'reference-manifest.json')['version']
    if not re.fullmatch(r'\d+\.\d+\.\d+(?:-beta\.\d+)?', value):
        raise ValueError('Invalid version')
    short = value.split('-')[0].rsplit('.', 1)[0]
    for name in ['CHANGELOG.md', 'START-HERE.md', 'INSTALL.md', 'UPGRADE-'+short+'.md']:
        heading = '\n'.join((root/name).read_text(encoding='utf-8').splitlines()[:3])
        if re.findall(r'\b\d+\.\d+\.\d+(?:-beta\.\d+)?\b', heading) != [value]:
            raise ValueError('Version mismatch: '+name)
    return value


def archive(root, target):
    files = kit.package_files(root)
    if (root/kit.RECEIPT).exists():
        files[kit.RECEIPT] = kit.digest(root/kit.RECEIPT)
    with zipfile.ZipFile(target, 'x') as out:
        for name in sorted(files):
            info = zipfile.ZipInfo(root.name+'/'+name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            out.writestr(info, (root/name).read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
    # Only extract archives created above from our controlled relative file names.
    with zipfile.ZipFile(target) as src:
        if src.testzip() or len(src.namelist()) != len(files):
            raise ValueError('Invalid ZIP: '+target.name)
        dest = target.parent/'verified'/root.name
        src.extractall(dest.parent)
        if any(kit.digest(dest/k) != v for k, v in files.items()):
            raise ValueError('Archive differs from input')
        kit.validate_package(dest)
        return dest


def run(*args, cwd):
    result = subprocess.run([sys.executable, '-B', *map(str,args)], cwd=cwd,
                            text=True, capture_output=True)
    if result.returncode:
        raise RuntimeError(result.stdout + result.stderr)
    return result


def build(output):
    root = kit.KIT
    if output.is_relative_to(root) or (root/kit.RECEIPT).exists():
        raise ValueError('Build from source into a separate output directory')
    v = version(root)
    stem = 'crm-specification-standard-'+v
    names = [stem+'.zip', stem+'-codex-agy.zip', stem+'-SHA256SUMS.txt', stem+'-verification.md']
    output.mkdir(exist_ok=True, parents=True)
    if any((output/n).exists() for n in names):
        raise FileExistsError('Choose a fresh output directory')
    with tempfile.TemporaryDirectory(dir=output) as tmp:
        work = Path(tmp).resolve()
        source = work/'crm-specification-standard'
        for name in kit.package_files(root):
            (source/name).parent.mkdir(parents=True, exist_ok=True)
            (source/name).write_bytes((root/name).read_bytes())
        clean = archive(source, work/names[0])
        counts = kit.validate_package(clean)
        tests = run('-m','unittest','discover','-s','tests',cwd=clean)
        match = re.search(r'Ran (\d+) tests?', tests.stderr)
        if not match or int(match[1]) < 1 or not tests.stderr.strip().endswith('OK'):
            raise RuntimeError(tests.stderr)
        installed = work/'crm-spec-kit'
        receipt = kit.write_package(clean, installed)
        package = archive(installed, work/names[1])
        if kit.integrity(package) != receipt or version(package) != v:
            raise ValueError('Installation mismatch')
        report = [f'# CRM Spec Kit {v} — Kết quả kiểm chứng', '',
                  f"Đạt {match[1]} bài kiểm thử trên nguồn giải nén. Đã kiểm tra {counts['markdown_documents']} tài liệu, {counts['manifest_entries']} mục manifest, {counts['workflow_functions']} workflow và {counts['agent_profiles']} profile.",
                  '', f"Bản nguồn có {len(receipt['files'])} file. Bản cài đổi tên đăng ký thành crm-spec-kit và thêm biên nhận.",
                  '', 'Mã SHA-256 của bộ file cài đặt', '', receipt['snapshot_sha256'], '',
                  '| Gói giải nén | Công cụ | Cài mới, doctor và đối chiếu hash |','|---|---|---|']
        for folder in (clean, package):
            for agent in ('codex','antigravity'):
                repo = work/(folder.name+'-'+agent)
                (repo/'phase-3').mkdir(parents=True)
                (repo/'phase-3/input.md').write_text('# Example',encoding='utf-8')
                args = ['--repo',repo,'--agent',agent]
                run(folder/'scripts/kit.py','install',*args,'--workstream','p3','--spec-root',
                    'phase-3/spec','--source','SRC-FL=phase-3/input.md','--apply',
                    *(['--with-router'] if agent=='codex' else []),cwd=repo)
                target = repo/'.agents/skills/crm-spec-kit'
                check = json.loads(run(target/'scripts/kit.py','doctor',*args,cwd=repo).stdout)
                if not check['healthy'] or kit.integrity(target) != receipt:
                    raise ValueError('Adapter verification failed: '+agent)
                report.append(f'| {folder.name} | {agent} | Đạt |')
        report += ['', 'Kết quả trên kiểm tra file trong thư mục tạm. Cần mở phiên mới để kiểm tra nhận diện thực tế của từng công cụ. Chưa kiểm tra Git hook, CI hoặc môi trường khác.', '',
                   '## Đối chiếu hai gói ZIP', '']
        hashes = [kit.digest(work/n)+'  '+n for n in names[:2]]
        (work/names[2]).write_text('\n'.join(hashes)+'\n',encoding='utf-8')
        (work/names[3]).write_text('\n'.join(report+['```text',*hashes,'```','']), encoding='utf-8')
        for n in names:
            with (output/n).open('xb') as stream:
                stream.write((work/n).read_bytes())
            print(output/n)


if __name__ == '__main__':
    if kit.ensure_python(__file__):
        sys.exit(2)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    build(parser.parse_args().output.resolve())
