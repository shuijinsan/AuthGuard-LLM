import ast


ROUTE_METHODS = {"route", "get", "post", "put", "patch", "delete"}
AUTH_CALLS = {"hmac.new", "hmac.compare_digest"}


def extract_features(code):
    """静态提取 Python 源码特征，行号从 1 开始。"""
    tree = ast.parse(code)
    features = []

    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            features.append((node.lineno, "函数", node.name))

            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call):
                    continue
                target = decorator.func
                if not isinstance(target, ast.Attribute) or target.attr not in ROUTE_METHODS:
                    continue
                if not decorator.args:
                    continue

                path = decorator.args[0]
                if isinstance(path, ast.Constant) and isinstance(path.value, str):
                    detail = f"{ast.unparse(target)}({path.value!r}) → {node.name}"
                    features.append((decorator.lineno, "路由装饰器", detail))

        elif isinstance(node, ast.Call):
            name = ast.unparse(node.func)
            if name in AUTH_CALLS:
                features.append((node.lineno, "认证相关调用", name))

    return sorted(features)
