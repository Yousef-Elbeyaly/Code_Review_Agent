import ast

class CodeAnalyzer():

    def __init__(self, code: str):
        self.code = code
        self.tree = None

    def analyze(self):

        if not self.code or not self.code.strip():
            return False, "Empty string"
        
        try:
            self.tree = ast.parse(self.code)
            return True, "Syntax is valid"
        
        except SyntaxError as e:
            return False, f"SyntaxError at line {e.lineno}: {e.msg}"

    def check_security(self) -> list[str]:

        if self.tree is None:
            is_valid, message = self.analyze()
            if not is_valid:
                return [message]

        issues = []
        forbidden_func = ["exec", "eval", "compile"]
        forbidden_imp = ["os", "subprocess", "shutil"]

        for node in ast.walk(self.tree):

            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    if node.func.id in forbidden_func:
                        issues.append(f"Using forbidden Function: {node.func.id}")
                elif isinstance(node.func, ast.Attribute):
                    if node.func.attr in forbidden_func:
                        issues.append(f"Using forbidden Function: {node.func.attr}")
            elif isinstance(node, ast.Import):
                for alias in node.names:
                    if alias.name in forbidden_imp:
                        issues.append(f"Forbidden Import: {alias.name}")

            elif isinstance(node, ast.ImportFrom):
                if node.module is not None and node.module.split(".")[0] in forbidden_imp:
                    issues.append(f"Forbidden Import: {node.module.split('.')[0]}")

        return issues
    