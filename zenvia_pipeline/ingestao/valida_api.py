"""
Diagnóstico isolado: testa a chamada à API sem passar pelo resto do pipeline.
Roda: python diagnostico_api.py
"""
import requests
import os
import json

TOKEN_ZENVIA = os.environ.get("ZENVIA_TOKEN")

if not TOKEN_ZENVIA:
    raise SystemExit("ZENVIA_TOKEN não está definida nesta sessão do terminal.")

headers = {"Access-Token": TOKEN_ZENVIA, "Content-Type": "application/json"}

# Ajuste para um dia que você TEM CERTEZA que teve ligação
params = {
    "data_inicio": "2026-07-13T00:00:00",
    "data_fim": "2026-07-13T23:59:59",
    "limite": 10,
    "posicao": 0
}

response = requests.get(
    "https://voice-api.zenvia.com/chamada/relatorio",
    headers=headers, params=params, timeout=30
)

print("Status code:", response.status_code)
print("URL final chamada:", response.url)
print("\n--- Corpo da resposta ---")
print(json.dumps(response.json(), indent=2, ensure_ascii=False)[:3000])