#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""Sandbox entrypoint: hand the judge sheet to /output/entry.png."""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")


def main():
    shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), OUT)
    print(OUT)


if __name__ == "__main__":
    main()
