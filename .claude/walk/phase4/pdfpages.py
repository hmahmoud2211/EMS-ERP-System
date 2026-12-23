"""The quotation's PDF pages for the gate report: pdfpages.py <quotation number> <out folder>

Makes the approved revision's PDF in English and in Arabic through the API, as the sales manager,
and turns each page into a picture. Run with: uv run --no-project --with pypdfium2 python ..."""

import sys
import urllib.request
from pathlib import Path

import pypdfium2 as pdfium

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common import call, password  # noqa: E402

number, out = sys.argv[1], Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
status, answer = call("POST", "/auth/login", {"identifier": "sales.manager@ems-demo.example",
                                              "password": password("sales.manager")})
assert status == 200, answer
token = answer["access_token"]
status, boot = call("GET", "/me/bootstrap", token=token)
org = boot["organizations"][0]["id"]
status, page = call("GET", f"/quotations?q={number}", token=token, org=org)
assert status == 200, page
found = next(q for q in page["items"] if q["number"] == number)
status, quotation = call("GET", f"/quotations/{found['id']}", token=token, org=org)
assert status == 200, quotation
revision = quotation["revision"]["revision_no"]
for language in ("en", "ar"):
    path = f"/quotations/{quotation['id']}/revisions/{revision}/pdf"
    status, file = call("POST", path, {"language": language}, token, org)
    assert status < 300, file
    status, link = call("GET", f"/files/{file['id']}/download-url", token=token, org=org)
    assert status == 200, link
    data = urllib.request.urlopen(link["url"]).read()
    (out / f"quotation-{language}.pdf").write_bytes(data)
    document = pdfium.PdfDocument(data)
    for n, pdf_page in enumerate(document, 1):
        image = pdf_page.render(scale=2).to_pil().convert("RGB")
        image.save(out / f"quotation-{language}-{n}.jpg", quality=85)
    print(language, len(document), "pages", flush=True)
