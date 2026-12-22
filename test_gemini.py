
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
model = os.getenv("GEMINI_MODEL")

if not api_key:
    print("FAIL: GEMINI_API_KEY was not loaded from .env")
    raise SystemExit(1)

if not model:
    print("FAIL: GEMINI_MODEL is missing")
    raise SystemExit(1)

try:
    client = genai.Client(api_key=api_key)

    print("Testing Gemini API connection...")

    response = client.models.generate_content(
        model=model,
        contents="Reply exactly: Gemini connection successful."
    )

    if response.text:
        print("PASS: Gemini API connection successful!")
        print("Model:", model)
        print("Gemini response:", response.text)
    else:
        print("FAIL: Gemini returned no text response.")

except Exception as error:
    print("FAIL: Gemini API request failed.")
    print("Error type:", type(error).__name__)
    details = str(error).replace(api_key, "[REDACTED]")
    print("Details:", details[:1000])
