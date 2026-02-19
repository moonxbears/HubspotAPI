"""
PyHubspot.main
==============

Two entry points:

- main()          → CLI entry point (used by `hub`)
- python_entry()  → Python-executable entry point (used by `hubx`)

Both currently run the same logic, but python_entry() can diverge later.
"""

import argparse
import sys

from PyHubspot.command.query import Query
from PyHubspot.command.query_engine import QueryEngine
from PyHubspot.command.exporters import export_results
from PyHubspot.command.output import print_output
from PyHubspot.command.metadata import Metadata
from PyHubspot.client import HubSpotClient
from PyHubspot.command.postfilter import PostFilterEngine
from PyHubspot.config import DEBUGGER_MODE
# ---------------------------------------------------------------------------
# SHARED IMPLEMENTATION
# ---------------------------------------------------------------------------

def run_cli():
    """
    The full CLI implementation.
    Both entry points call this for now.
    Later, python_entry() can diverge without touching the CLI.
    """

    parser = argparse.ArgumentParser(
        prog="hub",
        description="HubSpot CRM Query CLI — SQL-like querying for HubSpot objects.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    subparsers = parser.add_subparsers(
        dest="command",
        required=True,
        help="Available commands"
    )

    # ----------------------------------------------------------------------
    # QUERY
    # ----------------------------------------------------------------------
    query_cmd = subparsers.add_parser(
        "query",
        help="Run a HubSpot query and print results.",
        description="""
Execute a HubSpot query and print results in a formatted table.
""",
        formatter_class=argparse.RawTextHelpFormatter
    )

    query_cmd.add_argument("query_string")
    query_cmd.add_argument("--out", help="Export results to a file (csv, json, ndjson).")
    
    query_cmd.add_argument("--like", action="append", help="SQL-like substring filter")
    query_cmd.add_argument("--ilike", action="append", help="Case-insensitive LIKE filter")
    query_cmd.add_argument("--regex", action="append", help="Regex filter")
    query_cmd.add_argument("--py", action="append", help="Python expression filter")
    query_cmd.add_argument("--post-filter", action="append", help="Advanced boolean filter expression")

    # ----------------------------------------------------------------------
    # EXPORT
    # ----------------------------------------------------------------------
    export_cmd = subparsers.add_parser(
        "export",
        help="Run a HubSpot query and export results to a file.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    export_cmd.add_argument("query_string")
    export_cmd.add_argument("output_path", default="./output-results.csv")

    export_cmd.add_argument("--like", action="append", help="SQL-like substring filter")
    export_cmd.add_argument("--ilike", action="append", help="Case-insensitive LIKE filter")
    export_cmd.add_argument("--regex", action="append", help="Regex filter")
    export_cmd.add_argument("--py", action="append", help="Python expression filter")
    export_cmd.add_argument("--post-filter", action="append", help="Advanced boolean filter expression")


    # ----------------------------------------------------------------------
    # DESCRIBE
    # ----------------------------------------------------------------------
    describe_cmd = subparsers.add_parser(
        "describe",
        help="Show high-level metadata for an object.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    describe_cmd.add_argument("object_type")

    # ----------------------------------------------------------------------
    # SCHEMA
    # ----------------------------------------------------------------------
    schema_cmd = subparsers.add_parser(
        "schema",
        help="Show full schema for an object.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    schema_cmd.add_argument("object_type")

    # ----------------------------------------------------------------------
    # REPL
    # ----------------------------------------------------------------------
    repl_cmd = subparsers.add_parser(
        "repl",
        help="Start an interactive HubSpot query shell.",
        formatter_class=argparse.RawTextHelpFormatter
    )

    # ----------------------------------------------------------------------
    # DISPATCH
    # ----------------------------------------------------------------------

    args = parser.parse_args()
    if DEBUGGER_MODE:
        print(args)

    client = HubSpotClient()
    engine = QueryEngine(client)
    qparser = Query()
    meta = Metadata()

    if args.command == "query":
        parsed = qparser.parse(args.query_string)
        results = engine.execute(parsed)

        # Apply post-filters
        post = PostFilterEngine(
            like=args.like,
            ilike=args.ilike,
            regex=args.regex,
            py=args.py,
            expr=args.post_filter,
        )
        results = post.apply(results)

        if args.out:
            export_results(results, args.out)
            print(f"Exported {len(results)} rows → {args.out}")
        else:
            print_output(results)
        return


    if args.command == "export":
        parsed = qparser.parse(args.query_string)
        parsed["limit"] = None  # fetch ALL pages

        results = engine.execute(parsed)

        # Apply post-filters
        post = PostFilterEngine(
            like=args.like,
            ilike=args.ilike,
            regex=args.regex,
            py=args.py,
            expr=args.post_filter,
        )
        results = post.apply(results)
        export_results(results, args.output_path)
        print(f"Exported {len(results)} rows → {args.output_path}")
        return



    if args.command == "describe":
        info = meta.describe(args.object_type)
        print_output([info], format="json")
        return

    if args.command == "schema":
        info = meta.schema(args.object_type)
        print_output([info], format="json")
        return

    if args.command == "repl":
        print("HubSpot Query REPL — type :help for commands, :exit to quit.\n")

        while True:
            try:
                line = input("hub> ").strip()
            except EOFError:
                break

            if not line:
                continue

            if line == ":exit":
                break

            if line == ":help":
                print("""
REPL Commands:
    :help       Show this help message
    :exit       Quit the REPL
    Any query   Execute immediately
""")
                continue

            parsed = qparser.parse(line)
            results = engine.execute(parsed)
            print_output(results)

        return


# ---------------------------------------------------------------------------
# ENTRY POINTS
# ---------------------------------------------------------------------------

def main():
    """
    CLI entry point.
    This is what runs when the user types `hub`.
    """
    run_cli()


def python_entry():
    """
    Python-executable entry point.
    Currently identical to main(), but can diverge later.
    """
    run_cli()


# ---------------------------------------------------------------------------
# DIRECT EXECUTION
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    main()
