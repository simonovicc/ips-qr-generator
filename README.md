# IPS QR Generator

Početna verzija projekta za generisanje NBS IPS QR koda na osnovu dokumentacije:

- `Smernice_Generator_Validator_latinica_feb2023.pdf`
- NBS preporuke za popunjavanje polja i validaciju

## Šta radi

- prikuplja podatke iz forme
- normalizuje ključna IPS polja prema smernicama
- sklapa zvanični tekstualni IPS zapis
- generiše QR PNG lokalno
- proverava payload preko zvaničnog NBS `validate` API-ja

## Pokretanje

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Aplikacija će biti dostupna na `http://127.0.0.1:5000`.

Za lokalni development možeš i kraće:

```bash
./run_local.sh
```

Podrazumevano pokreće na portu `5001` sa uključenim auto-reload-om.

## Deploy

Projekat je pripremljen za deploy na Render:

- `buildCommand`: `pip install -r requirements.txt`
- `startCommand`: `gunicorn app:app`
- konfiguracija je u `render.yaml`

Posle povezivanja GitHub repoa na Render dovoljno je da pokreneš deploy nad granom `main`.

## Testovi

```bash
python -m unittest discover -s tests
```

## Direktan PNG API

Ako želiš samo da proslediš parametre i dobiješ sliku, koristi:

`POST /api/generate.png`

Primer:

```bash
curl -X POST http://127.0.0.1:5000/api/generate.png \
  -H 'Content-Type: application/json' \
  --data '{
    "recipientAccount":"845000000040484987",
    "recipientName":"JP EPS BEOGRAD\nBALKANSKA 13",
    "amount":"3596,13",
    "payer":"MRĐO MAČKATOVIĆ\nŽUPSKA 13\nBEOGRAD 6",
    "paymentCode":"189",
    "purpose":"UPLATA PO RAČUNU ZA EL. ENERGIJU",
    "referenceNumber":"97163220000111111111000",
    "size":"320"
  }' \
  --output ips-qr.png
```

Python primer:

```python
import requests

payload = {
    "recipientAccount": "845000000040484987",
    "recipientName": "JP EPS BEOGRAD\nBALKANSKA 13",
    "amount": "3596,13",
    "payer": "MRĐO MAČKATOVIĆ\nŽUPSKA 13\nBEOGRAD 6",
    "paymentCode": "189",
    "purpose": "UPLATA PO RAČUNU ZA EL. ENERGIJU",
    "referenceNumber": "97163220000111111111000",
    "size": "320",
}

response = requests.post("http://127.0.0.1:5000/api/generate.png", json=payload)
response.raise_for_status()

with open("ips-qr.png", "wb") as f:
    f.write(response.content)
```

## Direktna Python funkcija

Bez servera možeš da koristiš funkciju `generate_qr_file`:

```python
from ips_qr import generate_qr_file

result = generate_qr_file(
    {
        "recipientAccount": "845000000040484987",
        "recipientName": "JP EPS BEOGRAD\nBALKANSKA 13",
        "amount": "3596,13",
        "payer": "MRĐO MAČKATOVIĆ\nŽUPSKA 13\nBEOGRAD 6",
        "paymentCode": "189",
        "purpose": "UPLATA PO RAČUNU ZA EL. ENERGIJU",
        "referenceNumber": "97163220000111111111000",
        "size": "320",
    },
    "output/ips-qr.png",
    validate_nbs_api=True,
)

print(result["ok"])
print(result["outputPath"])
print(result["payload"])
```

## Terminal poziv

Možeš i direktno iz terminala:

```bash
source .venv/bin/activate
python generate_qr.py \
  --recipient-account "845000000040484987" \
  --recipient-name "JP EPS BEOGRAD\nBALKANSKA 13" \
  --amount "3596,13" \
  --payment-code "189" \
  --payer "MRĐO MAČKATOVIĆ\nŽUPSKA 13\nBEOGRAD 6" \
  --purpose "UPLATA PO RAČUNU ZA EL. ENERGIJU" \
  --reference-number "97163220000111111111000" \
  --size 320 \
  --validate-nbs-api \
  --output "output/ips-qr.png"
```

## Napomena

Ova verzija je MVP za NBS IPS QR (`K:PR`). Fokus je na kodovima za račune / fakture, ne na POS kodovima trgovaca (`PT` / `EK`).
