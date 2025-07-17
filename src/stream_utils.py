"""
src/stream_utils.py
"""

import io
import json
import zstandard
from typing import Iterator, Dict, Any


def stream_zst_json(file_path: str) -> Iterator[Dict[str, Any]]:
    """
    Stream JSON objects from a Zstandard-compressed Reddit dump (.zst) file.

    Opens the file in binary mode, wraps it in a Zstd stream reader,
    decodes UTF-8 lines, and yields one JSON object (dict) per line.

    Parameters
    ----------
    file_path : str
        Path to the .zst file containing newline-delimited JSON.

    Yields
    ------
    Dict[str, Any]
        One JSON-decoded record per line.
    """
    # Open compressed file
    with open(file_path, 'rb') as compressed_file:
        dctx = zstandard.ZstdDecompressor()
        with dctx.stream_reader(compressed_file) as reader:
            # Wrap binary reader into text stream for line iteration
            text_stream = io.TextIOWrapper(reader, encoding='utf-8', errors='replace')
            for line in text_stream:
                line = line.strip()
                if not line:
                    continue
                try:
                    record = json.loads(line)
                except json.JSONDecodeError:
                    # Skip invalid JSON lines
                    continue
                yield record
