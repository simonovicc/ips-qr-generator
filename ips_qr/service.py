from __future__ import annotations

import base64
import io
import json
import re
import ssl
from typing import Any
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import certifi
import qrcode
from PIL import Image

NBS_VALIDATE_URL = "https://nbs.rs/QRcode/api/qr/v1/validate?lang=sr_RS_Latn"
SSL_CONTEXT = ssl.create_default_context(cafile=certifi.where())

ACCOUNT_RE = re.compile(r"^(?P<bank>\d{3})-(?P<number>\d{1,13})-(?P<control>\d{1,2})$")
AMOUNT_RE = re.compile(r"^RSD\d{1,12},\d{0,2}$")
PAYMENT_CODE_RE = re.compile(r"^\d{3}$")
REFERENCE_RE = re.compile(r"^\d{2}[\d-]{0,23}$")

TAG_ORDER = ("K", "V", "C", "R", "N", "I", "P", "SF", "S", "RO")


def _normalize_newlines(value: str) -> str:
    cleaned = value.replace("\r\n", "\n").replace("\r", "\n").strip()
    lines = [line.strip() for line in cleaned.split("\n")]
    return "\n".join(line for line in lines if line)


def _normalize_amount(value: str) -> str:
    cleaned = value.strip().replace(" ", "")
    if not cleaned:
        return ""
    if cleaned.upper().startswith("RSD"):
        amount_part = cleaned[3:]
    else:
        amount_part = cleaned
    amount_part = amount_part.replace(".", ",")
    return f"RSD{amount_part}"


def normalize_recipient_account(value: str) -> str:
    cleaned = value.strip().replace(" ", "")
    if cleaned.isdigit():
        return cleaned

    match = ACCOUNT_RE.match(cleaned)
    if not match:
        return cleaned

    bank = match.group("bank")
    number = match.group("number").zfill(13)
    control = match.group("control").zfill(2)
    return f"{bank}{number}{control}"


def normalize_form_data(data: dict[str, Any]) -> dict[str, str]:
    recipient_name = _normalize_newlines(str(data.get("recipientName", "")))
    payer = _normalize_newlines(str(data.get("payer", "")))
    purpose = _normalize_newlines(str(data.get("purpose", ""))).replace("\n", " ")
    reference = str(data.get("referenceNumber", "")).strip().replace(" ", "")

    return {
        "K": "PR",
        "V": "01",
        "C": "1",
        "R": normalize_recipient_account(str(data.get("recipientAccount", ""))),
        "N": recipient_name,
        "I": _normalize_amount(str(data.get("amount", ""))),
        "P": payer,
        "SF": str(data.get("paymentCode", "")).strip(),
        "S": purpose,
        "RO": reference,
        "size": str(data.get("size", "320")).strip() or "320",
    }


def validate_fields(fields: dict[str, str]) -> list[str]:
    errors: list[str] = []

    if not re.fullmatch(r"\d{18}", fields["R"]):
        errors.append("Tag R mora biti broj računa od tačno 18 cifara.")

    if not fields["N"]:
        errors.append("Tag N je obavezan.")
    else:
        name_lines = fields["N"].split("\n")
        if len(name_lines) > 3:
            errors.append("Tag N može imati najviše 3 reda.")
        if len(fields["N"]) > 70:
            errors.append("Tag N može imati najviše 70 karaktera.")

    if not AMOUNT_RE.fullmatch(fields["I"]):
        errors.append("Tag I mora biti u formatu RSD123,45.")

    if fields["P"]:
        payer_lines = fields["P"].split("\n")
        if len(payer_lines) > 3:
            errors.append("Tag P može imati najviše 3 reda.")
        if len(fields["P"]) > 70:
            errors.append("Tag P može imati najviše 70 karaktera.")

    if not PAYMENT_CODE_RE.fullmatch(fields["SF"]):
        errors.append("Tag SF mora sadržati tačno 3 cifre.")

    if fields["S"]:
        if "\n" in fields["S"]:
            errors.append("Tag S mora biti u jednoj liniji.")
        if len(fields["S"]) > 35:
            errors.append("Tag S može imati najviše 35 karaktera.")

    if fields["RO"]:
        if " " in fields["RO"] or "\n" in fields["RO"]:
            errors.append("Tag RO ne sme sadržati razmake ni nove redove.")
        if len(fields["RO"]) > 25:
            errors.append("Tag RO može imati najviše 25 karaktera.")
        if not REFERENCE_RE.fullmatch(fields["RO"]):
            errors.append("Tag RO mora početi modelom od dve cifre i sadržati samo cifre ili crtice.")
        if fields["RO"].startswith("97") and "-" in fields["RO"]:
            errors.append("Tag RO po modelu 97 ne sme sadržati crtice.")

    try:
        size = int(fields["size"])
        if size < 200 or size > 1000:
            errors.append("Veličina QR slike mora biti između 200 i 1000 px.")
    except ValueError:
        errors.append("Veličina QR slike mora biti broj.")

    return errors


def build_payload_string(fields: dict[str, str]) -> str:
    parts: list[str] = []
    for tag in TAG_ORDER:
        value = fields.get(tag, "")
        if not value:
            continue
        parts.append(f"{tag}:{value.replace('\n', '\r\n')}")
    return "|".join(parts)


def generate_qr_png_bytes(payload: str, size: int) -> bytes:
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=2,
    )
    qr.add_data(payload.encode("utf-8"))
    qr.make(fit=True)

    image = qr.make_image(fill_color="#101322", back_color="white").convert("RGB")
    image = image.resize((size, size), Image.Resampling.NEAREST)

    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def generate_qr_data_url(payload: str, size: int) -> str:
    encoded = base64.b64encode(generate_qr_png_bytes(payload, size)).decode("ascii")
    return f"data:image/png;base64,{encoded}"


def validate_with_nbs(payload: str) -> dict[str, Any]:
    body = payload.encode("utf-8")
    request = Request(
        NBS_VALIDATE_URL,
        data=body,
        headers={"Content-Type": "text/plain; charset=utf-8"},
        method="POST",
    )
    try:
        with urlopen(request, timeout=15, context=SSL_CONTEXT) as response:
            return json.loads(response.read().decode("utf-8"))
    except HTTPError as exc:
        raw_body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(raw_body)
        except json.JSONDecodeError:
            parsed = {"raw": raw_body}
        return {
            "s": {"code": exc.code, "desc": "NBS servis je vratio grešku."},
            "e": [parsed],
        }
    except URLError as exc:
        return {
            "s": {"code": -1, "desc": "NBS validacija trenutno nije dostupna."},
            "e": [str(exc.reason)],
        }


def build_generator_result(data: dict[str, Any]) -> dict[str, Any]:
    fields = normalize_form_data(data)
    errors = validate_fields(fields)

    if errors:
        return {
            "ok": False,
            "errors": errors,
            "normalized": {key: value for key, value in fields.items() if key != "size"},
        }

    size = int(fields["size"])
    payload = build_payload_string(fields)
    nbs_validation = validate_with_nbs(payload)

    return {
        "ok": True,
        "payload": payload,
        "qrDataUrl": generate_qr_data_url(payload, size),
        "normalized": {key: value for key, value in fields.items() if key != "size"},
        "nbsValidation": nbs_validation,
    }


def generate_qr_file(
    data: dict[str, Any],
    output_path: str,
    *,
    validate_nbs_api: bool = False,
) -> dict[str, Any]:
    fields = normalize_form_data(data)
    errors = validate_fields(fields)

    if errors:
        return {
            "ok": False,
            "errors": errors,
            "normalized": {key: value for key, value in fields.items() if key != "size"},
        }

    size = int(fields["size"])
    payload = build_payload_string(fields)
    image_bytes = generate_qr_png_bytes(payload, size)

    target = Path(output_path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(image_bytes)

    result = {
        "ok": True,
        "payload": payload,
        "outputPath": str(target),
        "normalized": {key: value for key, value in fields.items() if key != "size"},
    }

    if validate_nbs_api:
        result["nbsValidation"] = validate_with_nbs(payload)

    return result
