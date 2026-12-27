import sys
from pathlib import Path
from subprocess import CompletedProcess, run

import pytest


def _run_help(tmp_path: Path, module: str, *, fake_hpi: Path | None = None) -> CompletedProcess[str]:
    # Keep this independent of the developer's HPI installation and configuration.
    script = '''
import importlib.abc
import runpy
import sys

module, fake_hpi = sys.argv[1:]
if fake_hpi:
    sys.path.insert(0, fake_hpi)
else:
    class MissingHPI(importlib.abc.MetaPathFinder):
        def find_spec(self, fullname, path=None, target=None):
            if fullname == 'my':
                raise ModuleNotFoundError("No module named 'my'", name='my')

    sys.meta_path.insert(0, MissingHPI())

sys.argv = [module, '--help']
runpy.run_module(module, run_name='__main__')
'''
    return run(
        [sys.executable, '-I', '-c', script, f'orger.modules.{module}', str(fake_hpi) if fake_hpi else ''],
        cwd=tmp_path,
        env={
            'HOME': str(tmp_path),
            'USERPROFILE': str(tmp_path),
            'XDG_CONFIG_HOME': str(tmp_path / 'config'),
            'XDG_DATA_HOME': str(tmp_path / 'data'),
            'XDG_CACHE_HOME': str(tmp_path / 'cache'),
            'XDG_STATE_HOME': str(tmp_path / 'state'),
        },
        capture_output=True,
        text=True,
        check=False,
        timeout=30,
    )


def _fake_hpi(tmp_path: Path) -> Path:
    root = tmp_path / 'stub'
    package = root / 'my'
    package.mkdir(parents=True)
    (package / '__init__.py').write_text('', encoding='utf-8')
    return root


@pytest.mark.parametrize('module', ['instapaper', 'pocket', 'auto', 'zulip'])
def test_hpi_missing(tmp_path: Path, module: str) -> None:
    result = _run_help(tmp_path, module)
    assert result.returncode != 0
    assert 'pip install hpi' in result.stderr


@pytest.mark.parametrize('module', ['pocket_demo', 'pdfs', 'polar', 'youtube'])
def test_help_does_not_need_hpi(tmp_path: Path, module: str) -> None:
    result = _run_help(tmp_path, module)
    assert result.returncode == 0, result.stderr
    assert '--help' in result.stdout


def test_hpi_available(tmp_path: Path) -> None:
    root = _fake_hpi(tmp_path)
    (root / 'my' / 'instapaper.py').write_text(
        "def pages():\n    raise AssertionError('provider must not run for --help')\n", encoding='utf-8'
    )
    result = _run_help(tmp_path, 'instapaper', fake_hpi=root)
    assert result.returncode == 0, result.stderr
    assert '--help' in result.stdout


def test_hpi_module_missing(tmp_path: Path) -> None:
    root = _fake_hpi(tmp_path)
    result = _run_help(tmp_path, 'instapaper', fake_hpi=root)
    assert result.returncode != 0
    assert "No module named 'my.instapaper'" in result.stderr
    assert 'pip install hpi' not in result.stderr


@pytest.mark.parametrize('filename', ['__init__.py', 'instapaper.py'])
def test_hpi_dependency_missing(tmp_path: Path, filename: str) -> None:
    root = _fake_hpi(tmp_path)
    (root / 'my' / filename).write_text('import _missing_orger_test_dependency\n', encoding='utf-8')
    result = _run_help(tmp_path, 'instapaper', fake_hpi=root)
    assert result.returncode != 0
    assert "No module named '_missing_orger_test_dependency'" in result.stderr
    assert 'pip install hpi' not in result.stderr


@pytest.mark.parametrize('module', ['auto', 'zulip'])
def test_non_hpi_dependency_missing(tmp_path: Path, module: str) -> None:
    root = _fake_hpi(tmp_path)
    (root / 'more_itertools.py').write_text(
        "raise ModuleNotFoundError(\"No module named 'more_itertools'\", name='more_itertools')\n", encoding='utf-8'
    )
    result = _run_help(tmp_path, module, fake_hpi=root)
    assert result.returncode != 0
    assert "No module named 'more_itertools'" in result.stderr
    assert 'pip install hpi' not in result.stderr


def test_preserves_original_error() -> None:
    from unittest.mock import patch

    from orger._hpi import require_hpi

    error = ModuleNotFoundError("No module named 'my'", name='my')
    with patch('orger._hpi.import_module', side_effect=error):
        with pytest.raises(ModuleNotFoundError) as caught:
            require_hpi()
    assert caught.value is error
    assert error.name == 'my'
    assert any('pip install hpi' in note for note in error.__notes__)
