"""Every count the film uses, from the inventories, for the README.

Usage: python -I city-redactions/counts.py [<work folder>]

The work folder holds the inventories (by default work/city-redactions/). Appendix 6 is given as counts only, never
with its pages.
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if "crd" not in sys.modules:
    _spec = importlib.util.spec_from_file_location("crd", HERE / "__init__.py", submodule_search_locations=[str(HERE)])
    sys.modules["crd"] = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(sys.modules["crd"])

from crd.decision import (BAND, BLOCK, EARLIER, ETIHAD, ONE_LINE, SIGNATURES, WORK, Decision,  # noqa: E402
                          span)


def main() -> int:
    D = Decision(Path(sys.argv[1]) if len(sys.argv) > 1 else WORK)
    n_smallest, smallest = D.smallest
    print("The full decision (the file the league links now)")
    print(f"  pages: {len(D.pages)}")
    print(f"  black boxes, beyond the signatures: {len(D.redactions)}, on {len(D.box_pages)} pages")
    print(f"  signatures blacked out: {len(D.signatures)}, on p. {SIGNATURES}")
    print(f"  black, share of all page area: {D.share:.2%} ({D.share_with_signatures:.2%} with the signatures)")
    print(f"  boxes under {ONE_LINE:g} mm tall (one line): {D.one_line}; over {BLOCK:g} mm tall (blocks): {D.blocks}; "
          f"between: {D.middle}")
    print(f"  the blocks' share of the black: {D.blocks_share:.1%}")
    print(f"  the smallest box: {smallest[2]:.1f} by {smallest[3]:.1f} mm, on p. {n_smallest}")
    print(f"  pages more than half black: {D.mostly}")
    shares = [D.page(n).measured for n in D.run]
    print(f"  the longest run of them: pp. {D.run[0]}-{D.run[-1]} ({len(D.run)} pages, {min(shares):.0%} to "
          f"{max(shares):.0%} black); then p. {D.after_run.number}, {D.after_run.measured:.0%} black")
    print("  by part (pages with a box, boxes):")
    for key in sorted(D.by_part, key=lambda value: (isinstance(value, str), value)):
        pages, boxes = D.by_part[key]
        first, last = span(key) if isinstance(key, int) and key else (None, None)
        where = "" if key == BAND else f", pp. {first}-{last}"
        print(f"    {'core' if key == 0 else f'Appendix {key}'}{where}: {pages} page{'s' * (pages != 1)}, {boxes} boxes")
    print(f"  Appendix {BAND}, counts only: {D.band_pages} pages in all, {D.band_with_boxes} with a box, {D.band_boxes} "
          f"boxes, {D.band_mostly} pages more than half black; drawn as one even band at {D.band_share:.1%} black")
    print(f"  Apps 15 and 21: {D.sponsor_boxes} boxes on {len(D.sponsor_pages)} pages; in passages about Etihad: "
          f"{D.etihad_boxes} boxes on {D.etihad_pages} pages (pp. {', '.join(map(str, sorted(ETIHAD)))})")
    print()
    print("The core decision of 29 September")
    print(f"  black boxes: {D.september_boxes} on {D.september_pages} of {len(D.september)} pages")
    print(f"  black boxes in the core now: {sum(count for _, count in D.core_now)}, on "
          f"{', '.join(f'p. {n}' for n, _ in D.core_now)}")
    print()
    print("Three earlier commission decisions")
    for name in EARLIER:
        pages, boxes, with_boxes = D.earlier_counts(name)
        print(f"  {name}: {pages} pages, {boxes} black boxes on {with_boxes} pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
