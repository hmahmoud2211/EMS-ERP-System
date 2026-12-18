"""Documents as PDF: HTML templates rendered on the server, bilingual and branded (D-042, D-127).

- `templates.Templates`: a module's own templates, beside the shared frame, always escaped.
- `frame`: what every document shows around its content: who issues it, their colour and logo,
  its reference, and a draft's watermark.
- `text`: numbers, amounts, and days as a document shows them.
- `rendering.pdf_of`: the HTML as a PDF, with the bundled fonts and nothing fetched from elsewhere.
"""
