import argparse
import json
import sys

try:
    from ips_qr import generate_qr_file
except ModuleNotFoundError as exc:
    missing = exc.name or "dependency"
    print(
        "Nedostaje Python paket: "
        f"{missing}. Aktiviraj virtuelno okruzenje i instaliraj zavisnosti:\n"
        "source .venv/bin/activate\n"
        "pip install -r requirements.txt",
        file=sys.stderr,
    )
    sys.exit(1)


def _decode_multiline(value: str | None) -> str:
    if not value:
        return ""
    return value.replace("\\n", "\n")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Generate NBS IPS QR PNG file.")
    parser.add_argument("--recipient-account", required=True, help="Recipient account, 18 digits or dashed account format.")
    parser.add_argument("--recipient-name", required=True, help="Recipient name/address. Use \\n for multiple lines.")
    parser.add_argument("--amount", required=True, help="Amount, for example 3596,13 or RSD3596,13.")
    parser.add_argument("--payment-code", required=True, help="Payment code, for example 189.")
    parser.add_argument("--output", required=True, help="Output PNG path.")
    parser.add_argument("--payer", default="", help="Payer data. Use \\n for multiple lines.")
    parser.add_argument("--purpose", default="", help="Payment purpose.")
    parser.add_argument("--reference-number", default="", help="Reference number with model, for example 001234 or 971234567890.")
    parser.add_argument("--size", default="320", help="PNG size in pixels.")
    parser.add_argument("--validate-nbs-api", action="store_true", help="Validate payload against the official NBS API.")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    result = generate_qr_file(
        {
            "recipientAccount": args.recipient_account,
            "recipientName": _decode_multiline(args.recipient_name),
            "amount": args.amount,
            "payer": _decode_multiline(args.payer),
            "paymentCode": args.payment_code,
            "purpose": args.purpose,
            "referenceNumber": args.reference_number,
            "size": args.size,
        },
        args.output,
        validate_nbs_api=args.validate_nbs_api,
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
