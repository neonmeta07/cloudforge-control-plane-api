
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


def analyze_javascript(source: str) -> dict[str, Any]:
    """Analyze Express JavaScript source without executing it."""

    source_bytes = source.encode("utf-8")

    # Create a parser per call to avoid sharing mutable parser state.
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
    app_instances = []
    router_instances = []
    routes = []

    # Detect ES module and CommonJS imports.
    for node in walk(root):
        if node.type == "import_statement":
            source_node = node.child_by_field_name("source")

            if (
                source_node
                and node_text(source_node, source_bytes)
                in {'"express"', "'express'"}
            ):
                imports.append("express")

                for child in walk(node):
                    if child.type == "import_clause":
                        for imported in child.named_children:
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

    # Find variables assigned from require("express").
    for node in walk(root):
        if node.type != "variable_declarator":
            continue

        name_node = node.child_by_field_name("name")
        value_node = node.child_by_field_name("value")

        if not name_node or not value_node:
            continue

        if value_node.type != "call_expression":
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

        if not name_node or not value_node:
            continue

        if value_node.type != "call_expression":
            continue

        function = value_node.child_by_field_name("function")

        if not function:
            continue

        variable_name = node_text(name_node, source_bytes)

        is_app = (
            function.type == "identifier"
            and node_text(function, source_bytes) in express_aliases
        )

        is_router = False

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

    # Detect routes registered on known Express objects.
    valid_route_objects = {
        item["name"]
        for item in app_instances + router_instances
    }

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

        object_name = node_text(object_node, source_bytes)
        method = node_text(property_node, source_bytes).lower()

        if (
            object_name not in valid_route_objects
            or method not in HTTP_METHODS
        ):
            continue

        path = None

        if arguments and arguments.named_children:
            first_argument = arguments.named_children[0]

            if first_argument.type == "string":
                raw_path = node_text(first_argument, source_bytes)
                path = raw_path[1:-1]

            elif first_argument.type == "template_string":
                raw_path = node_text(first_argument, source_bytes)

                if "${" not in raw_path:
                    path = raw_path[1:-1]

        routes.append({
            "method": method.upper(),
            "path": path,
            "router": object_name,
            "line": node.start_point.row + 1,
        })

    express_detected = bool(imports and express_aliases and (
        app_instances or router_instances
    ))

    issues = []

    if not imports:
        issues.append("Express import or require statement was not detected.")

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
            and bool(routes)
            and not root.has_error
        ),
        "issues": issues,
    }
