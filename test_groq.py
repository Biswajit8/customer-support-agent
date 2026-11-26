
import os

from dotenv import load_dotenv
from groq import Groq

# Load environment variables from .env
load_dotenv()

# Read configuration
api_key = os.getenv("GROQ_API_KEY")
model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")

# Initialize Groq client
client = Groq(api_key=api_key)

# Send a request to the LLM
response = client.chat.completions.create(
    model=model,
    messages=[
        {
            "role": "system",
            "content": "You are a professional customer support assistant."
        },
        {
            "role": "user",
            "content": "A customer received a damaged product. "
                       "How should customer support handle this?"
        }
    ],
    temperature=0.6,
    max_completion_tokens=1024
)

# Print the response
print(response.choices[0].message.content)
