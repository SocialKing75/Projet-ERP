"""
Utilitaires PDF avec PyMuPDF (fitz).
- Insertion d'images QR codes
- Insertion de liens hypertexte
"""

import logging

import fitz  # PyMuPDF

logger = logging.getLogger("chef.services.pdf")

# Position par défaut des QR codes (x0, y0, x1, y1) en points (72pt = 1 pouce)
QR_RECT_FIRST = (40, 40, 120, 120)   # Coin haut-gauche page 1
QR_RECT_LAST = (40, 40, 120, 120)    # Coin haut-gauche dernière page


def insert_qrcode(
    pdf_bytes: bytes,
    qr_image: bytes,
    page_num: int = 0,
    rect: tuple = QR_RECT_FIRST,
) -> bytes:
    """
    Insère une image QR code dans le PDF à la position donnée.

    Args:
        pdf_bytes: PDF source en bytes
        qr_image: Image QR (PNG/JPEG) en bytes
        page_num: Numéro de page (0 = première, -1 = dernière)
        rect: (x0, y0, x1, y1) en points

    Returns:
        PDF modifié en bytes
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    idx = page_num if page_num >= 0 else len(doc) - 1
    page = doc[idx]
    page.insert_image(fitz.Rect(*rect), stream=qr_image)
    result = doc.tobytes(garbage=4, deflate=True)
    doc.close()
    logger.info("QR insere page %d", idx)
    return result


def insert_hyperlink(
    pdf_bytes: bytes,
    url: str,
    rect: tuple | None = None,
    page_num: int = -1,
) -> bytes:
    """
    Insère un lien hypertexte invisible dans le PDF.

    Args:
        pdf_bytes: PDF source en bytes
        url: URL de destination
        rect: Zone cliquable (x0, y0, x1, y1). Si None, couvre toute la page.
        page_num: Numéro de page (-1 = dernière)

    Returns:
        PDF modifié en bytes
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    idx = page_num if page_num >= 0 else len(doc) - 1
    page = doc[idx]

    if rect is None:
        r = page.rect  # toute la page
    else:
        r = fitz.Rect(*rect)

    link = {"kind": fitz.LINK_URI, "from": r, "uri": url}
    page.insert_link(link)
    result = doc.tobytes(garbage=4, deflate=True)
    doc.close()
    logger.info("Lien Fidealis insere page %d: %s", idx, url[:80])
    return result
