"""Read a .cart.png without the launcher: find the caRt chunk, verify it, return the manifest."""
import hashlib, json, struct, zlib

PNG_SIG = b"\x89PNG\r\n\x1a\n"


class CartError(Exception):
    pass


def read_cart(path):
    data = open(path, "rb").read()
    if not data.startswith(PNG_SIG):
        raise CartError("not a PNG file")
    pos, chunk = len(PNG_SIG), None
    while pos + 8 <= len(data):
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        body = data[pos + 8:pos + 8 + length]
        crc = data[pos + 8 + length:pos + 12 + length]
        if len(body) != length or len(crc) != 4:
            raise CartError("truncated PNG chunk")
        if zlib.crc32(ctype + body) & 0xFFFFFFFF != struct.unpack(">I", crc)[0]:
            raise CartError(f"bad CRC in {ctype.decode('latin1')} chunk")
        if ctype == b"caRt":
            if chunk is not None:
                raise CartError("more than one caRt chunk")
            chunk = body
        pos += 12 + length
        if ctype == b"IEND":
            break
    if chunk is None:
        raise CartError("no caRt chunk: this PNG is not a cart")
    if chunk[:4] != b"GCRT":
        raise CartError("caRt chunk has the wrong magic")
    fmt, mlen = struct.unpack(">HI", chunk[4:10])
    if fmt not in (1, 2, 3):
        raise CartError(f"unknown cart format {fmt}")
    manifest_raw = chunk[10:10 + mlen]
    p = 10 + mlen
    (zlen,) = struct.unpack(">I", chunk[p:p + 4])
    p += 4 + zlen
    digest = chunk[p:p + 32]
    if len(digest) != 32 or p + 32 != len(chunk):
        raise CartError("caRt chunk is malformed")
    if hashlib.sha256(chunk[:p]).digest() != digest:
        raise CartError("SHA-256 mismatch: the cart is corrupted or was modified")
    try:
        manifest = json.loads(manifest_raw)
    except ValueError as e:
        raise CartError(f"manifest is not valid JSON: {e}")
    return {"format": fmt, "manifest": manifest, "size": len(data), "locked": fmt != 1}
