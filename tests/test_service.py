import os
import tempfile
import unittest

from ips_qr.service import (
    build_payload_string,
    generate_qr_file,
    normalize_form_data,
    normalize_recipient_account,
    validate_fields,
)


class ServiceTests(unittest.TestCase):
    def test_normalizes_recipient_account_with_hyphens(self):
        self.assertEqual(normalize_recipient_account("165-55-74"), "165000000000005574")

    def test_omits_empty_optional_tags_from_payload(self):
        fields = {
            "K": "PR",
            "V": "01",
            "C": "1",
            "R": "845000000040484987",
            "N": "JP EPS BEOGRAD",
            "I": "RSD3596,13",
            "P": "",
            "SF": "189",
            "S": "",
            "RO": "",
        }
        self.assertEqual(
            build_payload_string(fields),
            "K:PR|V:01|C:1|R:845000000040484987|N:JP EPS BEOGRAD|I:RSD3596,13|SF:189",
        )

    def test_rejects_reference_number_with_hyphen_for_model_97(self):
        fields = normalize_form_data(
            {
                "recipientAccount": "845-4048498-7",
                "recipientName": "JP EPS BEOGRAD",
                "amount": "3596,13",
                "paymentCode": "189",
                "referenceNumber": "97-1632-20000111111111000",
                "payer": "",
                "purpose": "",
                "size": "320",
            }
        )
        self.assertIn("Tag RO po modelu 97 ne sme sadržati crtice.", validate_fields(fields))

    def test_generate_qr_file_writes_png(self):
        payload = {
            "recipientAccount": "845000000040484987",
            "recipientName": "JP EPS BEOGRAD\nBALKANSKA 13",
            "amount": "3596,13",
            "payer": "",
            "paymentCode": "189",
            "purpose": "UPLATA PO RACUNU",
            "referenceNumber": "001234",
            "size": "320",
        }

        with tempfile.TemporaryDirectory() as temp_dir:
            output_path = os.path.join(temp_dir, "ips-qr.png")
            result = generate_qr_file(payload, output_path)

            self.assertTrue(result["ok"])
            self.assertTrue(os.path.exists(output_path))
            self.assertGreater(os.path.getsize(output_path), 0)


if __name__ == "__main__":
    unittest.main()
