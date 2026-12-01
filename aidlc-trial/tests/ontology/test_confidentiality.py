"""Confidentiality and dependency boundaries: cicd checks 43 and 45-48.

`DC-1` holds on DISCIPLINE — no check detects real PHI or PII introduced by hand, and
all three mechanical enforcement options were declined upstream. What these checks close
is the narrower, checkable property: the ROUTES by which external data could enter or
leave
the graph. Materialisation from `synthetic-data`'s records is the only way in.

TWO OF THESE ARE HEURISTICS AND SAY SO. A plain AST scan catches a literal argument, not
a variable one; deciding whether a variable reaching `Graph.parse` holds a package
resource or a remote URL needs data-flow analysis, which is disproportionate here. What
actually closes the residual risk is structural, and `cicd-pipeline` A6 records it: the
shapes file is the only thing this unit parses, it is loaded through
`importlib.resources`, and check 48 independently bars every network import — so a URL
could not be fetched even if one were constructed.
"""

from __future__ import annotations

import ast

from meaninggate.ontology.materialise import materialise
from meaninggate.synthetic_data.violations import ViolationInjector
from tests.ontology._support import (
    REPO_ROOT,
    SMALL_WORLD_CLAIMS,
    parse,
    unit_module_paths,
)

# Graph stores and servers. None may be importable from this unit (`NFR9.1`): the graph
# is
# in-process, and `LC-2`'s clean-clone run fails the moment a service is required.
GRAPH_STORE_PACKAGES = frozenset(
    {
        "SPARQLWrapper",
        "neo4j",
        "py2neo",
        "gremlin_python",
        "rdflib_sqlalchemy",
        "oxrdflib",
    }
)

# SDKs, credential paths and network stacks (`NFR13.2`, `NFR12.2`). The everyday suite
# must run with no credentials, no network and no spend.
NETWORK_PACKAGES = frozenset(
    {"boto3", "botocore", "socket", "urllib", "requests", "http", "httpx", "ftplib"}
)

URL_SCHEMES = ("http://", "https://", "ftp://", "file://")

# Every scan below walks this set. A walk that resolves nothing passes trivially, which
# is how a boundary assertion becomes decoration — `synthetic-data` hit exactly that and
# had to retrofit a sanity assertion. This unit asserts the floor up front instead.
MODULE_COUNT_FLOOR = 6


def _scanned_modules() -> tuple[tuple[str, ast.Module], ...]:
    """The unit's modules with their parsed trees, plus the non-vacuity floor."""
    scanned = tuple((path.name, parse(path)) for path in unit_module_paths())
    assert len(scanned) >= MODULE_COUNT_FLOOR, (
        f"the module walk resolved only {[name for name, _ in scanned]}; every scan in "
        "this file would pass vacuously"
    )
    return scanned


def _imported_roots(tree: ast.Module) -> set[str]:
    """Top-level package names imported anywhere, including inside functions."""
    roots: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                roots.add(alias.name.split(".")[0])
        elif isinstance(node, ast.ImportFrom) and node.module:
            roots.add(node.module.split(".")[0])
    return roots


def test_no_graph_store_client_is_importable() -> None:
    """Check 43, `NFR9.1`, `AC7.3.6`. In-process only; nothing to install or start."""
    offenders: list[str] = []
    for name, tree in _scanned_modules():
        for root in _imported_roots(tree) & GRAPH_STORE_PACKAGES:
            offenders.append(f"{name} imports {root}")
    assert not offenders, f"graph-store clients on this unit's path: {offenders}"

    # And none is a declared dependency either, so no future module could reach one.
    requirements = (REPO_ROOT / "requirements.txt").read_text(encoding="utf-8").lower()
    declared = [
        package
        for package in GRAPH_STORE_PACKAGES
        if f"\n{package.lower()}==" in f"\n{requirements}"
    ]
    assert not declared, f"graph-store clients pinned in requirements.txt: {declared}"


def test_no_sdk_credential_or_network_import() -> None:
    """Check 48, `NFR13.2`. The gate's tests need no credentials, network or spend.

    Trivially true today, and worth asserting precisely because the trivial case is
    where an accidental import would hide. `rdflib` WILL resolve a URL if handed one, so
    the
    absence of a network stack is what makes check 45's heuristic sufficient.
    """
    offenders: list[str] = []
    for name, tree in _scanned_modules():
        for root in _imported_roots(tree) & NETWORK_PACKAGES:
            offenders.append(f"{name} imports {root}")
    assert not offenders, f"network or SDK imports in this unit: {offenders}"


def test_no_url_literal_reaches_graph_parse() -> None:
    """Check 45, `NFR12.2`. HEURISTIC — see the module docstring and `cicd-pipeline` A6.

    Catches a URL string literal. Does NOT and cannot decide whether a variable argument
    holds a remote path; that needs data-flow analysis. The structural guarantee is what
    closes the gap: the shapes file is the only thing parsed and it comes from
    `importlib.resources`.
    """
    offenders: list[str] = []
    seen_any_url_literal = False
    for name, tree in _scanned_modules():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Constant) or not isinstance(node.value, str):
                continue
            if node.value.startswith(URL_SCHEMES):
                # The ontology's own IRI base and the W3C namespaces are IRIs used as
                # identifiers, never fetched. Only a literal passed to a loader matters,
                # and none is: this asserts no literal is a fetchable non-namespace URL.
                seen_any_url_literal = True
                if "meaninggate.example" in node.value or "w3.org" in node.value:
                    continue
                offenders.append(f"{name}:{node.lineno} {node.value[:60]}")
    assert not offenders, (
        f"URL literals that are neither the ontology namespace nor a W3C vocabulary: "
        f"{offenders}"
    )
    # The allowlist is the whole substance of this check, so it must be reached.
    # Measured: exactly one URL literal exists in the unit, the ontology's own IRI
    # base. If a refactor moved it, a green result here would mean the scan matched
    # nothing at all.
    assert seen_any_url_literal, (
        "the scan found no URL literal whatsoever, so its allowlist was never "
        "exercised and a fetchable literal elsewhere would not have been distinguished"
    )


def test_the_shapes_file_is_loaded_as_a_package_resource() -> None:
    """Check 45's structural half, which is what actually closes the risk.

    Asserts the loader goes through `importlib.resources` rather than a path or a URL —
    and that it works from an arbitrary working directory, which is what `LC-2`'s
    clean-clone run needs.
    """
    gate_source = (REPO_ROOT / "meaninggate" / "ontology" / "gate.py").read_text(
        encoding="utf-8"
    )
    assert "from importlib.resources import files" in gate_source
    assert "files(__package__)" in gate_source

    from meaninggate.ontology.gate import load_shapes_text

    text = load_shapes_text()
    assert "sh:NodeShape" in text
    assert len(text) > 500


def test_no_module_opens_a_file_for_writing() -> None:
    """Check 46, `NFR12.3`. HEURISTIC, literal modes and explicit destinations only.

    The graph lives in memory for the life of the process and is never persisted. This
    unit writes no file at all, a stronger position than `synthetic-data`'s — it has
    a disposable warehouse file; this one has nothing.
    """
    offenders: list[str] = []
    for module_name, tree in _scanned_modules():
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            func = node.func
            name = (
                func.attr
                if isinstance(func, ast.Attribute)
                else getattr(func, "id", "")
            )
            if name == "open":
                for argument in node.args[1:]:
                    if isinstance(argument, ast.Constant) and isinstance(
                        argument.value, str
                    ):
                        if any(mode in argument.value for mode in ("w", "a", "x", "+")):
                            offenders.append(
                                f"{module_name}:{node.lineno} "
                                f"open(..., {argument.value!r})"
                            )
            if name == "serialize":
                for keyword in node.keywords:
                    if keyword.arg == "destination":
                        offenders.append(
                            f"{module_name}:{node.lineno} serialize(destination=...)"
                        )
    assert not offenders, f"write-mode file operations in this unit: {offenders}"


def test_quoted_policy_text_traces_to_a_generated_document() -> None:
    """Check 47, `NFR12.4`.

    Quoted policy text comes from a generated `MedicalPolicyDocumentRecord`. Because
    materialisation is the single entry point, the only document text reachable by the
    traversal is text the generator produced — a real payor document has no route in.
    """
    from meaninggate.ontology import model
    from meaninggate.ontology.terms import PolicyIdentifier
    from meaninggate.ontology.traversal import PolicySubject, SemanticGraphTraversal

    world = ViolationInjector().clean_world(7, claim_count=SMALL_WORLD_CLAIMS)
    graph = materialise(world)
    generated_bodies = {
        document.body_text for document in world.medical_policy_documents
    }

    # Every document body in the graph came from the generator.
    for _, _, body in graph.triples((None, model.DOCUMENT_BODY, None)):
        assert str(body) in generated_bodies

    # And the citation's span is a substring of one of them.
    policy = world.utilization_management_policies[0]
    citation = SemanticGraphTraversal(graph).resolve_policy_citation(
        PolicySubject(
            PolicyIdentifier(policy.utilization_management_policy_identifier), None
        )
    )
    assert any(citation.quoted_span in body for body in generated_bodies)


def test_materialisation_is_the_only_route_into_the_graph() -> None:
    """`NFR12.1`'s narrower checkable claim.

    `DC-1` itself holds on DISCIPLINE — all three mechanical enforcement options were
    declined upstream, and no check detects hand-entered PHI. What IS checkable is that
    materialisation reads generated records and nothing else: `materialise()` is the
    single entry point, it takes a `GeneratedWorld` and no path, and it opens no file.
    Combined with checks 45, 46 and 48 that closes every route external data could take.
    """
    import inspect

    path = REPO_ROOT / "meaninggate" / "ontology" / "materialise.py"
    tree = parse(path)

    # Its only data source is the generator's own records.
    roots = _imported_roots(tree)
    assert "meaninggate" in roots
    assert not (roots & NETWORK_PACKAGES)
    assert not (roots & GRAPH_STORE_PACKAGES)

    # No file is read either: the graph is built entirely from in-memory records.
    readers = [
        node.lineno
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and (
            getattr(node.func, "id", "") == "open"
            or getattr(node.func, "attr", "") in {"open", "read_text", "read_bytes"}
        )
    ]
    assert not readers, f"materialise.py performs file I/O at lines {readers}"

    # And the signature admits a world, never a path or a URL — so there is no parameter
    # through which external data could be handed in.
    parameters = inspect.signature(materialise).parameters
    assert list(parameters) == ["world"]
