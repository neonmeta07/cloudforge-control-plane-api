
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
    constructors = {}
    module_aliases = set()

    # Track FastAPI constructors and their aliases.
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for item in node.names:
                imports.append(item.name)

                if item.name == "fastapi":
                    module_aliases.add(item.asname or "fastapi")

        elif isinstance(node, ast.ImportFrom):
            module = node.module or ""
            imports.append(module)

            if module == "fastapi" or module.startswith("fastapi."):
                for item in node.names:
                    if item.name in {"FastAPI", "APIRouter"}:
                        constructors[item.asname or item.name] = item.name

    def constructor_type(call: ast.Call) -> str | None:
        function = call.func

        if isinstance(function, ast.Name):
            return constructors.get(function.id)

        if isinstance(function, ast.Attribute):
            if (
                isinstance(function.value, ast.Name)
                and function.value.id in module_aliases
            ):
                if function.attr in {"FastAPI", "APIRouter"}:
                    return function.attr

        return None

    app_instances = []
    router_instances = []
    app_names = set()
    router_names = set()

    # Identify application and router instances.
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue

        value = node.value

        if not isinstance(value, ast.Call):
            continue

        kind = constructor_type(value)

        if kind is None:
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

            if kind == "FastAPI":
                app_instances.append(instance)
                app_names.add(target.id)
            else:
                router_instances.append(instance)
                router_names.add(target.id)

    # Recognize simple aliases such as api = app or users = router.
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue

        value = node.value

        if not isinstance(value, ast.Name):
            continue

        targets = (
            node.targets
            if isinstance(node, ast.Assign)
            else [node.target]
        )

        for target in targets:
            if not isinstance(target, ast.Name):
                continue

            if value.id in app_names:
                app_names.add(target.id)
            elif value.id in router_names:
                router_names.add(target.id)

    def string_value(node: ast.AST | None) -> str | None:
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            return node.value
        return None

    def get_path(call: ast.Call) -> str | None:
        if call.args:
            path = string_value(call.args[0])
            if path is not None:
                return path

        for keyword in call.keywords:
            if keyword.arg == "path":
                return string_value(keyword.value)

        return None

    def get_methods(call: ast.Call, default: list[str]) -> list[str]:
        for keyword in call.keywords:
            if keyword.arg == "methods" and isinstance(keyword.value, (ast.List, ast.Tuple, ast.Set)):
                methods = [
                    item.value.upper()
                    for item in keyword.value.elts
                    if isinstance(item, ast.Constant)
                    and isinstance(item.value, str)
                ]
                return methods or default

        return default

    function_count = 0
    class_count = 0
    routes = []
    router_inclusions = []

    # Detect function decorators and dynamic route registration.
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function_count += 1

            for decorator in node.decorator_list:
                if not isinstance(decorator, ast.Call):
                    continue

                target = decorator.func

                if not isinstance(target, ast.Attribute):
                    continue

                if not isinstance(target.value, ast.Name):
                    continue

                receiver = target.value.id
                method = target.attr.lower()

                if receiver not in app_names | router_names:
                    continue

                if method in HTTP_METHODS:
                    path = get_path(decorator)
                    methods = [method.upper()]

                elif method == "api_route":
                    path = get_path(decorator)
                    methods = get_methods(decorator, ["GET"])

                else:
                    continue

                for http_method in methods:
                    routes.append({
                        "method": http_method,
                        "path": path,
                        "function": node.name,
                        "router": receiver,
                        "line": decorator.lineno,
                    })

        elif isinstance(node, ast.ClassDef):
            class_count += 1

        elif isinstance(node, ast.Call):
            target = node.func

            if not isinstance(target, ast.Attribute):
                continue

            if not isinstance(target.value, ast.Name):
                continue

            receiver = target.value.id
            method = target.attr

            if receiver not in app_names | router_names:
                continue

            if method == "add_api_route":
                path = get_path(node)

                for http_method in get_methods(node, ["GET"]):
                    routes.append({
                        "method": http_method,
                        "path": path,
                        "function": None,
                        "router": receiver,
                        "line": node.lineno,
                    })

            elif method == "include_router" and receiver in app_names:
                if not node.args or not isinstance(node.args[0], ast.Name):
                    continue

                included_router = node.args[0].id
                prefix = ""

                for keyword in node.keywords:
                    if keyword.arg == "prefix":
                        prefix = string_value(keyword.value) or ""

                router_inclusions.append({
                    "router": included_router,
                    "prefix": prefix,
                })

    # Expand routes from routers included by the application.
    expanded_routes = list(routes)

    for inclusion in router_inclusions:
        router_name = inclusion["router"]
        prefix = inclusion["prefix"].rstrip("/")

        for route in routes:
            if route["router"] != router_name:
                continue

            path = route["path"]

            if path is None:
                combined_path = None
            else:
                combined_path = prefix + "/" + path.lstrip("/")
                if not combined_path:
                    combined_path = "/"

            expanded_routes.append({
                **route,
                "path": combined_path,
                "included_prefix": prefix,
            })

    fastapi_detected = bool(constructors or module_aliases) and bool(
        app_instances or router_instances
    )

    issues = []

    if not constructors and not module_aliases:
        issues.append("FastAPI import was not detected.")

    if not app_instances:
        issues.append("No FastAPI application instance was detected.")

    if not expanded_routes:
        issues.append("No supported FastAPI HTTP routes were detected.")

    return {
        "language": "python",
        "valid_syntax": True,
        "syntax_error": None,
        "framework": "FastAPI" if fastapi_detected else None,
        "fastapi_detected": fastapi_detected,
        "app_instances": app_instances,
        "router_instances": router_instances,
        "routes": expanded_routes,
        "imports": sorted(set(imports)),
        "function_count": function_count,
        "class_count": class_count,
        "deployment_ready": (
            fastapi_detected
            and bool(app_instances)
            and bool(expanded_routes)
        ),
        "issues": issues,
    }
