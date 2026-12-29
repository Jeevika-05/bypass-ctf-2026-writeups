"""PPM film: nearest red prototype per pixel, undo row shifts, high nibble first."""
import base64, hashlib


def solve(ev):
    card = ev["card.json"]
    film = ev["film.ppm"]
    raw = base64.b64decode(film["base64"] if isinstance(film, dict) else film)
    hdr = raw.split(b"\n", 3)
    W, H = map(int, hdr[1].split())
    px = hdr[3][:W * H * 3]
    protos = [(sum(c["samples"]) / len(c["samples"]), c["nibble"]) for c in card["calibration"]]
    nibs = []
    for y in range(H):
        row = [min(protos, key=lambda p: abs(p[0] - px[(y * W + x) * 3]))[1] for x in range(W)]
        sh = card["row_left_shifts"][y] % W
        nibs += row[-sh:] + row[:-sh] if sh else row
    data = bytes((nibs[i] << 4) | nibs[i + 1] for i in range(0, len(nibs) - 1, 2))
    assert hashlib.sha256(data[:card["size"]]).hexdigest() == card["archive_sha256"]
    return data[256:304].decode()
