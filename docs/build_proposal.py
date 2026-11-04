"""Builds proposal.pdf (exactly 2 pages).  Edit the MEMBERS list (names, sections, contributions) then run:
    python docs/build_proposal.py proposal.pdf
"""
import sys
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, PageBreak

GROUP = 31
MEMBERS = [
    ("Shadab Ahad", "24I-3053", "A",
     "Data: crates (story quotas, capacity, traps 46 and 47), locations/roads/waves/targets (traps 48), windows, "
     "incidents. Validator: V1-V4 and V7 signature/variety rules, V8 traps 46-48. Tier-S claims for cargo and windows. "
     "Approach note parts 1 and 3. Proposes modules A (Relief inventory), B (Route planning), C (Rescue scheduling)."),
    ("Muhammad Shahnawaz", "24I-4087", "A",
     "Data: radio log/patterns/reports and trap 49, sites/tour, pipeline, drum, sensors, safety rules, rations. "
     "Validator: V5 and V6 (counts, edit bound, planted objects), V8 trap 49, broken-copy tests and report. "
     "Tier-S claims for drum, tour and cover. Approach note parts 2 and 4. Proposes modules D (Emergency queue), "
     "F (Network planning)."),
]

ROWS = [
    ("Module", "Problem", "Candidates", "Selection", "Justification"),
    ("A. Relief inventory",
     "Input: n crates (weight w_i, value v_i, integers), capacity W. Output: subset with total weight <= W and maximum "
     "total value. 0/1 knapsack; n <= 3,000, W <= 7,014 in the dataset.",
     "1) Greedy by exact value/weight ratio, O(n log n), heuristic. 2) Dynamic programming over capacity, O(nW) time, "
     "O(W) space (O(nW) to rebuild the set). 3) Brute force over subsets, O(2^n). 4) Branch and bound, O(2^n) worst case.",
     "Primary: DP, O(nW). Baseline: ratio greedy (also brute force on tier S to verify the claims).",
     "Data property: weights are integers 1-20 and W is at most 70% of total weight, so nW is at most about 2x10^7 "
     "cells (case 31-43). Assumption: W stays in the thousands. Greedy is only a baseline: in the trap case 31-47 it "
     "reaches 55.5% of the optimum (111 vs 200) and in 17 of 20 tier-S cases it is not optimal. Fails if W is huge "
     "(e.g. grams, 10^9): the table no longer fits, then branch and bound or an approximation scheme is needed."),
    ("B. Route planning",
     "Input: network (V locations, E roads, directed step cost = minutes + penalty of destination), source 0, today's "
     "blocked roads. Output: cheapest route and cost or no route; reachable set; fewest-roads route.",
     "1) Dijkstra with binary heap, O((V+E) log V). 2) Dijkstra with array scan, O(V^2). 3) Bellman-Ford, O(VE). "
     "4) BFS, O(V+E), fewest roads and reachability only.",
     "Primary: heap Dijkstra for cost, BFS for reachability and fewest roads. Baseline: Bellman-Ford (and array Dijkstra).",
     "Data property: the graph is sparse (E <= 3V, average degree 2.0-3.5 on most stories, V up to 2,000+) and all step "
     "costs are positive, so a heap Dijkstra is near-linear. Assumption: costs never negative and E = O(V). BFS alone is "
     "not enough: in trap 31-48 the 2-road route costs 126 while the cheapest costs 35. Fails if the map becomes dense "
     "(E ~ V^2), where the O(V^2) array version wins, or if negative costs appear."),
    ("C. Rescue scheduling",
     "Input: n windows (start, finish, value), touching windows are compatible. Output: pairwise compatible set with "
     "the most windows, or with the most total value.",
     "1) Earliest-finish-first greedy, O(n log n), optimal for count. 2) Weighted interval DP after sorting by finish "
     "with binary search, O(n log n). 3) Same DP with linear predecessor search, O(n^2). 4) Subset enumeration, O(2^n).",
     "Primary: greedy for count, binary-search DP for value. Baseline: O(n^2) DP and subset enumeration on tier S.",
     "Data property: windows lie in 0-1,440 minutes, up to 2,792 per case with heavy overlap (story 3 overlaps >= 2 on "
     "average), so choices interact and sorting by finish is the key. Assumption: intervals are half-open (finish == "
     "start allowed). Greedy by value or by start is wrong for the value objective; the DP fixes it. Fails if windows "
     "need several staff teams (interval partitioning) or have set-up times between them."),
    ("D. Emergency queue",
     "Input: m alarms (tick, priority 1-10, id). Output: release order, one alarm per tick, by urgency (priority "
     "descending, tick ascending, id ascending) among the alarms present.",
     "1) Binary heap, O(log m) per insert and extract, O(m log m) total. 2) Unsorted list with linear scan, O(m) per "
     "extract, O(m^2). 3) Sorted list with insertion, O(m) per insert. 4) Bucket queue for 10 priorities, O(1) insert.",
     "Primary: binary heap on the full urgency key. Baseline: unsorted list with linear scan (bucket queue as extra).",
     "Data property: 1.2-1.8 alarms arrive per tick but only one is released, so the backlog grows to thousands (4,803 "
     "alarms in one case) and a linear scan per tick costs O(m). Assumption: the key is a total order, which the id "
     "tie-break guarantees. The heap is not the fastest possible: with only 10 priority values a bucket queue is O(1). It fails if alarms "
     "can be cancelled or re-prioritised, which needs decrease-key."),
    ("F. Network planning",
     "Input: network with V locations, E roads and cable costs (1-100); locations reachable from HQ. Output: roads "
     "linking all reachable locations with minimum total cable cost (minimum spanning tree/forest).",
     "1) Kruskal with union-find, O(E log E). 2) Prim with binary heap, O(E log V). 3) Prim with array, O(V^2). "
     "4) Boruvka, O(E log V).",
     "Primary: Kruskal with union by rank and path compression. Baseline: Prim with array (O(V^2)).",
     "Data property: E <= 3V (sparse), so sorting E edges is cheap and O(V^2) Prim wastes work for V ~ 2,000; closures "
     "can leave several components, which Kruskal handles as a forest without change. Assumption: integer costs, "
     "sorting dominates. Fails to beat Prim if the graph is dense (E ~ V^2) or edges come as a stream; ties in cable "
     "cost give several optimal trees, so only total cost is compared."),
]

st = ParagraphStyle("c", fontName="Helvetica", fontSize=8.1, leading=9.8)
sth = ParagraphStyle("h", fontName="Helvetica-Bold", fontSize=8.8, leading=10.5, textColor=colors.white)
stb = ParagraphStyle("b", fontName="Helvetica-Bold", fontSize=8.4, leading=10)


def P(t, s=st):
    return Paragraph(t.replace("&", "&amp;").replace("<=", "&lt;=").replace(">=", "&gt;="), s)


def build(path):
    doc = SimpleDocTemplate(path, pagesize=landscape(A4), leftMargin=22, rightMargin=22, topMargin=22,
                            bottomMargin=26, title="LIFELINE Iteration 1 - Algorithm-selection report",
                            author=f"Group {GROUP}")
    widths = [62, 150, 182, 110, 258]
    t1 = Table([[P(c, sth) for c in ROWS[0]]] + [[P(r[0], stb)] + [P(c) for c in r[1:]] for r in ROWS[1:]],
               colWidths=widths, repeatRows=1)
    t1.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#eef2f7")]),
                            ("LEFTPADDING", (0, 0), (-1, -1), 3), ("RIGHTPADDING", (0, 0), (-1, -1), 3)]))
    hdr = ("Member", "Contribution")
    t2 = Table([[P(hdr[0], sth), P(hdr[1], sth)]] +
               [[P(f"{m[0]}<br/>{m[1]}<br/>Section {m[2]}", stb), P(m[3], ParagraphStyle("w", parent=st, fontSize=8.5, leading=11))]
                for m in MEMBERS], colWidths=[150, 660])
    t2.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1f3b5c")),
                            ("GRID", (0, 0), (-1, -1), 0.4, colors.grey), ("VALIGN", (0, 0), (-1, -1), "TOP")]))

    def footer(c, d):
        c.setFont("Helvetica", 7)
        c.drawString(22, 12, f"Group {GROUP} | LIFELINE Iteration 1 | Page {d.page} of 2")

    doc.build([t1, PageBreak(), t2], onFirstPage=footer, onLaterPages=footer)


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "proposal.pdf"
    build(out)
    from pypdf import PdfReader
    print(out, "pages:", len(PdfReader(out).pages))
