#!/usr/bin/env python3
"""Relay public WikiText-2 raw rows as UTF-8, without training or tokenization."""
import argparse, json, os, shutil, subprocess, sys, time, urllib.parse, urllib.request
from hashlib import sha256
from pathlib import Path

HUB = "https://huggingface.co/api/datasets/Salesforce/wikitext"
API = "https://datasets-server.huggingface.co/rows"
DATASET = "Salesforce/wikitext"
CONFIG = "wikitext-2-raw-v1"

def fetch(url):
    curl = shutil.which("curl")
    if curl:
        return json.loads(subprocess.check_output([curl, "-fsSL", "--connect-timeout", "7", "--max-time", "14", "--retry", "2", "--retry-max-time", "35", "--", url]))
    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=15) as response:
                return json.load(response)
        except (OSError, ValueError):
            if attempt == 2:
                raise
            time.sleep(1 << attempt)

def chunks(split, limit, cache=None):
    offset, remaining = 0, limit
    while remaining:
        params = dict(dataset=DATASET, config=CONFIG, split=split, offset=offset, length=100)
        page = (json.loads((cache / f"{split}-{offset}.json").read_text())
                if cache else fetch(API + "?" + urllib.parse.urlencode(params)))
        if page.get("partial"):
            raise ValueError("Dataset Viewer returned a partial split")
        rows = page["rows"]
        if not rows:
            break
        for item in rows:
            if item["row_idx"] != offset or "text" in item.get("truncated_cells", []):
                raise ValueError(f"Unexpected or truncated row at {offset}")
            offset += 1
            b = item["row"]["text"].encode("utf-8")[:remaining]
            if b:
                yield b
                remaining -= len(b)
            if not remaining:
                break
    if remaining:
        raise ValueError(f"Only got {limit - remaining} of {limit} bytes for {split}")

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("train", "validation", "test"))
    parser.add_argument("--bytes", type=int, required=True)
    parser.add_argument("--output", default="-")
    parser.add_argument("--receipt", type=Path)
    parser.add_argument("--rows-cache", type=Path, help="replay previously fetched Dataset Viewer pages")
    parser.add_argument("--expected-sha256", type=str.lower, help="require this exact output checksum")
    args = parser.parse_args()
    if not 0 < args.bytes <= 100_000_000:
        parser.error("--bytes must be 1..100000000")
    if args.receipt and args.output != "-" and args.receipt.resolve() == Path(args.output).resolve():
        parser.error("receipt and output must differ")
    if args.expected_sha256 is not None and (len(args.expected_sha256) != 64 or any(x not in "0123456789abcdef" for x in args.expected_sha256)):
        parser.error("--expected-sha256 must contain 64 hex digits")
    if args.rows_cache and args.receipt:
        parser.error("cannot issue a live source receipt for a cache replay")
    revision = fetch(HUB)["sha"] if args.receipt else None
    digest, count = sha256(), 0
    target = Path(args.output) if args.output != "-" else None
    staged = target.with_name(f".{target.name}.{os.getpid()}.tmp") if target else None
    sink = staged.open("xb") if staged else sys.stdout.buffer
    try:
        for packet in chunks(args.split, args.bytes, args.rows_cache):
            digest.update(packet)
            count += len(packet)
            # The trainer checks exact byte length. Withhold the final packet
            # until source checks pass so a rejected stream cannot publish.
            if count == args.bytes:
                if args.expected_sha256 and digest.hexdigest() != args.expected_sha256:
                    raise ValueError("relayed bytes do not match expected SHA-256")
                if revision and revision != fetch(HUB)["sha"]:
                    raise ValueError("Hub revision changed during fetch")
            sink.write(packet)
        sink.flush()
        if staged:
            sink.close()
            staged.replace(target)
    finally:
        if staged:
            sink.close()
            staged.unlink(missing_ok=True)
    if args.receipt:
        data = dict(dataset=DATASET, config=CONFIG, split=args.split, bytes=count, sha256=digest.hexdigest(), hub_head_observed=revision, source="Hugging Face public Dataset Viewer rows; not revision-selectable", serialization="Concatenate ordered text fields as UTF-8 without separators; take exact byte prefix")
        args.receipt.write_text(json.dumps(data, indent=2) + "\n")

if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        print(f"HF relay: {exc}", file=sys.stderr)
        sys.exit(1)
