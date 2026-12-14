
import ast
from typing import Any


HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "options", "head", "websocket",
}


def analyze_python(source: str) -> dict[str, Any]:
    """Analyze Python FastAPI source using AST without executing it."""

    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        return {
            "language": "python",
            "valid_syntax": False,
            "syntax_error": {
                "message": exc.msg,
                "line": exc.lineno,
                "column": exc.offset,
            },
            "framework": None,
            "fastapi_detected": False,
            "app_instances": [],
            "router_instances": [],
            "routes": [],
            "imports": [],
            "function_count": 0,
            "class_count": 0,
            "deployment_ready": False,
            "issues": ["Python source contains a syntax error."],
        }

    imports = []
    fastapi_aliases = set()
    fastapi_module_aliases = set()
    app_instances = []
    router_instances = []
    routes = []

    function_count = 0
    class_count = 0

    # Identify FastAPI imports and aliases.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                imports.append(item.name)

                if item.name == "fastapi":
                    fastapi_module_aliases.add(
                        item.asname or "fastapi"
                    )

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.append(module)

            if module == "fastapi" or module.startswith("fastapi."):
                for item in node.names:
                    if item.name == "FastAPI":
                        fastapi_aliases.add(item.asname or item.name)

                    elif item.name == "APIRouter":
                        fastapi_aliases.add(item.asname or item.name)

    def is_fastapi_constructor(call: ast.Call) -> str | None:
        """Identify FastAPI or APIRouter constructor calls."""

        function = call.func

        if isinstance(function, ast.Name):
            if function.id in fastapi_aliases:
                return function.id

        if isinstance(function, ast.Attribute):
            if (
                isinstance(function.value, ast.Name)
                and function.value.id in fastapi_module_aliases
                and function.attr in {"FastAPI", "APIRouter"}
            ):
                return function.attr

        return None

    # Identify application and router instances.
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue

        value = node.value

        if not isinstance(value, ast.Call):
            continue

        constructor = is_fastapi_constructor(value)

        if constructor is None:
            continue

        targets = (
            node.targets
            if isinstance(node, ast.Assign)
            else [node.target]
        )

        for target in targets:
            if not isinstance(target, ast.Name):
                continue

            instance = {
                "name": target.id,
                "line": node.lineno,
            }

            if constructor == "FastAPI":
                app_instances.append(instance)
            else:
                router_instances.append(instance)

    valid_route_objects = {
        item["name"]
        for item in app_instances + router_instances
    }

    # Identify functions, classes and routes.
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function_count += 1

            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call):
                    continue

                target = decorator.func

                if not isinstance(target, ast.Attribute):
                    continue

                method = target.attr.lower()

                if method not in HTTP_METHODS:
                    continue

                if not isinstance(target.value, ast.Name):
                    continue

                router_name = target.value.id

                if router_name not in valid_route_objects:
                    continue

                path = None

                if decorator.args:
                    first_arg = decorator.args[0]

                    if (
                        isinstance(first_arg, ast.Constant)
                        and isinstance(first_arg.value, str)
                    ):
                        path = first_arg.value

                if path is None:
                    for keyword in decorator.keywords:
                        if (
                            keyword.arg == "path"
                            and isinstance(keyword.value, ast.Constant)
                            and isinstance(keyword.value.value, str)
                        ):
                            path = keyword.value.value

                routes.append({
                    "method": method.upper(),
                    "path": path,
                    "function": node.name,
                    "router": router_name,
                    "line": decorator.lineno,
                })

        elif isinstance(node, ast.ClassDef):
            class_count += 1

    fastapi_detected = bool(app_instances) and bool(
        fastapi_aliases or fastapi_module_aliases
    )

    issues = []

    if not fastapi_aliases and not fastapi_module_aliases:
        issues.append("FastAPI import was not detected.")

    if not app_instances:
        issues.append("No FastAPI application instance was detected.")

    if not routes:
        issues.append("No supported FastAPI HTTP routes were detected.")

    return {
        "language": "python",
        "valid_syntax": True,
        "syntax_error": None,
        "framework": "FastAPI" if fastapi_detected else None,
        "fastapi_detected": fastapi_detected,
        "app_instances": app_instances,
        "router_instances": router_instances,
        "routes": routes,
        "imports": sorted(set(imports)),
        "function_count": function_count,
        "class_count": class_count,
        "deployment_ready": (
            fastapi_detected
            and bool(routes)
        ),
        "issues": issues,
    }
