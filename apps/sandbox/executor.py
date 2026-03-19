"""
Exécution sécurisée du code Python via subprocess.
Couche 2 de sécurité du sandbox.
"""
import subprocess
import sys
import time
import logging

logger = logging.getLogger(__name__)

# Template du script runner — passé via stdin au sous-processus Python.
# matplotlib.use('Agg') est forcé pour éviter tout appel GUI sur le serveur.
RUNNER_TEMPLATE = r"""
import sys
import io
import json
import traceback

# Forcer le backend Agg AVANT tout import matplotlib (évite l'erreur GUI)
import os as _os
_os.environ.setdefault('MPLBACKEND', 'Agg')

import math
import statistics
import re
import collections
import itertools
import functools

# Imports data science — chargés une seule fois au démarrage du subprocess.
# pandas et numpy sont toujours chargés (légers).
# matplotlib, seaborn et sklearn sont chargés conditionnellement via __import__
# lorsque le code utilisateur les demande explicitement.
import pandas as pd
import numpy as np

# Namespace restreint pour le code utilisateur
_SAFE_BUILTINS = {
    'print': print,
    'len': len,
    'range': range,
    'list': list,
    'dict': dict,
    'set': set,
    'tuple': tuple,
    'str': str,
    'int': int,
    'float': float,
    'bool': bool,
    'type': type,
    'isinstance': isinstance,
    'issubclass': issubclass,
    'enumerate': enumerate,
    'zip': zip,
    'map': map,
    'filter': filter,
    'sorted': sorted,
    'reversed': reversed,
    'sum': sum,
    'min': min,
    'max': max,
    'abs': abs,
    'round': round,
    'divmod': divmod,
    'pow': pow,
    'hash': hash,
    'id': id,
    'repr': repr,
    'format': format,
    'any': any,
    'all': all,
    'next': next,
    'iter': iter,
    'slice': slice,
    'getattr': getattr,
    'hasattr': hasattr,
    'setattr': setattr,
    'callable': callable,
    'NotImplemented': NotImplemented,
    'True': True,
    'False': False,
    'None': None,
    'Exception': Exception,
    'ValueError': ValueError,
    'TypeError': TypeError,
    'IndexError': IndexError,
    'KeyError': KeyError,
    'AttributeError': AttributeError,
    'NameError': NameError,
    'ZeroDivisionError': ZeroDivisionError,
    'StopIteration': StopIteration,
    'AssertionError': AssertionError,
    'RuntimeError': RuntimeError,
    'NotImplementedError': NotImplementedError,
    # Nécessaire pour que les instructions `import` fonctionnent dans exec().
    # La sécurité est garantie en amont par le validateur AST.
    '__import__': __import__,
    '__build_class__': __build_class__,
    '__name__': '__main__',
}

_namespace = {
    'pd': pd,
    'np': np,
    'math': math,
    'statistics': statistics,
    're': re,
    'collections': collections,
    'itertools': itertools,
    'functools': functools,
    '__builtins__': _SAFE_BUILTINS,
}
# plt, sns, sklearn sont importés à la demande par le code utilisateur
# via ses propres instructions `import` (validées par l'AST en amont)

# Capturer stdout
_stdout_capture = io.StringIO()
sys.stdout = _stdout_capture

_results = {
    'passed': False,
    'stdout': '',
    'stderr': '',
    'test_results': [],
    'error': None,
}

# Lire le payload depuis stdin (séparateur <<<SETUP>>>, <<<USER>>>, <<<TESTS>>>)
_raw = sys.stdin.read()
_parts = _raw.split('<<<SEP>>>')
_setup_code = _parts[0] if len(_parts) > 0 else ''
_user_code = _parts[1] if len(_parts) > 1 else ''
_tests_json = _parts[2] if len(_parts) > 2 else '[]'

import json as _json
_test_cases = _json.loads(_tests_json)

# Exécuter le code de mise en place (setup)
try:
    if _setup_code.strip():
        exec(compile(_setup_code, '<setup>', 'exec'), _namespace)
except Exception as e:
    sys.stdout = sys.__stdout__
    _results['error'] = f'Erreur dans le code de mise en place : {e}'
    print(_json.dumps(_results))
    sys.exit(0)

# Exécuter le code utilisateur
try:
    exec(compile(_user_code, '<utilisateur>', 'exec'), _namespace)
except Exception as e:
    sys.stdout = sys.__stdout__
    _results['stdout'] = _stdout_capture.getvalue()
    _results['stderr'] = traceback.format_exc()
    _results['error'] = 'runtime_error'
    print(_json.dumps(_results))
    sys.exit(0)

# Exécuter chaque test
_all_passed = True
for _tc in _test_cases:
    _tc_name = _tc.get('name', 'test')
    _tc_code = _tc.get('test_code', '')
    try:
        exec(compile(_tc_code, f'<{_tc_name}>', 'exec'), _namespace)
        _results['test_results'].append({'name': _tc_name, 'passed': True, 'message': ''})
    except AssertionError as e:
        _all_passed = False
        _results['test_results'].append({'name': _tc_name, 'passed': False, 'message': str(e)})
    except Exception as e:
        _all_passed = False
        _results['test_results'].append({'name': _tc_name, 'passed': False, 'message': f'{type(e).__name__}: {e}'})

sys.stdout = sys.__stdout__
_results['stdout'] = _stdout_capture.getvalue()[:50000]  # max 50KB
_results['passed'] = _all_passed
print(_json.dumps(_results))
"""


def run_code(user_code: str, setup_code: str, test_cases: list, timeout: int) -> dict:
    """
    Exécute du code Python dans un sous-processus isolé.

    Args:
        user_code: Code soumis par l'utilisateur
        setup_code: Code de mise en place (définit df, X_train, etc.)
        test_cases: Liste de dicts {'name': str, 'test_code': str}
        timeout: Délai maximum en secondes

    Returns:
        dict avec clés: passed, stdout, stderr, test_results, error, execution_time
    """
    import json

    payload = f"{setup_code}<<<SEP>>>{user_code}<<<SEP>>>{json.dumps(test_cases)}"

    start = time.monotonic()

    # Flags Windows pour éviter l'ouverture d'une fenêtre console
    creation_flags = 0
    if sys.platform == 'win32':
        creation_flags = subprocess.CREATE_NO_WINDOW

    # Environnement minimal — on conserve les variables système nécessaires
    # au chargement des DLLs Python et de matplotlib, mais on supprime les
    # variables utilisateur sensibles (OneDrive, Documents, etc.)
    import os as _os, tempfile as _tempfile
    safe_env = {}
    if sys.platform == 'win32':
        for key in ('SystemRoot', 'SystemDrive', 'WINDIR', 'TEMP', 'TMP',
                    'PATH', 'PATHEXT', 'COMSPEC'):
            if key in _os.environ:
                safe_env[key] = _os.environ[key]
    else:
        for key in ('PATH', 'HOME', 'TMPDIR', 'TEMP', 'TMP'):
            if key in _os.environ:
                safe_env[key] = _os.environ[key]

    # Forcer matplotlib à utiliser un dossier temp isolé (évite de chercher
    # le dossier de config utilisateur qui peut ne pas être dans safe_env)
    safe_env['MPLCONFIGDIR'] = _tempfile.gettempdir()
    safe_env['MPLBACKEND'] = 'Agg'

    try:
        result = subprocess.run(
            [sys.executable, '-c', RUNNER_TEMPLATE],
            input=payload,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=safe_env,
            cwd=None,
            creationflags=creation_flags,
        )
        elapsed = time.monotonic() - start

        if elapsed > 3:
            logger.warning('Exécution lente : %.2fs (user_code preview: %s)', elapsed, user_code[:100])

        if result.returncode != 0 and not result.stdout.strip():
            return {
                'passed': False,
                'stdout': '',
                'stderr': result.stderr[:5000],
                'test_results': [],
                'error': 'runtime_error',
                'execution_time': elapsed,
            }

        try:
            data = json.loads(result.stdout.strip())
            data['execution_time'] = elapsed
            return data
        except json.JSONDecodeError:
            return {
                'passed': False,
                'stdout': result.stdout[:5000],
                'stderr': result.stderr[:5000],
                'test_results': [],
                'error': 'runtime_error',
                'execution_time': elapsed,
            }

    except subprocess.TimeoutExpired:
        elapsed = time.monotonic() - start
        logger.warning('Timeout après %.2fs', elapsed)
        return {
            'passed': False,
            'stdout': '',
            'stderr': '',
            'test_results': [],
            'error': 'timeout',
            'execution_time': elapsed,
        }
    except Exception as e:
        elapsed = time.monotonic() - start
        logger.exception('Erreur inattendue dans run_code')
        return {
            'passed': False,
            'stdout': '',
            'stderr': str(e),
            'test_results': [],
            'error': 'internal_error',
            'execution_time': elapsed,
        }
