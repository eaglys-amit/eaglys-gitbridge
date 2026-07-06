#!/bin/bash
cd "$(dirname "$0")" && pandoc "USAGE.md" --pdf-engine=xelatex --toc --metadata-file=metadata.yaml -o GitBridge-Setup-Guide.pdf
