import os
import requests
from dotenv import load_dotenv

print("MEDCARE GEMINI TEST STARTED", flush=True)

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")

if not api_key:
    print("ERROR: API KEY NOT FOUND")
    raise SystemExit

print("API KEY FOUND", flush=True)

url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.7-flash:generateContent"

headers = {
    "Content-Type": "application/json",
    "x-goog-api-key": api_key
}

data = {
    "contents": [
        {
            "parts": [
                {"text": "Say hello to MedCare"}
            ]
        }
    ]
}

try:
    response = requests.post(
        url,
        headers=headers,
        json=data,
        timeout=30
    )

    print("STATUS CODE:", response.status_code)
    print("GOOGLE RESPONSE:", response.text)

except Exception as e:
    print("CONNECTION ERROR:", repr(e))
