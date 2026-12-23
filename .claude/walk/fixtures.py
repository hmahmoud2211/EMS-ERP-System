"""Synthetic files for scenarios: a one-page PDF, a drawn face, and an upload through the API."""

import io
import urllib.request


def pdf(title):
    """A one-page PDF that says it is synthetic."""
    text = (
        f"BT /F1 26 Tf 60 720 Td ({title}) Tj 0 -40 Td /F1 16 Tf "
        "(Synthetic data: not a real document.) Tj ET"
    ).encode()
    objects = [
        b"<</Type/Catalog/Pages 2 0 R>>",
        b"<</Type/Pages/Kids[3 0 R]/Count 1>>",
        b"<</Type/Page/Parent 2 0 R/MediaBox[0 0 595 842]/Contents 4 0 R"
        b"/Resources<</Font<</F1 5 0 R>>>>>>",
        b"<</Length %d>>stream\n" % len(text) + text + b"\nendstream",
        b"<</Type/Font/Subtype/Type1/BaseFont/Helvetica>>",
    ]
    out, offsets = b"%PDF-1.4\n", []
    for number, body in enumerate(objects, 1):
        offsets.append(len(out))
        out += b"%d 0 obj" % number + body + b"endobj\n"
    start = len(out)
    out += b"xref\n0 6\n0000000000 65535 f \n" + b"".join(b"%010d 00000 n \n" % o for o in offsets)
    return out + b"trailer<</Size 6/Root 1 0 R>>\nstartxref\n%d\n%%%%EOF\n" % start


def drawn_face():
    """A drawing of nobody: a head and shoulders, as a JPEG. Needs Pillow."""
    from PIL import Image, ImageDraw

    image = Image.new("RGB", (400, 400), "#9cc5d8")
    draw = ImageDraw.Draw(image)
    draw.ellipse((60, 260, 340, 560), fill="#2f5d73")
    draw.ellipse((130, 80, 270, 250), fill="#e6b58c")
    draw.pieslice((120, 60, 280, 220), 180, 360, fill="#3b2a20")
    out = io.BytesIO()
    image.save(out, format="JPEG", quality=90)
    return out.getvalue()


def upload(api, purpose, name, kind, data):
    """Uploads a file through an upload session, as the app does, and returns its id."""
    body = {"purpose": purpose, "file_name": name, "content_type": kind, "size_bytes": len(data)}
    up = api("POST", "/files/upload-sessions", body)
    put = urllib.request.Request(
        up["upload_url"], method="PUT", data=data, headers=up["required_headers"]
    )
    urllib.request.urlopen(put)
    return api("POST", f"/files/upload-sessions/{up['upload_session_id']}/actions/complete")["id"]
