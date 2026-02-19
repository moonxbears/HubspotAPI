"""
HubSpot CLI
===========

A command-line interface for interacting with HubSpot CRM using a
custom query language, batch import/export, object metadata, and associations.

Commands
--------

query "<query>"
    Executes a custom query.
    Example:
        hs query "
        FROM contacts
        SELECT firstname, lastname
        WHERE email = 'test@example.com'
        LIMIT 10
        "

export <objectType> <csvPath>
    Exports all records of an object to CSV.

import <objectType> <csvPath>
    Imports records from CSV (create/update).

describe <objectType>
    Shows metadata for an object.

objects
    Lists all CRM objects.

associate <fromType> <fromId> <toType> <toId> <associationType>
    Creates an association between two objects.

Options
-------
--format table|json|csv
    Controls output format.
"""

import argparse
from client import HubSpotClient
from command.query import Query
from command.query_engine import QueryEngine
from command.batch import HubSpotBatch
from command.describe import Describe
from command.objects import Objects
from command.associations import Associations
from command.output import print_output
from command.repl import start_repl


def main():
    parser = argparse.ArgumentParser(description="HubSpot CLI")
    parser.add_argument("action")
    parser.add_argument("arg1", nargs="?")
    parser.add_argument("arg2", nargs="?")
    parser.add_argument("arg3", nargs="?")
    parser.add_argument("arg4", nargs="?")
    parser.add_argument("arg5", nargs="?")
    parser.add_argument("--format", default="table")
    args = parser.parse_args()

    if args.action == "query":
        q = Query()
        client = HubSpotClient() # or however you instantiate your client 
        engine = QueryEngine(client)
        parsed = q.parse(args.arg1)
        result = engine.execute(parsed)
        print_output(result, args.format)

    elif args.action == "export":
        batch = HubSpotBatch()
        result = batch.export_to_csv(args.arg1, args.arg2)
        print(result)

    elif args.action == "import":
        batch = HubSpotBatch()
        result = batch.import_from_csv(args.arg1, args.arg2)
        print(result)

    elif args.action == "describe":
        d = Describe()
        result = d.describe(args.arg1)
        print_output(result, args.format)

    elif args.action == "objects":
        o = Objects()
        result = o.list_objects()
        print_output(result, args.format)

    elif args.action == "associate":
        a = Associations()
        result = a.associate(args.arg1, args.arg2, args.arg3, args.arg4, args.arg5)
        print(result)

    elif args.action == "shell":
        start_repl()


if __name__ == "__main__":
    main()
