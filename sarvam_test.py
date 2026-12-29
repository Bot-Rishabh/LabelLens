import os
from pathlib import Path
from sarvamai import SarvamAI

# Load .env without requiring additional dependencies
for line in Path(".env").read_text().splitlines():
    if line.startswith("SARVAM_API_KEY="):
        os.environ.setdefault("SARVAM_API_KEY", line.split("=", 1)[1].strip())

client = SarvamAI(
    api_subscription_key=os.environ["SARVAM_API_KEY"]
)

response = client.chat.completions_v2(
    model="sarvam-105b-conversations",
    messages=[
        {"role": "user", "content": "Hello! Introduce yourself briefly."}
    ],
)

print(response.choices[0].message.content)
