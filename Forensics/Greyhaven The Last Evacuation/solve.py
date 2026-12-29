#!/usr/bin/env python3
"""Greyhaven: The Last Evacuation - follow the evidence chain to the flag.

Reads everything straight from the challenge zip (nothing is extracted or run).
Usage: python solve.py [Greyhaven_The_Last_Evacuation.zip]
Standard library only, Python 3.11+ (sqlite3 deserialize).
"""
import csv, email, hashlib, io, itertools, json, sqlite3, struct, sys, zipfile
from datetime import datetime, timedelta
from pathlib import Path

src = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name("Greyhaven_The_Last_Evacuation.zip")
Z = zipfile.ZipFile(src)


def read(name):
    return Z.read(name)


def table(name):
    return list(csv.DictReader(io.StringIO(read(name).decode("utf-8-sig"))))


def query(name, sql, *args):
    con = sqlite3.connect(":memory:")
    con.deserialize(read(name))
    con.row_factory = sqlite3.Row
    return [dict(r) for r in con.execute(sql, args)]


def utc(s):
    return datetime.fromisoformat(s.replace("Z", ""))


class Dead(Exception):
    """This candidate chain breaks."""


def one(label, items):
    items = list(items)
    print(f"[{label}] {len(items)} match: {items[:4]}")
    if len(items) != 1:
        raise Dead(f"expected exactly one result for {label}, got {len(items)}")
    return items[0]


# 1. Dispatch: issued WEST evacuation, radio time window, seal ending 7C2F
candidates = [
    r for r in table("Evidence_01_Incident_and_Dispatch/dispatch_register.csv")
    if r["state"] == "ISSUED" and r["gate"] == "WEST" and r["packet_class"] == "EVACUATION"
    and r["seal"].endswith("7C2F")
    and utc("2034-09-17T19:28:55") <= utc(r["issued_utc"]) <= utc("2034-09-17T19:29:20")]
print("[dispatch] candidates:", [c["dispatch_id"] for c in candidates])


def chain(d):
    # 2. Verified login: GRANTED + VERIFIED with an active badge valid at that moment
    badges = {r["badge"]: r for r in table("Evidence_02_Access_Control/badge_directory.csv")}


    def valid_badge(e):
        b = badges.get(e["badge"])
        return bool(b) and b["state"] == "ACTIVE" and utc(b["valid_from_utc"]) <= utc(e["event_utc"]) <= utc(b["valid_until_utc"])


    login = one("verified session", (
        e for e in table("Evidence_02_Access_Control/reader_events.csv")
        if e["dispatch_id"] == d["dispatch_id"] and e["seal"] == d["seal"]
        and e["decision"] == "GRANTED" and e["presence"] == "VERIFIED" and valid_badge(e)))

    # 3. Export commit on that session, 0-120 s after login (UTC = local - offset)
    offsets = {r["workstation"]: int(r["offset_seconds"])
               for r in table("Evidence_03_Workstation_Journal/clock_calibration.csv")}
    events = [json.loads(l) for l in read("Evidence_03_Workstation_Journal/workstation_events.jsonl").decode().splitlines() if l.strip()]
    run_id = one("run_id", sorted({
        e["run_id"] for e in events
        if e["event_type"] == "EXPORT_COMMIT" and e["session_id"] == login["session_id"]
        and e["workstation"] == login["workstation"] and e["dispatch_id"] == d["dispatch_id"]
        and 0 <= (utc(e["local_timestamp"]) - timedelta(seconds=offsets[e["workstation"]])
                  - utc(login["event_utc"])).total_seconds() <= 120}))

    # 4. Relay mail accepted by the relay controller
    mails = [email.message_from_bytes(read(n)) for n in Z.namelist() if n.endswith(".eml")]
    message_id = one("mail", (
        m["Message-ID"].strip("<>") for m in mails
        if m["X-Relay-Run"] == run_id and m["X-Relay-Status"] == "ACCEPTED"))

    # 5. Browser: successful visit from that mail, completed download
    dl = one("download", query(
        "Evidence_05_Browser_Profile/RelayBrowser.sqlite",
        "SELECT d.download_guid, d.station FROM visits v JOIN downloads d USING(visit_id) "
        "WHERE v.source_message=? AND v.http_status=200 AND d.state='COMPLETE'", message_id))


    # 6. Scanner export: FINAL capture with that station and download GUID
    def png_text(data):
        pos, out = 8, {}
        while pos < len(data):
            n = struct.unpack(">I", data[pos:pos + 4])[0]
            if data[pos + 4:pos + 8] == b"tEXt":
                k, v = data[pos + 8:pos + 8 + n].split(b"\0", 1)
                out[k.decode()] = v.decode()
            pos += 12 + n
        return out


    scans = [png_text(read(n)) for n in Z.namelist() if n.endswith(".png")]
    scan = one("scan", (
        s for s in scans
        if s["Station"] == dl["station"] and s["DownloadGUID"] == dl["download_guid"] and s["CaptureState"] == "FINAL"))

    # 7. Relay capture: only an ACK records the accepted write
    pcap = read("Evidence_07_Relay_Telemetry/relay_link.pcap")
    pos, packets = 24, []
    while pos < len(pcap):
        n = struct.unpack("<I", pcap[pos + 8:pos + 12])[0]
        frame = pcap[pos + 16:pos + 16 + n]
        packets.append((frame[26:30], json.loads(frame[42:])))  # (source IP, payload)
        pos += 16 + n
    ack = one("ack", {
        tuple(sorted(p.items())) for ip, p in packets
        if ip == bytes([192, 0, 2, 30]) and p["event"] == "ACK"
        and p["capture_id"] == scan["CaptureID"] and p["station"] == scan["Station"]})
    ack = dict(ack)

    # 8. FAT12 recorder volume: committed local record for volume + tag + capture
    img = read("Evidence_08_Field_Recorder/field_recorder.img")
    bps, spc, res, nfat, nroot, _, _, spf = struct.unpack("<HBHBHHBH", img[11:24])
    fat = img[res * bps:(res + spf) * bps]
    root = (res + nfat * spf) * bps
    data_start = root + (nroot * 32 + bps - 1) // bps * bps


    def fat_files():
        for i in range(nroot):
            e = img[root + 32 * i:root + 32 * i + 32]
            if e[0] == 0:
                return
            if e[0] == 0xE5 or e[11] & 0x18:
                continue
            cluster, size = struct.unpack("<HI", e[26:32])
            out = b""
            while 2 <= cluster < 0xFF0 and len(out) < size:
                start = data_start + (cluster - 2) * spc * bps
                out += img[start:start + spc * bps]
                v = struct.unpack("<H", fat[cluster * 3 // 2:cluster * 3 // 2 + 2])[0]
                cluster = v >> 4 if cluster & 1 else v & 0xFFF
            yield json.loads(out[:size])


    rec = one("recorder entry", (
        r for r in fat_files()
        if r["volume"] == ack["volume"] and r["record_tag"] == ack["record_tag"]
        and r["capture_id"] == ack["capture_id"] and r["state"] == "COMMITTED"))

    # 9. Archive journal: the durable transaction only
    tx = one("archive transaction", query(
        "Evidence_09_Archive_Audit/archive_audit.sqlite",
        "SELECT * FROM transactions WHERE journal_ref=? AND record_id=? AND state='COMMITTED'",
        rec["journal_ref"], rec["record_id"]))

    # 10. Rebuild the document: one candidate per index, checked against the digest
    FRAG = "Evidence_10_Recovery_Fragments/"
    slots = {}
    for r in table(FRAG + "recovery_catalog.csv"):
        if r["bundle_id"] == tx["bundle_id"] and int(r["revision"]) == tx["revision"]:
            slots.setdefault(int(r["fragment_index"]), []).append(read(FRAG + "fragments/" + r["filename"]))
    print("[fragments] candidates per index:", [len(slots[i]) for i in sorted(slots)])
    doc = one("document", (
        c for c in (b"".join(p) for p in itertools.product(*(slots[i] for i in sorted(slots))))
        if hashlib.sha256(c).hexdigest() == tx["document_sha256"]))
    print(doc.decode())
    archive_key = json.loads(doc)["archive_key"]

    # 11. Latest VERIFIED snapshot at or before the blackout
    snaps = query(
        "Evidence_11_Backup_Catalogue/immutable_catalog.sqlite",
        "SELECT * FROM snapshots WHERE archive_key=? AND revision=? AND state='VERIFIED' "
        "AND created_utc<='2034-09-17T20:00:00Z' ORDER BY created_utc DESC", archive_key, tx["revision"])
    print("[snapshots]", [(s["created_utc"], s["member_name"]) for s in snaps])
    snap = snaps[0]

    # 12. Exact preserved member
    sealed = zipfile.ZipFile(io.BytesIO(read("Evidence_12_Sealed_Records/sealed_registers.zip")))
    member = one("sealed member", (
        sealed.read(i) for i in sealed.infolist()
        if i.filename == snap["member_name"] and hashlib.sha256(sealed.read(i)).hexdigest() == snap["member_sha256"]))
    manifest_id = json.loads(member)["manifest_id"]
    print(member.decode())

    # 13. Closure: both roles ACCEPTED on this exact member, neither withdrawn
    reviews = [r for r in table("Evidence_13_Closure_Attestations/closure_review.csv")
               if r["manifest_id"] == manifest_id and r["member_sha256"] == snap["member_sha256"]]
    for r in reviews:
        print("[review]", r["closure_id"], r["reviewer_role"], r["decision"], r["record_utc"])
    roles = {}
    for r in reviews:
        roles.setdefault(r["closure_id"], {}).setdefault(r["reviewer_role"], set()).add(r["decision"])
    closure_id = one("closure_id", (
        c for c, v in roles.items()
        if v.get("MEDICAL_REVIEW") == {"ACCEPTED"} and v.get("GATE_REVIEW") == {"ACCEPTED"}))
    return f"BYPASS_CTF{{{run_id}_{ack['ack_id']}_{archive_key}_{closure_id}}}"


flags = []
for c in candidates:
    print(f"\n=== {c['dispatch_id']} seal {c['seal']} ===")
    try:
        flags.append(chain(c))
    except (Dead, IndexError) as e:
        print("  dead end:", e)
print()
for f in flags:
    print("FLAG:", f)
if len(flags) != 1:
    sys.exit(f"{len(flags)} complete chains, expected 1")
