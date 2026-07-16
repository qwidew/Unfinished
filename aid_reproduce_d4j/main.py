#!/usr/bin/env python3
"""AID-D4J CLI"""
import argparse
import json
import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from . import data_loader, pipeline


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--bug", "-b", type=str, default=None)
    parser.add_argument("--list", "-l", action="store_true")
    parser.add_argument("--k", type=int, default=4)
    parser.add_argument("--inputs", "-n", type=int, default=20)
    parser.add_argument("--output", "-o", type=str, default=None)
    parser.add_argument("--server", action="store_true")
    args = parser.parse_args()

    if args.server:
        from .server import run_server
        run_server()
    elif args.list:
        for p in data_loader.list_problems():
            print(p)
    elif args.bug:
        result = pipeline.run_d4j(args.bug, k=args.k, n_inputs=args.inputs)
        if args.output and result:
            with open(args.output, "w") as f:
                json.dump(result, f, indent=2, ensure_ascii=False, default=str)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
