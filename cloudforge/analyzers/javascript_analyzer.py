
from typing import Any

import tree_sitter_javascript
from tree_sitter import Language, Parser


JAVASCRIPT_LANGUAGE = Language(tree_sitter_javascript.language())

HTTP_METHODS = {
    "get", "post", "put", "patch", "delete",
    "options", "head", "all",
}


def node_text(node, source_bytes: bytes) -> str:
    return source_bytes[node.start_byte:node.end_byte].decode("utf-8")


def walk(node):
    yield node
    for child in node.children:
        yield from walk(child)


def literal_path(node, source_bytes: bytes) -> str | None:
    """Return a statically known string or template-literal path."""
    if node is None:
        return None

    if node.type == "string":
        raw = node_text(node, source_bytes)
        return raw[1:-1]

    if node.type == "template_string":
        raw = node_text(node, source_bytes)
        if "${" not in raw:
            return raw[1:-1]

    return None


def analyze_javascript(source: str) -> dict[str, Any]:
    """Analyze Express JavaScript source using its AST, without execution."""

    source_bytes = source.encode("utf-8")
    parser = Parser(JAVASCRIPT_LANGUAGE)
    tree = parser.parse(source_bytes)
    root = tree.root_node

    syntax_errors = [
        {
            "type": node.type,
            "line": node.start_point.row + 1,
            "column": node.start_point.column + 1,
        }
        for node in walk(root)
        if node.type == "ERROR" or node.is_missing
    ]

    imports = []
    express_aliases = set()
    router_factory_aliases = set()
    app_instances = []
    router_instances = []
    routes = []

    # Detect ES module and CommonJS imports.
    for node in walk(root):
        if node.type == "import_statement":
            source_node = node.child_by_field_name("source")

            if not source_node:
                continue

            if node_text(source_node, source_bytes) not in {
                '"express"', "'express'"
            }:
                continue

            imports.append("express")

            for clause in node.named_children:
                if clause.type != "import_clause":
                    continue

                for imported in clause.named_children:
                    if imported.type == "identifier":
                        express_aliases.add(
                            node_text(imported, source_bytes)
                        )

                    elif imported.type == "namespace_import":
                        for item in imported.named_children:
                            if item.type == "identifier":
                                express_aliases.add(
                                    node_text(item, source_bytes)
                                )

                    elif imported.type == "named_imports":
                        for specifier in imported.named_children:
                            if specifier.type != "import_specifier":
                                continue

                            original = specifier.child_by_field_name("name")
                            alias = specifier.child_by_field_name("alias")
                            imported_name = (
                                node_text(alias or original, source_bytes)
                                if original
                                else None
                            )

                            if original and node_text(
                                original, source_bytes
                            ) == "Router":
                                router_factory_aliases.add(
                                    imported_name or "Router"
                                )

        elif node.type == "call_expression":
            function = node.child_by_field_name("function")
            arguments = node.child_by_field_name("arguments")

            if (
                function
                and function.type == "identifier"
                and node_text(function, source_bytes) == "require"
                and arguments
                and arguments.named_children
            ):
                first_arg = arguments.named_children[0]

                if (
                    first_arg.type == "string"
                    and node_text(first_arg, source_bytes)
                    in {'"express"', "'express'"}
                ):
                    imports.append("express")

    # Find CommonJS variables assigned from require("express").
    for node in walk(root):
        if node.type != "variable_declarator":
            continue

        name_node = node.child_by_field_name("name")
        value_node = node.child_by_field_name("value")

        if (
            not name_node
            or not value_node
            or value_node.type != "call_expression"
        ):
            continue

        function = value_node.child_by_field_name("function")
        arguments = value_node.child_by_field_name("arguments")

        if (
            function
            and function.type == "identifier"
            and node_text(function, source_bytes) == "require"
            and arguments
            and arguments.named_children
        ):
            first_arg = arguments.named_children[0]

            if (
                first_arg.type == "string"
                and node_text(first_arg, source_bytes)
                in {'"express"', "'express'"}
            ):
                express_aliases.add(
                    node_text(name_node, source_bytes)
                )

    # Identify Express applications and routers.
    for node in walk(root):
        if node.type != "variable_declarator":
            continue

        name_node = node.child_by_field_name("name")
        value_node = node.child_by_field_name("value")

        if (
            not name_node
            or not value_node
            or value_node.type != "call_expression"
        ):
            continue

        function = value_node.child_by_field_name("function")

        if not function:
            continue

        variable_name = node_text(name_node, source_bytes)

        is_app = (
            function.type == "identifier"
            and node_text(function, source_bytes) in express_aliases
        )

        is_router = (
            function.type == "identifier"
            and node_text(function, source_bytes)
            in router_factory_aliases
        )

        if function.type == "member_expression":
            object_node = function.child_by_field_name("object")
            property_node = function.child_by_field_name("property")

            is_router = (
                object_node is not None
                and property_node is not None
                and node_text(object_node, source_bytes) in express_aliases
                and node_text(property_node, source_bytes) == "Router"
            )

        if is_app:
            app_instances.append({
                "name": variable_name,
                "line": node.start_point.row + 1,
            })
        elif is_router:
            router_instances.append({
                "name": variable_name,
                "line": node.start_point.row + 1,
            })

    valid_route_objects = {
        item["name"]
        for item in app_instances + router_instances
    }

    # Resolve the base Express object and path of a chained route call.
    def chained_route_context(node):
        if node.type != "call_expression":
            return None

        function = node.child_by_field_name("function")

        if not function or function.type != "member_expression":
            return None

        object_node = function.child_by_field_name("object")
        property_node = function.child_by_field_name("property")

        if not object_node or not property_node:
            return None

        method = node_text(property_node, source_bytes).lower()

        if method == "route" and object_node.type == "identifier":
            owner = node_text(object_node, source_bytes)

            if owner not in valid_route_objects:
                return None

            arguments = node.child_by_field_name("arguments")
            path = (
                literal_path(arguments.named_children[0], source_bytes)
                if arguments and arguments.named_children
                else None
            )
            return owner, path

        if method in HTTP_METHODS:
            return chained_route_context(object_node)

        return None

    # Detect direct routes and chained app.route(...).get(...).post(...) routes.
    for node in walk(root):
        if node.type != "call_expression":
            continue

        function = node.child_by_field_name("function")
        arguments = node.child_by_field_name("arguments")

        if not function or function.type != "member_expression":
            continue

        object_node = function.child_by_field_name("object")
        property_node = function.child_by_field_name("property")

        if not object_node or not property_node:
            continue

        method = node_text(property_node, source_bytes).lower()

        if method not in HTTP_METHODS:
            continue

        object_name = None
        path = None

        if object_node.type == "identifier":
            object_name = node_text(object_node, source_bytes)

            if object_name not in valid_route_objects:
                continue

            if arguments and arguments.named_children:
                path = literal_path(
                    arguments.named_children[0], source_bytes
                )
        else:
            context = chained_route_context(object_node)

            if context is None:
                continue

            object_name, path = context

        routes.append({
            "method": method.upper(),
            "path": path,
            "router": object_name,
            "line": node.start_point.row + 1,
        })

    # Resolve app.use("/prefix", router) mounts.
    mounts = []

    for node in walk(root):
        if node.type != "call_expression":
            continue

        function = node.child_by_field_name("function")
        arguments = node.child_by_field_name("arguments")

        if (
            not function
            or function.type != "member_expression"
            or not arguments
            or len(arguments.named_children) < 2
        ):
            continue

        object_node = function.child_by_field_name("object")
        property_node = function.child_by_field_name("property")

        if not object_node or not property_node:
            continue

        owner = node_text(object_node, source_bytes)
        method = node_text(property_node, source_bytes)

        if (
            owner not in {item["name"] for item in app_instances}
            or method != "use"
        ):
            continue

        prefix = literal_path(
            arguments.named_children[0], source_bytes
        )
        router_node = arguments.named_children[1]

        if router_node.type != "identifier":
            continue

        router_name = node_text(router_node, source_bytes)

        if prefix is not None and router_name in {
            item["name"] for item in router_instances
        }:
            mounts.append((router_name, prefix))

    # Add effective mounted paths while preserving local router paths.
    local_routes = list(routes)

    for router_name, prefix in mounts:
        for route in local_routes:
            if route["router"] != router_name or route["path"] is None:
                continue

            mounted_path = (
                prefix.rstrip("/") + "/" + route["path"].lstrip("/")
            )

            if not mounted_path:
                mounted_path = "/"

            routes.append({
                **route,
                "path": mounted_path,
            })

    # Remove duplicate route records.
    unique_routes = []
    seen_routes = set()

    for route in routes:
        key = (
            route["method"],
            route["path"],
            route["router"],
            route["line"],
        )

        if key not in seen_routes:
            seen_routes.add(key)
            unique_routes.append(route)

    routes = unique_routes
    reachable_route_objects = {
        item["name"] for item in app_instances
    }
    reachable_route_objects.update(
        router_name for router_name, _ in mounts
    )

    has_reachable_routes = any(
        route["router"] in reachable_route_objects
        for route in routes
    )

    express_detected = bool(
        imports
        and express_aliases.union(router_factory_aliases)
        and (app_instances or router_instances)
    )

    issues = []

    if not imports:
        issues.append(
            "Express import or require statement was not detected."
        )

    if not app_instances:
        issues.append("No Express application instance was detected.")

    if not routes:
        issues.append("No supported Express HTTP routes were detected.")

    return {
        "language": "javascript",
        "valid_syntax": not root.has_error,
        "syntax_errors": syntax_errors,
        "framework": "Express" if express_detected else None,
        "express_detected": express_detected,
        "app_instances": app_instances,
        "router_instances": router_instances,
        "routes": routes,
        "imports": sorted(set(imports)),
        "deployment_ready": (
            express_detected
            and bool(app_instances)
            and has_reachable_routes
            and not root.has_error
        ),
        "issues": issues,
    }
