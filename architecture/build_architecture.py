"""Builds the Capstone architecture diagram for the MRI capacity twin.

One layout table drives both outputs, so they always match:
  - Capstone_Architecture_MRI_Twin.drawio  (opens in draw.io / diagrams.net)
  - Capstone_Architecture_MRI_Twin.svg / .png  (drawn with matplotlib)

Run:  python3 build_architecture.py
"""
import os
from xml.sax.saxutils import escape

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Polygon

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = HERE  # writes next to this script
NAME = "Capstone_Architecture_MRI_Twin"

W, H = 1900, 770
LANE_W, GAP, X0 = 320, 70, 10
LANE_TOP, LANE_BOT = 92, 612
INK = "#1f2933"
MUTED = "#52606d"

LANES = [
    ("1. PHYSICAL ASSET", "#24476B", "#EAF0F6"),
    ("2. SENSORS", "#1F7A8C", "#E4F2F5"),
    ("3. DATA PIPELINE", "#5B4B8A", "#EEEBF5"),
    ("4. VIRTUAL MODEL", "#2F7D4F", "#E7F3EB"),
    ("5. FEEDBACK", "#B5502B", "#F9ECE5"),
]


def lane_x(i):
    return X0 + i * (LANE_W + GAP)


# id, lane, y, h, title, body lines
BOXES = [
    ("P1", 0, 150, 125, "MRI_01 scanner", ["Closed-bore magnet + gantry", "2.0 × 1.8 × 2.2 m housing", "0.70 m bore · one scanner"]),
    ("P2", 0, 355, 95, "Motorized patient table", ["2.5 × 0.6 m, 0.9 m high", "slides the patient into the bore"]),
    ("P3", 0, 465, 115, "Patients", ["Regular check-up scans", "+ early re-scans for flagged", "non-responders (15% → 30%)"]),

    ("S1", 1, 150, 95, "Scanner console", ["Scan start / complete", "DICOM MPPS · ~25 events/day"]),
    ("S2", 1, 355, 95, "Sensor_01_TablePositionEncoder", ["Patient inside the bore?", "checked 10× per second"]),
    ("S3", 1, 260, 80, "Sensor_02_HeliumLevelGauge", ["Scanner safe to run · 1/min"]),
    ("S4", 1, 482, 80, "Check-in kiosk", ["Patient arrival times"]),

    ("D1", 2, 150, 95, "Hospital integration engine", ["Takes HL7 / DICOM MPPS,", "normalizes scanner events"]),
    ("D2", 2, 270, 125, "MQTT broker (mTLS)", ["topic  mri01/events", "Per-device certs + topic ACLs", "Only the console may publish"]),
    ("D4", 2, 475, 95, "RIS schedule", ["Booked scans + flag rate", "HTTPS REST · every 15 min"]),

    ("V0", 3, 150, 80, "Ingest + sanity checks", ["Reject scans < 20 min, 'complete' w/o 'start'"]),
    ("V1", 3, 245, 110, "Patient-matching twin check", ["Match on tumor type, size and", "treatment → flag likely", "non-responders for early re-scan"]),
    ("V2", 3, 370, 115, "AnyLogic MRITwin (DES)", ["Source ×2 → Queue → Service", "+ ResourcePool(1) → Sink", "scan uniform(40, 50) · 600-min day"]),
    ("V3", 3, 500, 95, "USD asset MRI_01", ["metersPerUnit = 1 · upAxis Z", "prim names = telemetry sources"]),

    ("F1", 4, 150, 95, "Morning run", ["Today's expected arrivals", "→ predicted max line"]),
    ("F2", 4, 260, 80, "Predicted max line > 3?", ["yes → raise alert"]),
    ("F3", 4, 355, 95, "Alert to imaging manager", ["Dashboard message,", "every alert audit-logged"]),
    ("F4", 4, 465, 95, "Manager opens evening block", ["Human-in-the-loop decision", "on extra scan time"]),
]
BOX_PAD = 22
BY = {b[0]: b for b in BOXES}


def rect(bid):
    _, lane, y, h, *_ = BY[bid]
    return lane_x(lane) + BOX_PAD, y, LANE_W - 2 * BOX_PAD, h


# src, dst, label, style  (style: "flow" between lanes, "down" inside a lane, "dash" association)
EDGES = [
    ("P1", "S1", "", "flow"),
    ("P2", "S2", "", "flow"),
    ("P1", "S3", "", "flow"),
    ("P3", "S4", "", "flow"),
    ("S1", "D1", "HL7 /\nDICOM", "flow"),
    ("S2", "D2", "MQTT", "flow"),
    ("S3", "D2", "MQTT", "flow"),
    ("S4", "D4", "HTTPS", "flow"),
    ("D1", "D2", "", "down"),
    ("D2", "V0", "subscribe", "flow", 20),
    ("D4", "V1", "REST", "flow", 50),
    ("V0", "V1", "", "down"),
    ("V1", "V2", "", "down"),
    ("V2", "V3", "", "dash"),
    ("V2", "F1", "max line,\nwait, util.", "flow"),
    ("F1", "F2", "", "down"),
    ("F2", "F3", "", "down"),
    ("F3", "F4", "", "down"),
]

LOOP_Y = 650
LOOP_LABEL = ("Manager adds the evening block to the RIS schedule (a human action). "
              "The twin has no write path back to the scanner.")
FOOTER = ("Security across all tiers:  mTLS + topic ACLs  ·  twin in its own zero-trust network segment  ·  "
          "patients de-identified to study IDs  ·  AES-256 at rest  ·  every alert audit-logged")
TITLE = "Brain Tumor MRI Capacity Twin: 5-Stage Architecture"
SUBTITLE = ("ITAI 4371 Capstone · Sufyan Rafiq · Core question: if flagged early re-scans rise from 15% to 30%, "
            "does the MRI line go above 3 people in a 10-hour day?")


def gap_x(src, off=None):
    base = lane_x(BY[src][1]) + LANE_W
    return base + (GAP / 2 if off is None else off)


def edge_points(src, dst, style, off=None):
    sx, sy, sw, sh = rect(src)
    tx, ty, tw, th = rect(dst)
    if style in ("down", "dash"):
        return [(sx + sw / 2, sy + sh), (tx + tw / 2, ty)]
    a = (sx + sw, sy + sh / 2)
    b = (tx, ty + th / 2)
    if abs(a[1] - b[1]) < 1:
        return [a, b]
    # elbow in the gap after the source lane
    gx = gap_x(src, off)
    return [a, (gx, a[1]), (gx, b[1]), b]


# ---------------------------------------------------------------- matplotlib
def draw_png_svg():
    plt.rcParams["font.family"] = "Arial"
    fig = plt.figure(figsize=(W / 100, H / 100), dpi=100)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(H, 0)
    ax.axis("off")
    fig.patch.set_facecolor("white")
    pt = 0.72  # px -> pt at 100 dpi

    ax.text(W / 2, 30, TITLE, ha="center", va="center", fontsize=24 * pt, weight="bold", color=INK)
    ax.text(W / 2, 62, SUBTITLE, ha="center", va="center", fontsize=13.5 * pt, color=MUTED)

    for i, (name, dark, light) in enumerate(LANES):
        x = lane_x(i)
        ax.add_patch(FancyBboxPatch((x, LANE_TOP), LANE_W, LANE_BOT - LANE_TOP,
                                    boxstyle="round,pad=0,rounding_size=10", fc=light, ec=dark, lw=1.4))
        ax.add_patch(FancyBboxPatch((x, LANE_TOP), LANE_W, 40,
                                    boxstyle="round,pad=0,rounding_size=10", fc=dark, ec=dark, lw=1.4))
        ax.add_patch(plt.Rectangle((x, LANE_TOP + 25), LANE_W, 15, fc=dark, ec="none"))
        ax.text(x + LANE_W / 2, LANE_TOP + 20, name, ha="center", va="center",
                fontsize=15 * pt, weight="bold", color="white")

    for bid, lane, y, h, title, body in BOXES:
        x, y, w, h = rect(bid)
        dark = LANES[lane][1]
        if bid == "F2":
            cx, cy = x + w / 2, y + h / 2
            ax.add_patch(Polygon([(x, cy), (cx, y), (x + w, cy), (cx, y + h)],
                                 closed=True, fc="white", ec=dark, lw=1.6))
            ax.text(cx, cy - 9, title, ha="center", va="center", fontsize=13 * pt, weight="bold", color=INK)
            ax.text(cx, cy + 12, body[0], ha="center", va="center", fontsize=11.5 * pt, color=MUTED)
            continue
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=7",
                                    fc="white", ec=dark, lw=1.6))
        ax.add_patch(plt.Rectangle((x, y + 6), 5, h - 12, fc=dark, ec="none"))
        ax.text(x + 16, y + 20, title, ha="left", va="center", fontsize=13.5 * pt, weight="bold", color=INK)
        for k, line in enumerate(body):
            mono = line.startswith("topic")
            ax.text(x + 16, y + 44 + k * 21, line, ha="left", va="center",
                    fontsize=(12 if mono else 12) * pt, color=INK if mono else MUTED,
                    family="Menlo" if mono else "Arial")

    for e in EDGES:
        src, dst, label, style = e[:4]
        off = e[4] if len(e) > 4 else None
        pts = edge_points(src, dst, style, off)
        xs, ys = zip(*pts)
        ls = (0, (5, 4)) if style == "dash" else "-"
        ax.plot(xs[:-1] + (xs[-1],), ys, color="#3e4c59", lw=1.5, ls=ls, solid_capstyle="round")
        ax.annotate("", xy=pts[-1], xytext=pts[-2],
                    arrowprops=dict(arrowstyle="-|>", color="#3e4c59", lw=1.5, mutation_scale=14,
                                    shrinkA=0, shrinkB=0, linestyle="solid"))
        if label:
            gx = gap_x(src, off)
            ly = (pts[0][1] + pts[-1][1]) / 2 if len(pts) > 2 else pts[0][1]
            ax.text(gx, ly - (16 if len(pts) == 2 else 0), label, ha="center", va="center",
                    fontsize=10.5 * pt, color=INK, linespacing=1.1,
                    bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#9aa5b1", lw=0.8))

    # feedback loop: F4 bottom -> down -> left -> up into P3 bottom
    fx, fy, fw, fh = rect("F4")
    px, py, pw, ph = rect("P3")
    loop = [(fx + fw / 2, fy + fh), (fx + fw / 2, LOOP_Y), (px + pw / 2, LOOP_Y), (px + pw / 2, py + ph)]
    xs, ys = zip(*loop)
    ax.plot(xs, ys, color=LANES[4][1], lw=2.2, ls=(0, (7, 4)))
    ax.annotate("", xy=loop[-1], xytext=(loop[-1][0], loop[-1][1] + 20),
                arrowprops=dict(arrowstyle="-|>", color=LANES[4][1], lw=2.2, mutation_scale=18,
                                shrinkA=0, shrinkB=0))
    ax.text(W / 2, LOOP_Y, LOOP_LABEL, ha="center", va="center", fontsize=13 * pt, color=LANES[4][1],
            weight="bold", bbox=dict(boxstyle="round,pad=0.45", fc="white", ec=LANES[4][1], lw=1.2))

    ax.add_patch(FancyBboxPatch((X0, 694), W - 2 * X0, 52, boxstyle="round,pad=0,rounding_size=8",
                                fc="#F2F4F7", ec="#9aa5b1", lw=1))
    ax.text(W / 2, 720, FOOTER, ha="center", va="center", fontsize=13 * pt, color=INK)

    meta = {"Title": TITLE, "Creator": "Sufyan Rafiq", "Date": None}
    fig.savefig(os.path.join(OUT, NAME + ".svg"), metadata=meta)
    fig.savefig(os.path.join(OUT, NAME + ".png"), dpi=200,
                metadata={"Title": TITLE, "Author": "Sufyan Rafiq", "Software": None})
    plt.close(fig)


# ---------------------------------------------------------------- draw.io XML
def html(title, body):
    return escape("<b>%s</b><br><span style=\"color:#52606d\">%s</span>" % (title, "<br>".join(body)),
                  {'"': "&quot;"})


def build_drawio():
    cells = ['<mxCell id="0"/>', '<mxCell id="1" parent="0"/>']
    title_html = escape('<b style="font-size:24px">%s</b><br><span style="font-size:13px;color:#52606d">%s</span>'
                        % (TITLE, SUBTITLE), {'"': "&quot;"})
    cells.append('<mxCell id="title" value="%s" style="text;html=1;align=center;verticalAlign=middle;whiteSpace=wrap;fontFamily=Arial;" vertex="1" parent="1"><mxGeometry x="10" y="8" width="%d" height="70" as="geometry"/></mxCell>'
                 % (title_html, W - 20))
    for i, (name, dark, light) in enumerate(LANES):
        cells.append(
            '<mxCell id="lane%d" value="%s" style="swimlane;html=1;startSize=40;fillColor=%s;fontColor=#ffffff;fontStyle=1;fontSize=15;swimlaneFillColor=%s;strokeColor=%s;rounded=1;arcSize=3;fontFamily=Arial;" vertex="1" parent="1"><mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
            % (i, escape(name), dark, light, dark, lane_x(i), LANE_TOP, LANE_W, LANE_BOT - LANE_TOP))
    for bid, lane, y, h, title, body in BOXES:
        x, y, w, h = rect(bid)
        dark = LANES[lane][1]
        shape = "rhombus;" if bid == "F2" else "rounded=1;arcSize=8;"
        align = "center" if bid == "F2" else "left"
        cells.append(
            '<mxCell id="%s" value="%s" style="%swhiteSpace=wrap;html=1;fillColor=#ffffff;strokeColor=%s;strokeWidth=1.5;fontSize=12;align=%s;spacingLeft=10;fontFamily=Arial;fontColor=#1f2933;" vertex="1" parent="1"><mxGeometry x="%d" y="%d" width="%d" height="%d" as="geometry"/></mxCell>'
            % (bid, html(title, body), shape, dark, align, x, y, w, h))
    for n, e in enumerate(EDGES):
        src, dst, label, style = e[:4]
        dash = "dashed=1;" if style == "dash" else ""
        exits = ("exitX=0.5;exitY=1;entryX=0.5;entryY=0;" if style in ("down", "dash")
                 else "exitX=1;exitY=0.5;entryX=0;entryY=0.5;")
        cells.append(
            '<mxCell id="e%d" value="%s" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;strokeColor=#3e4c59;strokeWidth=1.5;fontSize=10;labelBackgroundColor=#ffffff;fontFamily=Arial;%s%s" edge="1" parent="1" source="%s" target="%s"><mxGeometry relative="1" as="geometry"/></mxCell>'
            % (n, escape(label.replace("\n", " ")), exits, dash, src, dst))
    fx, fy, fw, fh = rect("F4")
    px, py, pw, ph = rect("P3")
    cells.append(
        '<mxCell id="loop" value="%s" style="edgeStyle=orthogonalEdgeStyle;rounded=0;html=1;endArrow=block;endFill=1;dashed=1;strokeColor=%s;strokeWidth=2.2;fontSize=13;fontStyle=1;fontColor=%s;labelBackgroundColor=#ffffff;exitX=0.5;exitY=1;entryX=0.5;entryY=1;fontFamily=Arial;" edge="1" parent="1" source="F4" target="P3"><mxGeometry relative="1" as="geometry"><Array as="points"><mxPoint x="%d" y="%d"/><mxPoint x="%d" y="%d"/></Array></mxGeometry></mxCell>'
        % (escape(LOOP_LABEL), LANES[4][1], LANES[4][1], fx + fw / 2, LOOP_Y, px + pw / 2, LOOP_Y))
    cells.append(
        '<mxCell id="footer" value="%s" style="rounded=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=#F2F4F7;strokeColor=#9aa5b1;fontSize=13;fontFamily=Arial;fontColor=#1f2933;" vertex="1" parent="1"><mxGeometry x="%d" y="694" width="%d" height="52" as="geometry"/></mxCell>'
        % (escape(FOOTER), X0, W - 2 * X0))
    xml = ('<mxfile host="app.diagrams.net"><diagram name="MRI Capacity Twin Architecture" id="mritwin">'
           '<mxGraphModel dx="1900" dy="800" grid="0" gridSize="10" guides="1" tooltips="1" connect="1" arrows="1" '
           'fold="1" page="1" pageScale="1" pageWidth="%d" pageHeight="%d" background="#ffffff" math="0" shadow="0">'
           '<root>%s</root></mxGraphModel></diagram></mxfile>\n') % (W, H, "".join(cells))
    with open(os.path.join(OUT, NAME + ".drawio"), "w") as f:
        f.write(xml)


if __name__ == "__main__":
    draw_png_svg()
    build_drawio()
    print("wrote", NAME, ".drawio/.svg/.png to", OUT)
