import argparse
from pathlib import Path

from .bhsa import fetch_source, load_source, source_directory
from .calculator import METHODS, TRANSFORMS
from .generator import generate
from .representations import READINGS


def main(argv=None):
    parser = argparse.ArgumentParser(description="Generate pinned BHSA 2021 gematria add-on features")
    parser.add_argument("--fetch", action="store_true", help="Download BHSA through Text-Fabric into its standard data directory")
    parser.add_argument("--output", type=Path, default=Path("tf/2021"),
                        help="New or empty destination directory (default: tf/2021, which already holds the published dataset and is refused)")
    parser.add_argument("--methods", nargs="+", choices=METHODS, default=list(METHODS), help="Numerical methods (default: all five)")
    parser.add_argument("--transforms", nargs="+", choices=TRANSFORMS, default=["identity"], help="Letter transformations (default: identity)")
    parser.add_argument("--readings", nargs="+", choices=READINGS, default=["ketiv"], help="Readings to generate (default: ketiv only; use 'ketiv qere' to match the published dataset)")
    parser.add_argument("--language", choices=["all", "hebrew"], default="all", help="Include Hebrew and Aramaic slots (all, default) or Hebrew only")
    parser.add_argument("--limit", type=int, help="First N selected word nodes; labelled partial in metadata")
    args = parser.parse_args(argv)
    try:
        source = fetch_source() if args.fetch else source_directory()
        api, lock = load_source(source)
        result = generate(api, source, lock, args.output, methods=args.methods,
                          transforms=args.transforms, readings=args.readings, language=args.language, limit=args.limit)
    except (ValueError, RuntimeError, OSError) as error:
        parser.exit(1, f"gematria-tf: {error}\n")
    print(f"Verified {len(result['features'])} features for {result['wordCount']:,} word nodes in {args.output}")


if __name__ == "__main__":
    main()
