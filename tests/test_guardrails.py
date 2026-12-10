from guardrails import CodeAnalyzer


def test_empty_code():
    invalid_code = ""
    analyzer = CodeAnalyzer(invalid_code)
    is_valid, message = analyzer.analyze()
    assert not is_valid
    assert "Empty string" in message

def test_invalid_code():
    invalid_code = "def foo(:\n    pass"
    analyzer = CodeAnalyzer(invalid_code)
    is_valid, message = analyzer.analyze()
    assert not is_valid
    assert "SyntaxError" in message

def test_ensecure_import_code():
    ensecure_code = "import os"
    analyzer = CodeAnalyzer(ensecure_code)
    issues = analyzer.check_security()
    assert any("Forbidden Import" in issue for issue in issues)

def test_ensecure_func_code():
    ensecure_code = "db.exec(delete_product())"
    analyzer = CodeAnalyzer(ensecure_code)
    issues = analyzer.check_security()
    assert any("Using forbidden Function" in issue for issue in issues)

def test_valid_code():
    ensecure_code = """from typing import Optional
print('Hello World')"""
    analyzer = CodeAnalyzer(ensecure_code)
    is_valid, message = analyzer.analyze()
    issues = analyzer.check_security()

    assert len(issues) == 0
    assert is_valid
    assert "Syntax is valid" in message