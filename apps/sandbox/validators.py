"""
Analyse statique AST du code soumis avant toute exécution.
Couche 1 de sécurité du sandbox.
"""
import ast

SAFE_IMPORTS = {
    'pandas', 'numpy', 'sklearn', 'matplotlib', 'seaborn',
    'math', 'statistics', 'collections', 'itertools', 'functools',
    'io', 're', 'typing',
    # Sous-modules courants
    'sklearn.linear_model', 'sklearn.tree', 'sklearn.ensemble',
    'sklearn.metrics', 'sklearn.model_selection', 'sklearn.preprocessing',
    'sklearn.datasets', 'sklearn.svm', 'sklearn.neighbors',
    'matplotlib.pyplot', 'matplotlib.figure',
}

BANNED_BUILTINS = {
    'open', 'exec', 'eval', 'compile', '__import__', 'input',
    'breakpoint', 'memoryview', 'vars', 'globals', 'locals', 'dir',
}

BANNED_MODULES = {
    'os', 'sys', 'subprocess', 'socket', 'pathlib', 'shutil',
    'tempfile', 'ctypes', 'signal', 'resource', 'multiprocessing',
    'threading', 'asyncio', 'pickle', 'shelve', 'marshal',
    'importlib', 'builtins', 'types', 'gc',
}

BANNED_ATTRIBUTES = {
    '__globals__', '__builtins__', '__class__', '__bases__',
    '__subclasses__', '__import__', '__loader__', '__spec__',
    '__code__', '__func__', '__self__', '__dict__',
    'mro', '__reduce__', '__reduce_ex__',
}

MAX_CODE_LENGTH = 8000


def validate_code(source: str) -> list[str]:
    """
    Retourne une liste de violations. Liste vide = code accepté.
    """
    violations = []

    if len(source) > MAX_CODE_LENGTH:
        violations.append(f'Code trop long ({len(source)} caractères, maximum {MAX_CODE_LENGTH}).')
        return violations

    try:
        tree = ast.parse(source)
    except SyntaxError as e:
        violations.append(f'Erreur de syntaxe : {e}')
        return violations

    for node in ast.walk(tree):
        # Imports
        if isinstance(node, ast.Import):
            for alias in node.names:
                root = alias.name.split('.')[0]
                if root in BANNED_MODULES:
                    violations.append(f'Import interdit : {alias.name}')
                elif root not in SAFE_IMPORTS and alias.name not in SAFE_IMPORTS:
                    violations.append(f'Import non autorisé : {alias.name}. Modules autorisés : pandas, numpy, sklearn, matplotlib, seaborn, math, statistics, collections, itertools, functools, io, re, typing.')

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ''
            root = module.split('.')[0]
            if root in BANNED_MODULES:
                violations.append(f'Import interdit : from {module}')
            elif root not in SAFE_IMPORTS and module not in SAFE_IMPORTS:
                violations.append(f'Import non autorisé : from {module}. Modules autorisés : pandas, numpy, sklearn, matplotlib, seaborn et leurs sous-modules.')

        # Appels de fonctions dangereuses
        elif isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                if node.func.id in BANNED_BUILTINS:
                    violations.append(f'Appel interdit : {node.func.id}()')

        # Accès à des attributs dangereux
        elif isinstance(node, ast.Attribute):
            if node.attr in BANNED_ATTRIBUTES:
                violations.append(f'Accès interdit à l\'attribut : {node.attr}')

    return violations
