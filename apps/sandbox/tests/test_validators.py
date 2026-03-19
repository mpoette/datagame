"""
Tests unitaires pour le validateur AST du sandbox.
"""
import pytest
from apps.sandbox.validators import validate_code


class TestSafeCode:
    def test_code_simple_pandas(self):
        code = "import pandas as pd\ndf = pd.DataFrame({'a': [1, 2, 3]})\nprint(df.shape)"
        assert validate_code(code) == []

    def test_code_numpy(self):
        code = "import numpy as np\nx = np.array([1, 2, 3])\nprint(x.mean())"
        assert validate_code(code) == []

    def test_code_sklearn(self):
        code = "from sklearn.linear_model import LogisticRegression\nprint('ok')"
        assert validate_code(code) == []

    def test_code_matplotlib(self):
        code = "import matplotlib\nmatplotlib.use('Agg')\nimport matplotlib.pyplot as plt\nplt.plot([1, 2])"
        assert validate_code(code) == []

    def test_code_math(self):
        code = "import math\nprint(math.sqrt(16))"
        assert validate_code(code) == []

    def test_vide(self):
        assert validate_code("") == []

    def test_code_sans_import(self):
        code = "x = 1 + 1\nprint(x)"
        assert validate_code(code) == []


class TestCodeInterdit:
    def test_import_os(self):
        violations = validate_code("import os\nprint(os.getcwd())")
        assert len(violations) > 0

    def test_import_sys(self):
        violations = validate_code("import sys\nprint(sys.path)")
        assert len(violations) > 0

    def test_import_subprocess(self):
        violations = validate_code("import subprocess\nsubprocess.run(['ls'])")
        assert len(violations) > 0

    def test_import_socket(self):
        violations = validate_code("import socket\ns = socket.socket()")
        assert len(violations) > 0

    def test_import_ctypes(self):
        violations = validate_code("import ctypes")
        assert len(violations) > 0

    def test_import_pathlib(self):
        violations = validate_code("from pathlib import Path")
        assert len(violations) > 0

    def test_appel_open(self):
        violations = validate_code("f = open('/etc/passwd')")
        assert len(violations) > 0

    def test_appel_exec(self):
        violations = validate_code("exec('import os')")
        assert len(violations) > 0

    def test_appel_eval(self):
        violations = validate_code("eval('1+1')")
        assert len(violations) > 0

    def test_appel_compile(self):
        violations = validate_code("compile('x=1', '<str>', 'exec')")
        assert len(violations) > 0

    def test_acces_globals(self):
        violations = validate_code("x = {}.__class__.__bases__")
        assert len(violations) > 0

    def test_code_trop_long(self):
        code = "x = 1\n" * 5000  # > 8000 chars
        violations = validate_code(code)
        assert len(violations) > 0
        assert 'trop long' in violations[0].lower()

    def test_erreur_syntaxe(self):
        violations = validate_code("def foo(\n  pass")
        assert len(violations) > 0
        assert 'syntaxe' in violations[0].lower()


class TestImportNonAutorise:
    def test_import_requests(self):
        violations = validate_code("import requests")
        assert len(violations) > 0

    def test_import_flask(self):
        violations = validate_code("import flask")
        assert len(violations) > 0

    def test_from_os_import(self):
        violations = validate_code("from os import path")
        assert len(violations) > 0
