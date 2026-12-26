"""Prepare optional Codex plugins outside the read-only Finder application."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory


def copy_for_plugins(source, cache):
    receipt = (source / 'kit-files.json').read_bytes()
    files = json.loads(receipt)
    if 'kit.py' not in files:
        raise ValueError('Incomplete Mac kit')
    cache.mkdir(mode=0o700, parents=True, exist_ok=True)
    destination = cache / sha256(receipt).hexdigest()
    if not destination.exists():
        with TemporaryDirectory(dir=cache) as tmp:
            stage = Path(tmp) / 'kit'
            for name, digest in files.items():
                if any(s in ('', '.', '..') for s in name.split('/')) or '\\' in name or ':' in name:
                    raise ValueError('Invalid kit path')
                src = source / name
                if src.resolve(strict=True) != src or sha256(src.read_bytes()).hexdigest() != digest:
                    raise ValueError('Please extract ExamSage again')
                target = stage / name
                target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
                target.write_bytes(src.read_bytes())
            (stage / 'kit-files.json').write_bytes(receipt)
            stage.rename(destination)
    if destination.is_symlink() or (destination/'kit-files.json').read_bytes() != receipt:
        raise ValueError('Invalid local plugin kit')
    for name, digest in files.items():
        path = destination / name
        if path.resolve(strict=True) != path or not path.is_relative_to(destination) or sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError('Local plugin kit files have changed')
    return destination


if __name__ == '__main__':
    source, cache = (Path(arg).resolve() for arg in sys.argv[1:])
    sys.stdout.buffer.write(bytes(str(copy_for_plugins(source, cache)), 'utf8'))
