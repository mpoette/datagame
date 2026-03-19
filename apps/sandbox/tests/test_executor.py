"""
Tests d'intégration pour l'exécuteur subprocess du sandbox.
"""
import pytest
from apps.sandbox.executor import run_code


class TestExecution:
    def test_code_simple(self):
        result = run_code("x = 1 + 1\nprint(x)", "", [], timeout=10)
        assert result['error'] is None or result['error'] == ''
        assert '2' in result['stdout']

    def test_test_passant(self):
        result = run_code(
            user_code="x = 42",
            setup_code="",
            test_cases=[{'name': 'test_x', 'test_code': "assert x == 42"}],
            timeout=10,
        )
        assert result['passed'] is True
        assert result['test_results'][0]['passed'] is True

    def test_test_echouant(self):
        result = run_code(
            user_code="x = 99",
            setup_code="",
            test_cases=[{'name': 'test_x', 'test_code': "assert x == 42, 'x doit valoir 42'"}],
            timeout=10,
        )
        assert result['passed'] is False
        assert result['test_results'][0]['passed'] is False
        assert 'x doit valoir 42' in result['test_results'][0]['message']

    def test_timeout(self):
        result = run_code(
            user_code="while True:\n    pass",
            setup_code="",
            test_cases=[],
            timeout=2,
        )
        assert result['error'] == 'timeout'
        assert result['passed'] is False

    def test_erreur_runtime(self):
        result = run_code(
            user_code="x = 1 / 0",
            setup_code="",
            test_cases=[],
            timeout=10,
        )
        assert result['error'] == 'runtime_error'
        assert result['passed'] is False

    def test_setup_code(self):
        result = run_code(
            user_code="df['age'] = df['age'].fillna(0)",
            setup_code="import pandas as pd\nimport numpy as np\ndf = pd.DataFrame({'age': [1.0, np.nan, 3.0]})",
            test_cases=[{'name': 'test_no_nan', 'test_code': "assert df['age'].isna().sum() == 0"}],
            timeout=15,
        )
        assert result['passed'] is True

    def test_pandas(self):
        result = run_code(
            user_code="import pandas as pd\ndf = pd.DataFrame({'x': [1,2,3]})\nprint(df.shape)",
            setup_code="",
            test_cases=[],
            timeout=15,
        )
        assert '(3, 1)' in result['stdout']
        assert result['error'] is None or result['error'] == ''

    def test_plusieurs_tests(self):
        result = run_code(
            user_code="x = 10\ny = 20",
            setup_code="",
            test_cases=[
                {'name': 'test_x', 'test_code': "assert x == 10"},
                {'name': 'test_y', 'test_code': "assert y == 20"},
                {'name': 'test_sum', 'test_code': "assert x + y == 30"},
            ],
            timeout=10,
        )
        assert result['passed'] is True
        assert len(result['test_results']) == 3
        assert all(t['passed'] for t in result['test_results'])
